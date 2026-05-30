from __future__ import annotations
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.game_service import get_default_service
from app.web_models import ActionRequest, CommandRequest, ResetRequest
ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = ROOT / 'web'
app = FastAPI(title='AI Text RPG MVP 0.5')
app.mount('/static', StaticFiles(directory=WEB_DIR), name='static')
@app.get('/')
def index(): return FileResponse(WEB_DIR / 'index.html')
@app.get('/api/snapshot')
def snapshot(): return get_default_service().get_full_game_snapshot()
@app.post('/api/action')
def action(req: ActionRequest):
    result = get_default_service().process_player_action(req.action)
    if not result.get('ok'): raise HTTPException(status_code=400, detail=result.get('error','Action failed'))
    return result
@app.post('/api/command')
def command(req: CommandRequest):
    result = get_default_service().run_console_command(req.command)
    if not result.get('ok'): raise HTTPException(status_code=400, detail=result.get('error','Command failed'))
    return result
@app.get('/api/log/recent')
def recent_log(limit: int = Query(default=10, ge=1, le=100)): return get_default_service().recent_log(limit)
@app.get('/api/audit/recent')
def recent_audit(limit: int = Query(default=10, ge=1, le=100)): return get_default_service().recent_audit(limit)
@app.post('/api/reset')
def reset(req: ResetRequest):
    result = get_default_service().reset_game(req.confirm)
    if not result.get('ok'): raise HTTPException(status_code=400, detail=result.get('error','Reset rejected'))
    return result
