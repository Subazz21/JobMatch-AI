from __future__ import annotations

import re

from app.services.ai.skills import normalize_skill, skill_extractor

ROLE_KEYWORD_DEFAULTS: dict[str, list[str]] = {
    "backend": ["Python", "SQL", "REST APIs", "Git", "FastAPI", "PostgreSQL", "Docker", "Unit Testing"],
    "frontend": ["HTML", "CSS", "JavaScript", "TypeScript", "React", "Next.js", "Tailwind CSS", "Git"],
    "full stack": ["JavaScript", "TypeScript", "React", "Node.js", "SQL", "REST APIs", "Git", "Docker"],
    "data": ["Python", "SQL", "Pandas", "NumPy", "Data Analysis", "Excel", "Power BI", "Statistics"],
    "qa": ["Manual Testing", "Selenium", "Playwright", "SQL", "Unit Testing", "Agile", "Git"],
    "ml": ["Python", "Machine Learning", "Pandas", "NumPy", "Statistics", "SQL", "NLP", "Git"],
}

LEARNING_RESOURCES: dict[str, tuple[str, str]] = {
    "Python": ("1–2 weeks", "Official Python Tutorial & Exercism Python track"),
    "SQL": ("1–2 weeks", "SQLBolt + PostgreSQL Exercises"),
    "PostgreSQL": ("1 week", "PostgreSQL Official Tutorial (schema, joins, indexing)"),
    "FastAPI": ("1 week", "FastAPI Official User Guide (build 1 CRUD API)"),
    "Docker": ("1 week", "Docker Official Getting Started Guide (Dockerfile + Compose)"),
    "Unit Testing": ("4–6 days", "pytest / Jest official quickstart + add tests to 1 project"),
    "Redis": ("4–5 days", "Redis University RU101 (caching basics)"),
    "Git": ("3–5 days", "Pro Git book + branching/PR workflow practice"),
    "React": ("2–3 weeks", "react.dev official Learn guide"),
    "TypeScript": ("1–2 weeks", "TypeScript Handbook (basics, narrowing, generics)"),
    "Next.js": ("1–2 weeks", "Next.js App Router Learn Course"),
    "REST APIs": ("1 week", "MDN HTTP Guide + OpenAPI design basics"),
    "Data Structures": ("3–4 weeks", "NeetCode / Striver DSA sheet (arrays, maps, trees, graphs)"),
    "Machine Learning": ("3–4 weeks", "scikit-learn User Guide + Kaggle Intro to ML"),
    "NLP": ("2 weeks", "Hugging Face NLP Course (chapters 1–4)"),
    "Power BI": ("1–2 weeks", "Microsoft Learn Power BI modules"),
    "Playwright": ("1 week", "Playwright Official Intro & Assertions guide"),
    "Selenium": ("1–2 weeks", "Selenium Official WebDriver docs"),
    "AWS": ("2 weeks", "AWS Skill Builder Cloud Practitioner Essentials"),
    "CI/CD": ("1 week", "GitHub Actions quickstart workflow"),
}

ACTION_VERBS = {
    "built", "developed", "implemented", "designed", "automated", "created",
    "optimized", "reduced", "improved", "deployed", "tested", "analyzed",
    "engineered", "migrated", "integrated", "led", "refactored", "shipped",
}


