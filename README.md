# AI Text RPG MVP 0.5 Corrected Full Build

This build restores a full-scale local narrative engine and adds MVP 0.5 web UI on top of it.

## Run console
```bash
python main.py
python main.py --self-test
```

## Run web
```bash
python main_web.py
# or
uvicorn app.web_api:app --reload
```
Open http://127.0.0.1:8000

## Web API
- GET /api/snapshot
- POST /api/action {"action":"I look around"}
- POST /api/command {"command":"/summary"}
- GET /api/log/recent?limit=10
- GET /api/audit/recent?limit=10
- POST /api/reset {"confirm":"RESET"}

## Notes
No React, no database, no embeddings, no vector DB. Console and web use the same GameService and the same data files.
