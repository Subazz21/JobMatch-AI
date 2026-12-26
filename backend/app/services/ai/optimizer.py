from __future__ import annotations

import re

import httpx

from app.core.config import get_settings

WEAK_OPENERS = [
    (r"^worked on\b", "Developed"),
    (r"^responsible for\b", "Managed"),
    (r"^helped (?:with|in|to)\b", "Contributed to"),
    (r"^did\b", "Executed"),
    (r"^made\b", "Built"),
    (r"^used\b", "Applied"),
]


class ResumeOptimizer:
    """
    Grounded resume bullet rewriter & AI career assistant.
    STRICT GUARDRAIL: Never invents skills, companies, certificates, or numeric metrics.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    def rewrite_bullets(self, bullets: list[str], target_keywords: list[str]) -> list[dict]:
        suggestions: list[dict] = []
        for raw in bullets[:6]:
            original = raw.strip()
            if len(original) < 12:
                continue
            rewritten = original
            changed = False
            for pattern, replacement in WEAK_OPENERS:
                if re.search(pattern, rewritten, flags=re.I):
                    rewritten = re.sub(pattern, replacement, rewritten, count=1, flags=re.I)
                    changed = True
                    break

            if not rewritten.endswith("."):
                rewritten += "."

            note = "Tightened phrasing using your existing statement only. No metrics or skills were added."
            if not changed:
                note = "Original verb is already clear. If accurate, add the concrete tool used and real outcome."

            suggestions.append(
                {
                    "original": original,
                    "suggested": rewritten,
                    "rationale": note,
                    "requires_approval": True,
                    "grounding_note": "Verify every fact before applying — AI draft never invents achievements.",
                }
            )
        return suggestions

    async def chat_reply(
        self,
        *,
        user_message: str,
        resume_skills: list[str],
        missing_skills: list[str],
        target_role: str,
    ) -> tuple[str, str]:
        """Return (reply_text, provider_used). Falls back gracefully on timeout/error."""
        if self.settings.ai_provider in ("openai", "custom") and self.settings.llm_api_key and self.settings.llm_base_url:
            try:
                system_prompt = (
                    "You are JobMatch AI, an honest career coach for Indian freshers. "
                    "Never fabricate candidate skills, experience, metrics, certificates, or job guarantees. "
                    "Explain that ATS scores are heuristic estimates. Be concise and actionable."
                )
                context = (
                    f"Target role: {target_role or 'not specified'}. "
                    f"Verified resume skills: {', '.join(resume_skills[:15]) or 'none extracted'}. "
                    f"Missing target skills: {', '.join(missing_skills[:10]) or 'none listed'}."
                )
                async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
                    resp = await client.post(
                        f"{self.settings.llm_base_url.rstrip('/')}/chat/completions",
                        headers={"Authorization": f"Bearer {self.settings.llm_api_key}"},
                        json={
                            "model": self.settings.llm_model or "gpt-4o-mini",
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "system", "content": context},
                                {"role": "user", "content": user_message},
                            ],
                            "temperature": 0.3,
                            "max_tokens": 450,
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    text = data["choices"][0]["message"]["content"].strip()
                    return text, f"{self.settings.ai_provider}:{self.settings.llm_model or 'configured'}"
            except Exception:
                # Graceful non-failing fallback to local deterministic coach
                return (
                    self._local_reply(user_message, resume_skills, missing_skills, target_role)
                    + "\n\n_(Note: External AI provider was unavailable or timed out, so this response used the local grounded fallback.)_",
                    "local-fallback",
                )

        return self._local_reply(user_message, resume_skills, missing_skills, target_role), "mock-grounded"

    def _local_reply(
        self,
        user_message: str,
        resume_skills: list[str],
        missing_skills: list[str],
        target_role: str,
    ) -> str:
        msg = user_message.lower()
        skills_str = ", ".join(resume_skills[:6]) if resume_skills else "no skills extracted yet"
        gaps_str = ", ".join(missing_skills[:4]) if missing_skills else "none flagged yet"

        if "ats" in msg or "score" in msg:
            return (
                f"Your ATS compatibility score is a **heuristic estimate** based on structure, completeness, "
                f"and keyword coverage — real employers use different systems.\n\n"
                f"• Current extracted skills: {skills_str}.\n"
                f"• Target gaps to consider learning (only list skills you genuinely know): {gaps_str}.\n"
                f"• Keep your PDF single-column, include clear section headers, and start bullets with action verbs."
            )
        if "skill" in msg or "gap" in msg or "learn" in msg or "roadmap" in msg:
            return (
                f"For **{target_role or 'your target role'}**, prioritize missing fundamentals first:\n\n"
                f"• Start from your existing base ({skills_str}).\n"
                f"• Focus next on: {gaps_str}.\n"
                f"• Build one small deployable mini-project using the top 1–2 missing skills so you can discuss real work in interviews."
            )
        if "interview" in msg or "hr" in msg:
            return (
                "For fresher interviews, prepare 3 tight stories using the **STAR** format (Situation, Task, Action, Result):\n\n"
                "1. One project challenge you debugged yourself.\n"
                "2. One teamwork or deadline situation.\n"
                "3. Why you chose this role and how your verified skills apply.\n\n"
                "Use the **Interview Prep** tab to practice role-specific questions with answer evaluation."
            )
        if "salary" in msg or "ctc" in msg or "offer" in msg:
            return (
                "When discussing fresher CTC in India, research the typical band for the city and role, "
                "separate fixed pay from variable/ESOP components, and stay transparent about your skill level. "
                "You can set your expected range in **Settings / Onboarding** to filter roles."
            )

        return (
            f"Based on your saved profile (skills: {skills_str}; gaps: {gaps_str}), here is a practical next step:\n\n"
            f"1. Run an **ATS check** against a specific target job.\n"
            f"2. Approve only factually accurate bullet improvements.\n"
            f"3. Track applications honestly once you submit them externally.\n\n"
            f"_(Running in local mock AI mode — configure `AI_PROVIDER` and `LLM_API_KEY` to enable live LLM responses.)_"
        )


resume_optimizer = ResumeOptimizer()
