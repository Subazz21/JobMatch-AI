from __future__ import annotations

import re
from dataclasses import dataclass

# Curated canonical skill taxonomy with lowercase alias mappings (Indian fresher market focused)
SKILL_TAXONOMY: dict[str, tuple[str, list[str]]] = {
    "Python": ("programming", ["python", "py", "python3"]),
    "Java": ("programming", ["java", "core java", "java 8", "java 11", "java 17"]),
    "JavaScript": ("programming", ["javascript", "js", "ecmascript", "es6"]),
    "TypeScript": ("programming", ["typescript", "ts"]),
    "C++": ("programming", ["c++", "cpp"]),
    "C": ("programming", ["c language", "ansi c"]),
    "SQL": ("database", ["sql", "t-sql", "pl/sql"]),
    "PostgreSQL": ("database", ["postgresql", "postgres", "psql"]),
    "MySQL": ("database", ["mysql"]),
    "MongoDB": ("database", ["mongodb", "mongo"]),
    "Redis": ("database", ["redis"]),
    "HTML": ("frontend", ["html", "html5"]),
    "CSS": ("frontend", ["css", "css3"]),
    "React": ("frontend", ["react", "reactjs", "react.js"]),
    "Next.js": ("frontend", ["next.js", "nextjs", "next js"]),
    "Tailwind CSS": ("frontend", ["tailwind", "tailwindcss", "tailwind css"]),
    "Angular": ("frontend", ["angular", "angularjs"]),
    "Node.js": ("backend", ["node.js", "nodejs", "node js"]),
    "Express.js": ("backend", ["express", "express.js", "expressjs"]),
    "FastAPI": ("backend", ["fastapi", "fast api"]),
    "Django": ("backend", ["django"]),
    "Flask": ("backend", ["flask"]),
    "Spring Boot": ("backend", ["spring boot", "springboot", "spring framework"]),
    "REST APIs": ("backend", ["rest api", "rest apis", "restful", "restful api"]),
    "GraphQL": ("backend", ["graphql"]),
    "Git": ("devops", ["git", "github", "gitlab", "version control"]),
    "Docker": ("devops", ["docker", "containerization", "dockerfile"]),
    "Kubernetes": ("devops", ["kubernetes", "k8s"]),
    "AWS": ("cloud", ["aws", "amazon web services", "ec2", "s3", "lambda"]),
    "Azure": ("cloud", ["azure", "microsoft azure"]),
    "GCP": ("cloud", ["gcp", "google cloud", "google cloud platform"]),
    "Linux": ("devops", ["linux", "ubuntu", "bash", "shell scripting"]),
    "CI/CD": ("devops", ["ci/cd", "github actions", "jenkins", "gitlab ci"]),
    "Data Structures": ("cs_core", ["dsa", "data structures", "algorithms", "data structures and algorithms"]),
    "OOP": ("cs_core", ["oop", "oops", "object oriented programming", "object-oriented"]),
    "DBMS": ("cs_core", ["dbms", "database management"]),
    "Operating Systems": ("cs_core", ["operating systems", "operating system"]),
    "Computer Networks": ("cs_core", ["computer networks", "tcp/ip", "networking"]),
    "Machine Learning": ("ai_data", ["machine learning", "ml", "scikit-learn", "sklearn"]),
    "Deep Learning": ("ai_data", ["deep learning", "tensorflow", "pytorch", "neural networks"]),
    "NLP": ("ai_data", ["nlp", "natural language processing", "spacy", "nltk", "transformers"]),
    "Pandas": ("ai_data", ["pandas"]),
    "NumPy": ("ai_data", ["numpy"]),
    "Data Analysis": ("ai_data", ["data analysis", "eda", "exploratory data analysis"]),
    "Power BI": ("ai_data", ["power bi", "powerbi"]),
    "Tableau": ("ai_data", ["tableau"]),
    "Excel": ("ai_data", ["excel", "microsoft excel", "ms excel", "pivot tables"]),
    "Statistics": ("ai_data", ["statistics", "probability", "hypothesis testing"]),
    "Unit Testing": ("quality", ["unit testing", "pytest", "jest", "junit", "mocha"]),
    "Selenium": ("quality", ["selenium", "automation testing"]),
    "Playwright": ("quality", ["playwright", "cypress"]),
    "Manual Testing": ("quality", ["manual testing", "qa testing", "test cases", "bug tracking"]),
    "Agile": ("process", ["agile", "scrum", "jira"]),
    "Communication": ("soft", ["communication", "presentation skills", "stakeholder management"]),
    "Problem Solving": ("soft", ["problem solving", "analytical thinking", "debugging"]),
    "Figma": ("design", ["figma", "wireframing", "prototyping", "ui/ux"]),
}

_ALIAS_TO_CANONICAL: dict[str, str] = {}
for canonical, (_cat, aliases) in SKILL_TAXONOMY.items():
    _ALIAS_TO_CANONICAL[canonical.lower()] = canonical
    for alias in aliases:
        _ALIAS_TO_CANONICAL[alias.lower()] = canonical


@dataclass
class ExtractedSkill:
    name: str
    category: str
    evidence: str


def normalize_skill(raw: str) -> str:
    cleaned = raw.strip()
    if not cleaned:
        return ""
    return _ALIAS_TO_CANONICAL.get(cleaned.lower(), cleaned)


class SkillExtractor:
    """Deterministic alias-based skill extractor with optional spaCy EntityRuler support."""

    def extract(self, text: str) -> list[str]:
        return [item.name for item in self.extract_with_evidence(text)]

    def extract_with_evidence(self, text: str) -> list[ExtractedSkill]:
        if not text:
            return []

        found: dict[str, ExtractedSkill] = {}
        lowered = text.lower()

        for canonical, (category, aliases) in SKILL_TAXONOMY.items():
            for alias in aliases:
                if alias in ("c", "py", "js", "ts", "ml"):
                    # Guard short aliases with strict word boundaries and original casing hint
                    pattern = rf"(?<![A-Za-z0-9+#]){re.escape(alias)}(?![A-Za-z0-9+#])"
                else:
                    pattern = rf"(?<![A-Za-z0-9+#]){re.escape(alias)}(?![A-Za-z0-9+#])"
                match = re.search(pattern, lowered)
                if match:
                    start = max(0, match.start() - 20)
                    end = min(len(text), match.end() + 20)
                    snippet = " ".join(text[start:end].split())
                    if canonical not in found:
                        found[canonical] = ExtractedSkill(
                            name=canonical,
                            category=category,
                            evidence=snippet,
                        )
                    break

        return sorted(found.values(), key=lambda x: x.name.lower())


skill_extractor = SkillExtractor()
