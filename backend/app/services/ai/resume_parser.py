from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

from app.services.ai.skills import skill_extractor

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/octet-stream",  # Verified strictly via magic bytes
}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+91[\s-]?)?[6-9]\d{9}")
URL_LINKEDIN_RE = re.compile(r"https?://(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+/?", re.I)
URL_GITHUB_RE = re.compile(r"https?://(?:www\.)?github\.com/[A-Za-z0-9_-]+/?", re.I)
DEGREE_RE = re.compile(
    r"\b(B\.?\s?Tech|B\.?\s?E\.?|BCA|B\.?\s?Sc|M\.?\s?Tech|MCA|M\.?\s?Sc|MBA|BBA|B\.?\s?Com|Bachelor|Master|Diploma)\b",
    re.I,
)
YEAR_RE = re.compile(r"\b(20\d{2}|19\d{2})\b")
CGPA_RE = re.compile(r"(?:CGPA|GPA|Score)\s*[:\-]?\s*(\d{1,2}(?:\.\d{1,2})?)(?:\s*/\s*10)?", re.I)

SECTION_HEADERS = {
    "summary": re.compile(r"^(?:professional\s+)?(?:summary|objective|profile|about)\s*:?$", re.I),
    "education": re.compile(r"^(?:education|academic(?:\s+background|\s+details)?|qualifications?)\s*:?$", re.I),
    "skills": re.compile(r"^(?:technical\s+)?(?:skills|core\s+competencies|tech\s+stack|technologies)\s*:?$", re.I),
    "experience": re.compile(r"^(?:work\s+)?(?:experience|internships?|employment(?:\s+history)?)\s*:?$", re.I),
    "projects": re.compile(r"^(?:academic\s+|personal\s+|key\s+)?projects?\s*:?$", re.I),
    "certifications": re.compile(r"^(?:certifications?|certificates?|licenses?|achievements?|courses?)\s*:?$", re.I),
}


@dataclass
class ParsedResumeResult:
    extracted_text: str
    parser_used: str
    sha256_hash: str
    parsed_json: dict
    extracted_skills: list[str]
    confidence_score: float
    warnings: list[str] = field(default_factory=list)
    is_scanned_warning: bool = False


def sanitize_filename(filename: str) -> str:
    base = Path(filename or "resume.pdf").name
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "_", base).strip()
    return cleaned[:180] or "resume.pdf"


