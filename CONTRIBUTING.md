# Contributing to JobMatch AI

1. Never commit `.env`, `.env.local`, API keys, SQLite dev DBs, or uploaded resumes.
2. Keep frontend dependencies pinned in `frontend/package.json` and backend dependencies pinned in `backend/requirements.txt`.
3. Every new backend endpoint must enforce authorization (`get_current_user` or `require_admin`), validate inputs with Pydantic, and include pytest coverage.
4. Never introduce protected attributes (gender, age, caste, religion, photo, college tier) into match scoring or analytics.
5. Before opening a PR, run:
   - Backend: `.\.venv\Scripts\python.exe -m pytest -v` and `ruff check app tests --ignore E501`
   - Frontend: `npm run typecheck`, `npm run lint`, and `npm run build`
