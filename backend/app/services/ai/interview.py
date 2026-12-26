from __future__ import annotations

import re

QUESTION_BANK = {
    "technical": {
        "beginner": [
            ("Explain the core difference between {skill} and a common alternative, with one example from your own work.", ["definition", "example", "tradeoff"]),
            ("Walk through how you debugged a tricky error while using {skill}.", ["symptom", "root cause", "fix"]),
            ("How would you structure a small fresher project that uses {skill} cleanly?", ["folders", "testing", "readability"]),
        ],
        "intermediate": [
            ("What performance or reliability pitfalls have you seen with {skill}, and how do you prevent them?", ["bottleneck", "monitoring", "mitigation"]),
            ("How do you write maintainable automated tests for code involving {skill}?", ["unit test", "mocking", "edge case"]),
            ("Design a simple REST endpoint or workflow using {skill} that handles invalid input safely.", ["validation", "status code", "error handling"]),
        ],
        "advanced": [
            ("How would you scale a production feature relying on {skill} under 10x traffic?", ["caching", "scaling", "observability"]),
            ("Compare trade-offs of two architectural patterns when adopting {skill} for a growing team.", ["tradeoff", "maintainability", "cost"]),
        ],
    },
    "hr": {
        "beginner": [
            ("Tell me about yourself and why you are interested in a {role} role.", ["background", "skills", "motivation"]),
            ("What are your strongest technical strengths and one area you are actively improving?", ["strength", "evidence", "growth"]),
        ],
        "intermediate": [
            ("Describe a time you received critical feedback on a project. How did you respond?", ["feedback", "action", "outcome"]),
            ("Why do you want to join our team over similar opportunities?", ["alignment", "research", "contribution"]),
        ],
        "advanced": [
            ("How do you evaluate long-term career growth vs immediate compensation when choosing a role?", ["learning", "impact", "priorities"]),
        ],
    },
    "behavioral": {
        "beginner": [
            ("Tell me about a project where something broke close to a deadline. What did you do?", ["situation", "action", "result"]),
            ("Describe a time you collaborated with teammates who had different working styles.", ["communication", "compromise", "outcome"]),
        ],
        "intermediate": [
            ("Share an example of when you had to learn an unfamiliar tool quickly to finish a task.", ["learning", "steps", "result"]),
        ],
        "advanced": [
            ("Describe a time you disagreed with a technical or team decision and how you resolved it.", ["respect", "data", "resolution"]),
        ],
    },
    "situational": {
        "beginner": [
            ("If you were assigned a task in {role} with unclear requirements, what would you do first?", ["clarify", "assumptions", "confirm"]),
        ],
        "intermediate": [
            ("Imagine a bug slips into production right before a demo. Walk through your first 30 minutes.", ["triage", "communicate", "rollback"]),
        ],
        "advanced": [
            ("You have two urgent features and time for one. How do you decide and align stakeholders?", ["impact", "tradeoff", "communication"]),
        ],
    },
}


class InterviewGenerator:
    """Personalized interview question generator & evidence-based answer evaluator."""

    def generate(
        self,
        *,
        target_role: str,
        difficulty: str,
        skills: list[str],
        categories: list[str] | None = None,
    ) -> list[dict]:
        diff = difficulty if difficulty in ("beginner", "intermediate", "advanced") else "beginner"
        cats = [c for c in (categories or ["technical", "hr", "behavioral", "situational"]) if c in QUESTION_BANK]
        if not cats:
            cats = ["technical", "hr", "behavioral", "situational"]

        usable_skills = skills[:4] if skills else ["SQL", "Git", "REST APIs"]
        questions: list[dict] = []
        qid = 1

        for cat in cats:
            bank = QUESTION_BANK[cat].get(diff) or QUESTION_BANK[cat]["beginner"]
            for idx, (template, rubric) in enumerate(bank):
                skill = usable_skills[idx % len(usable_skills)]
                questions.append(
                    {
                        "id": f"q{qid}",
                        "category": cat,
                        "difficulty": diff,
                        "skill_focus": skill if cat == "technical" else None,
                        "question": template.format(skill=skill, role=target_role or "Software Developer"),
                        "rubric_points": rubric,
                    }
                )
                qid += 1
        return questions

    def evaluate_answer(self, question: dict, answer: str) -> dict:
        text = (answer or "").strip()
        words = text.split()
        word_count = len(words)
        lowered = text.lower()

        rubric = question.get("rubric_points", [])
        covered = [pt for pt in rubric if pt.lower() in lowered or any(tok in lowered for tok in pt.lower().split())]
        rubric_ratio = (len(covered) / len(rubric)) if rubric else 0.5

        length_score = 1.0 if 40 <= word_count <= 260 else 0.65 if 20 <= word_count < 40 else 0.35 if word_count < 20 else 0.8
        specificity_bonus = 0.15 if re.search(r"\b(because|specifically|for example|when i|i built|i tested|result|reduced|fixed)\b", lowered) else 0.0

        score = round(min(10.0, (rubric_ratio * 6.0 + length_score * 3.0 + specificity_bonus * 6.0)), 1)

        strengths: list[str] = []
        improvements: list[str] = []

        if word_count >= 35:
            strengths.append("Good answer depth with enough context to follow your reasoning.")
        else:
            improvements.append("Aim for 40–150 words so you explain context, action, and outcome clearly.")

        if covered:
            strengths.append(f"Touched relevant concepts: {', '.join(covered)}.")
        missing = [pt for pt in rubric if pt not in covered]
        if missing:
            improvements.append(f"Consider explicitly addressing: {', '.join(missing)}.")

        if specificity_bonus > 0:
            strengths.append("Included concrete action/example phrasing.")
        else:
            improvements.append("Add one concrete example from a project, internship, or coursework.")

        return {
            "score_out_of_10": score,
            "word_count": word_count,
            "rubric_covered": covered,
            "rubric_missing": missing,
            "strengths": strengths,
            "improvements": improvements,
            "evaluator_note": "Deterministic evidence-based rubric evaluation (configure LLM provider for nuanced grading).",
        }


interview_generator = InterviewGenerator()
