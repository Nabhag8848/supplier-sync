# api

Minimal FastAPI app (`GET /health`).

From the repo root:

```bash
uv run --package api api-dev      # FastAPI on http://127.0.0.1:8000 (API_PORT in .env.example)
uv run --package api python -m api   # same dev server
uv run --package api pytest packages/api/tests
```