class ATSAnalyzer:
    """
    Deterministic heuristic ATS compatibility checker.
    IMPORTANT: Does NOT replicate any employer's proprietary ATS. Always labeled heuristic.
    """

    def analyze(
        self,
        *,
        resume_text: str,
        parsed_json: dict,
        extracted_skills: list[str],
        target_role: str = "",
        required_skills: list[str] | None = None,
        job_description: str = "",
    ) -> dict:
        contact = parsed_json.get("contact", {})
        education = parsed_json.get("education", [])
        experience = parsed_json.get("experience", [])
        projects = parsed_json.get("projects", [])
        certifications = parsed_json.get("certifications", [])
        word_count = len((resume_text or "").split())

        # Section completeness checks
        section_checks = {
            "contact_email": bool(contact.get("email")),
            "contact_phone": bool(contact.get("phone")),
            "links_portfolio_or_github": bool(contact.get("github_url") or contact.get("linkedin_url")),
            "education_present": bool(education),
            "skills_section": len(extracted_skills) >= 3,
            "experience_or_projects": bool(experience or projects),
            "certifications_present": bool(certifications),
        }
        completeness_score = round((sum(1 for v in section_checks.values() if v) / len(section_checks)) * 100)

        # Determine target keywords (strictly from job or role defaults)
        target_keywords: list[str] = []
        if required_skills:
            target_keywords.extend(normalize_skill(s) for s in required_skills if s.strip())
        if job_description:
            target_keywords.extend(skill_extractor.extract(job_description))
        if not target_keywords:
            role_low = (target_role or "backend").lower()
            for key, kw_list in ROLE_KEYWORD_DEFAULTS.items():
                if key in role_low:
                    target_keywords = kw_list
                    break
            if not target_keywords:
                target_keywords = ROLE_KEYWORD_DEFAULTS["backend"]

        target_keywords = list(dict.fromkeys(target_keywords))
        resume_skill_set = {normalize_skill(s).lower() for s in extracted_skills}
        text_lower = (resume_text or "").lower()

        matched_keywords = [
            kw for kw in target_keywords
            if kw.lower() in resume_skill_set or kw.lower() in text_lower
        ]
        missing_keywords = [kw for kw in target_keywords if kw not in matched_keywords]
        keyword_coverage_pct = round(
            (len(matched_keywords) / len(target_keywords)) * 100.0 if target_keywords else 0.0,
            1,
        )

        # Formatting & readability heuristic warnings
        warnings: list[str] = []
        if word_count < 120:
            warnings.append("Resume appears very short (<120 words). Add concise project details if you have real work to showcase.")
        if word_count > 950:
            warnings.append("Resume exceeds ~950 words. Freshers generally benefit from a crisp 1-page layout.")
        if not section_checks["contact_email"]:
            warnings.append("Missing email address — recruiters and ATS parsers need a clear email.")
        if not section_checks["contact_phone"]:
            warnings.append("Missing phone number.")
        if "|" in resume_text and resume_text.count("|") > 18:
            warnings.append("Heavy table/pipe formatting detected. Simple single-column layouts parse more reliably.")
        if not re.search(r"\d+%|\d+\+|\b\d+\s*(?:users|ms|requests|apis|tests|hours|days)\b", text_lower):
            warnings.append("No measurable outcome indicators found. Quantify real results only (never invent metrics).")

        # Action verb usage check
        first_words = {
            re.sub(r"[^a-z]", "", b.lower().split()[0])
            for b in (experience + projects)
            if b.split()
        }
        has_action_verbs = len(first_words & ACTION_VERBS) >= 2
        if not has_action_verbs and (experience or projects):
            warnings.append("Start experience/project bullets with clear action verbs (e.g., Built, Implemented, Tested, Analyzed).")

        # Weighted heuristic ATS score (0-100)
        length_pts = 100 if 200 <= word_count <= 750 else 70 if 120 <= word_count <= 950 else 35
        verb_pts = 100 if has_action_verbs else 60
        heuristic_score = int(
            round(
                completeness_score * 0.35
                + keyword_coverage_pct * 0.40
                + length_pts * 0.15
                + verb_pts * 0.10
            )
        )
        heuristic_score = max(0, min(100, heuristic_score))

        # Actionable recommendations
        recommendations: list[str] = []
        if missing_keywords:
            recommendations.append(
                f"Review these target keywords and include only the ones you genuinely know or have practiced: {', '.join(missing_keywords[:6])}."
            )
        if not section_checks["links_portfolio_or_github"]:
            recommendations.append("Add your GitHub or LinkedIn URL so recruiters can inspect real projects.")
        if not section_checks["experience_or_projects"]:
            recommendations.append("Include 2–3 academic or personal projects with stack, your role, and real outcomes.")
        if not section_checks["certifications_present"]:
            recommendations.append("Optionally add completed certifications or relevant coursework.")
        recommendations.append(
            "Reminder: ATS systems differ across employers. This heuristic estimate highlights common readability and keyword signals — it does not predict any specific company's ATS."
        )

        # Prioritized skill-gap learning roadmap
        roadmap: list[dict] = []
        for idx, skill in enumerate(missing_keywords[:8], start=1):
            est, resource = LEARNING_RESOURCES.get(
                skill, ("1–2 weeks", f"Official documentation and 1 hands-on mini-project using {skill}")
            )
            roadmap.append(
                {
                    "priority": idx,
                    "skill": skill,
                    "estimated_time": est,
                    "recommended_action": resource,
                }
            )

        return {
            "heuristic_score": heuristic_score,
            "is_heuristic": True,
            "completeness_score": completeness_score,
            "keyword_coverage_pct": keyword_coverage_pct,
            "section_checks": section_checks,
            "formatting_warnings": warnings,
            "matched_keywords": matched_keywords,
            "missing_keywords": missing_keywords,
            "recommendations": recommendations,
            "roadmap": roadmap,
            "provider_used": "deterministic-heuristic",
        }


ats_analyzer = ATSAnalyzer()
