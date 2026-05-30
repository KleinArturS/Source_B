from __future__ import annotations
import json
from pathlib import Path
from app.response_models import LLMGameResponse

def get_llm_response_json_schema() -> dict:
    return LLMGameResponse.model_json_schema()

def save_schema_to_file(path: str | Path = 'data/llm_response_schema.json') -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(get_llm_response_json_schema(), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return target

def get_schema_for_prompt() -> str:
    return json.dumps(get_llm_response_json_schema(), ensure_ascii=False, separators=(',', ':'))