def validate_resume_file(filename: str, content_type: str | None, data: bytes, max_bytes: int) -> tuple[str, str]:
    """Validate extension, magic bytes, MIME type, and file size strictly."""
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file format. Only PDF and DOCX resumes are accepted.")

    if not data:
        raise ValueError("Uploaded file is empty.")

    if len(data) > max_bytes:
        raise ValueError(f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.")

    if content_type and content_type.lower() not in ALLOWED_MIME_TYPES:
        raise ValueError(f"Unsupported MIME type: {content_type}.")

    # Strict magic byte verification to prevent disguised executables
    if ext == ".pdf":
        if not data[:5].startswith(b"%PDF-"):
            raise ValueError("Invalid PDF file: missing %PDF- header signature.")
        canonical_mime = "application/pdf"
    else:
        if not data[:4].startswith(b"PK\x03\x04"):
            raise ValueError("Invalid DOCX file: missing ZIP/OOXML signature.")
        canonical_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    return ext, canonical_mime


def _extract_pdf_text(data: bytes) -> tuple[str, str]:
    # Try PyMuPDF first if installed (production ML stack), else pypdf (core stack)
    try:
        import fitz  # type: ignore

        doc = fitz.open(stream=data, filetype="pdf")
        if doc.is_encrypted:
            raise ValueError("Encrypted or password-protected PDFs cannot be parsed.")
        text = "\n".join(page.get_text("text") for page in doc)
        doc.close()
        return text, "pymupdf"
    except ValueError:
        raise
    except Exception:
        pass

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ValueError("Encrypted or password-protected PDFs cannot be parsed.")
        pages = [(page.extract_text() or "") for page in reader.pages]
        return "\n".join(pages), "pypdf"
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Malformed or unreadable PDF document: {exc}") from exc


def _extract_docx_text(data: bytes) -> tuple[str, str]:
    try:
        from docx import Document

        doc = Document(io.BytesIO(data))
        parts: list[str] = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        return "\n".join(parts), "python-docx"
    except Exception as exc:
        raise ValueError(f"Malformed or unreadable DOCX document: {exc}") from exc


def _split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        matched_section = None
        for sec_name, pattern in SECTION_HEADERS.items():
            if pattern.match(line):
                matched_section = sec_name
                break
        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def _extract_education(lines: list[str], full_text: str) -> list[dict]:
    search_lines = lines if lines else [ln.strip() for ln in full_text.splitlines() if DEGREE_RE.search(ln)]
    entries: list[dict] = []
    for line in search_lines[:4]:
        deg_match = DEGREE_RE.search(line)
        yr_match = YEAR_RE.findall(line)
        cgpa_match = CGPA_RE.search(line)
        if deg_match or len(line) > 8:
            entries.append(
                {
                    "raw": line[:220],
                    "degree": deg_match.group(0) if deg_match else "",
                    "graduation_year": yr_match[-1] if yr_match else "",
                    "score": cgpa_match.group(1) if cgpa_match else "",
                }
            )
    return entries[:3]


def _extract_bullets(lines: list[str], limit: int = 8) -> list[str]:
    bullets: list[str] = []
    for line in lines:
        cleaned = re.sub(r"^[•\-\*\u2022\u25e6]+\s*", "", line).strip()
        if len(cleaned) >= 12:
            bullets.append(cleaned[:320])
        if len(bullets) >= limit:
            break
    return bullets


class ResumeParser:
    """Deterministic, non-fabricating resume parser supporting PDF and DOCX."""

    def parse(self, ext: str, data: bytes) -> ParsedResumeResult:
        sha256 = hashlib.sha256(data).hexdigest()
        if ext == ".pdf":
            raw_text, parser_used = _extract_pdf_text(data)
        elif ext == ".docx":
            raw_text, parser_used = _extract_docx_text(data)
        else:
            raise ValueError("Unsupported file extension.")

        text = "\n".join(line.rstrip() for line in raw_text.replace("\r\n", "\n").splitlines()).strip()
        warnings: list[str] = []
        is_scanned = False

        if len(text) < 40:
            is_scanned = True
            warnings.append(
                "Very little selectable text detected. This PDF may be scanned or image-based. "
                "Please upload a text-based PDF/DOCX or enter your details manually."
            )

        sections = _split_sections(text)
        email_match = EMAIL_RE.search(text)
        phone_match = PHONE_RE.search(text)
        linkedin_match = URL_LINKEDIN_RE.search(text)
        github_match = URL_GITHUB_RE.search(text)

        skill_evidence = skill_extractor.extract_with_evidence(text)
        skills = [item.name for item in skill_evidence]

        education = _extract_education(sections.get("education", []), text)
        experience = _extract_bullets(sections.get("experience", []), limit=10)
        projects = _extract_bullets(sections.get("projects", []), limit=10)
        certifications = _extract_bullets(sections.get("certifications", []), limit=8)

        # Missing section warnings (never invent absent information!)
        if not email_match:
            warnings.append("Missing email address in resume text.")
        if not phone_match:
            warnings.append("Missing phone number in resume text.")
        if not education:
            warnings.append("Education section not clearly detected.")
        if not skills:
            warnings.append("No recognized skills extracted. Consider adding a clear Skills section.")
        if not experience and not projects:
            warnings.append("Neither Experience nor Projects section was clearly detected.")

        # Deterministic parsing confidence based purely on extracted evidence
        signals = [
            1.0 if len(text) >= 150 else 0.2 if len(text) >= 40 else 0.0,
            1.0 if email_match else 0.0,
            1.0 if education else 0.0,
            1.0 if skills else 0.0,
            1.0 if (experience or projects) else 0.0,
            1.0 if (phone_match or linkedin_match or github_match) else 0.0,
        ]
        confidence = round((sum(signals) / len(signals)) * 100.0, 1)

        parsed_json = {
            "contact": {
                "email": email_match.group(0) if email_match else "",
                "phone": phone_match.group(0) if phone_match else "",
                "linkedin_url": linkedin_match.group(0) if linkedin_match else "",
                "github_url": github_match.group(0) if github_match else "",
            },
            "summary": " ".join(sections.get("summary", []))[:500],
            "education": education,
            "skills": skills,
            "skill_evidence": [
                {"name": s.name, "category": s.category, "evidence": s.evidence}
                for s in skill_evidence
            ],
            "experience": experience,
            "projects": projects,
            "certifications": certifications,
            "word_count": len(text.split()),
        }

        return ParsedResumeResult(
            extracted_text=text,
            parser_used=parser_used,
            sha256_hash=sha256,
            parsed_json=parsed_json,
            extracted_skills=skills,
            confidence_score=confidence,
            warnings=warnings,
            is_scanned_warning=is_scanned,
        )


resume_parser = ResumeParser()
