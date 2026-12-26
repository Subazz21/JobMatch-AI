# AI Scoring, Grounding & Fairness Specification

## Hybrid Match Formula (`v2.0-hybrid`)

All weights are configurable via environment variables and validated at startup to sum to `1.0`.

| Component | Default Weight | Signal |
| --- | --- | --- |
| Required & Preferred Skills | `35%` | `80%` required overlap + `20%` preferred overlap (alias-normalized) |
| Semantic Similarity | `30%` | Cosine similarity between 384-dim resume and JD embeddings |
| Experience Compatibility | `15%` | Fresher/years fit against job `experience_min`–`experience_max` |
| Education Compatibility | `10%` | Relevant degree family only (never college tier) |
| Location & Work Mode | `10%` | Remote/hybrid/onsite and preferred city alignment |

## Fairness & Non-Discrimination Guardrails

`JobMatchingEngine` strictly excludes name, gender, age, caste, religion, marital status, photograph, postal socioeconomic proxies, and college-tier prestige.

## Heuristic ATS Score Disclaimer

`ATSAnalyzer` computes a deterministic heuristic estimate using section completeness (`35%`), keyword coverage (`40%`), word-count hygiene (`15%`), and action verbs (`10%`). Real employer ATS systems differ; the UI and API always label this score `is_heuristic: true`.

## Hallucination Safeguards

- `ResumeParser` never fabricates missing contact info, education, skills, or experience.
- `ResumeOptimizer` rewrites existing phrasing only and marks every suggestion `requires_approval: true`.
- `CareerAssistant` uses strict grounding prompts and falls back cleanly to a local deterministic coach if an external LLM API fails or times out.
