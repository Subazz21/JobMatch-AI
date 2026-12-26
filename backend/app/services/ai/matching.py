from __future__ import annotations

from dataclasses import dataclass

from app.core.config import get_settings
from app.services.ai.embeddings import cosine_similarity
from app.services.ai.skills import normalize_skill


@dataclass
class MatchResult:
    total_score: float
    breakdown: dict
    matched_skills: list[str]
    missing_skills: list[str]
    relevant_experience: str
    reasons: list[str]
    scoring_version: str


class JobMatchingEngine:
    """
    Transparent hybrid job matching engine.
    FAIRNESS GUARDRAIL: Never reads or scores name, gender, age, caste, religion,
    photo, marital status, or college-tier attributes.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    def score(
        self,
        *,
        candidate_skills: list[str],
        candidate_embedding: list[float],
        candidate_experience_years: float,
        candidate_education: dict,
        candidate_locations: list[str],
        candidate_work_mode: str,
        candidate_roles: list[str],
        job_title: str,
        job_required_skills: list[str],
        job_preferred_skills: list[str],
        job_embedding: list[float],
        job_exp_min: float,
        job_exp_max: float,
        job_education_reqs: list[str],
        job_location: str,
        job_work_mode: str,
    ) -> MatchResult:
        weights = self.settings.scoring_weights

        # 1. Semantic similarity (0-100)
        semantic_raw = cosine_similarity(candidate_embedding, job_embedding)
        # Scale nicely without inflating empty vectors
        semantic_score = round(min(100.0, semantic_raw * 100.0), 1) if semantic_raw > 0 else 0.0

        # 2. Required (80% of skill sub-score) + preferred (20%) skill overlap
        cand_norm = {normalize_skill(s).lower(): normalize_skill(s) for s in candidate_skills if s.strip()}
        req_norm = [normalize_skill(s) for s in job_required_skills if s.strip()]
        pref_norm = [normalize_skill(s) for s in job_preferred_skills if s.strip()]

        matched_req = [s for s in req_norm if s.lower() in cand_norm]
        missing_req = [s for s in req_norm if s.lower() not in cand_norm]
        matched_pref = [s for s in pref_norm if s.lower() in cand_norm]
        missing_pref = [s for s in pref_norm if s.lower() not in cand_norm]

        req_ratio = (len(matched_req) / len(req_norm)) if req_norm else 0.7
        pref_ratio = (len(matched_pref) / len(pref_norm)) if pref_norm else req_ratio
        skills_score = round((req_ratio * 0.8 + pref_ratio * 0.2) * 100.0, 1)

        # 3. Experience compatibility
        if job_exp_min <= candidate_experience_years <= max(job_exp_max, job_exp_min):
            exp_score = 100.0
            exp_summary = f"Your experience ({candidate_experience_years:g} yrs) fits the {job_exp_min:g}–{job_exp_max:g} yrs range."
        elif candidate_experience_years < job_exp_min:
            gap = job_exp_min - candidate_experience_years
            exp_score = round(max(20.0, 100.0 - gap * 30.0), 1)
            exp_summary = f"Role prefers {job_exp_min:g}+ yrs; your profile shows {candidate_experience_years:g} yrs ({gap:g} yr gap)."
        else:
            over = candidate_experience_years - job_exp_max
            exp_score = round(max(55.0, 100.0 - over * 10.0), 1)
            exp_summary = f"You exceed the listed experience range ({job_exp_min:g}–{job_exp_max:g} yrs)."

        # 4. Education compatibility (degree family relevance only — NO college tier!)
        degree_str = str(candidate_education.get("degree", "")).lower()
        if not job_education_reqs:
            edu_score = 85.0
        elif not degree_str:
            edu_score = 55.0
        else:
            reqs_lower = [r.lower() for r in job_education_reqs]
            if any(r in degree_str or degree_str in r for r in reqs_lower) or any(
                "any" in r or "graduate" in r for r in reqs_lower
            ):
                edu_score = 100.0
            elif any(tok in degree_str for tok in ("b.tech", "b.e", "bca", "mca", "b.sc", "m.tech", "m.sc")):
                edu_score = 85.0
            else:
                edu_score = 60.0

        # 5. Location & work-mode compatibility
        loc_lower = job_location.lower()
        pref_locs = [loc.lower() for loc in candidate_locations if loc.strip()]
        mode_pref = (candidate_work_mode or "any").lower()
        job_mode = (job_work_mode or "hybrid").lower()

        loc_match = (
            job_mode == "remote"
            or not pref_locs
            or any(p in loc_lower or p == "remote" or p == "any" for p in pref_locs)
        )
        mode_match = mode_pref == "any" or mode_pref == job_mode
        if loc_match and mode_match:
            location_score = 100.0
        elif loc_match or mode_match:
            location_score = 72.0
        else:
            location_score = 40.0

        # Bonus note if target role matches title (transparent reason)
        role_hint_match = any(
            role.lower() in job_title.lower() or job_title.lower() in role.lower()
            for role in candidate_roles
            if role.strip()
        )

        total = round(
            semantic_score * weights["semantic"]
            + skills_score * weights["skills"]
            + exp_score * weights["experience"]
            + edu_score * weights["education"]
            + location_score * weights["location"],
            1,
        )

        reasons: list[str] = []
        if matched_req:
            reasons.append(f"Matched {len(matched_req)}/{len(req_norm)} required skills: {', '.join(matched_req[:5])}.")
        if missing_req:
            reasons.append(f"Missing required skills: {', '.join(missing_req[:4])}.")
        if role_hint_match:
            reasons.append("Role title aligns directly with your preferred target roles.")
        reasons.append(exp_summary)
        if job_mode == "remote":
            reasons.append("Remote role matches flexible location preferences.")
        elif loc_match:
            reasons.append(f"Location ({job_location}) matches your preferences.")

        breakdown = {
            "weights": weights,
            "components": {
                "semantic": {"score": semantic_score, "weight": weights["semantic"], "weighted": round(semantic_score * weights["semantic"], 1)},
                "skills": {"score": skills_score, "weight": weights["skills"], "weighted": round(skills_score * weights["skills"], 1)},
                "experience": {"score": exp_score, "weight": weights["experience"], "weighted": round(exp_score * weights["experience"], 1)},
                "education": {"score": edu_score, "weight": weights["education"], "weighted": round(edu_score * weights["education"], 1)},
                "location": {"score": location_score, "weight": weights["location"], "weighted": round(location_score * weights["location"], 1)},
            },
            "required_matched": matched_req,
            "preferred_matched": matched_pref,
            "missing_required": missing_req,
            "missing_preferred": missing_pref,
            "fairness_note": "Excludes name, gender, age, caste, religion, photo, and college tier.",
        }

        return MatchResult(
            total_score=total,
            breakdown=breakdown,
            matched_skills=sorted(set(matched_req + matched_pref)),
            missing_skills=missing_req + [s for s in missing_pref if s not in missing_req],
            relevant_experience=exp_summary,
            reasons=reasons,
            scoring_version=self.settings.scoring_version,
        )


matching_engine = JobMatchingEngine()
