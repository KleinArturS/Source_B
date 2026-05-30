from __future__ import annotations
import json
from typing import Any
from pydantic import ValidationError
from app.response_models import LLMGameResponse

def parse_llm_response(raw_response: str | dict[str, Any]) -> tuple[bool, LLMGameResponse | None, str | None]:
    if isinstance(raw_response, dict):
        data = raw_response
    elif isinstance(raw_response, str):
        if not raw_response.strip():
            return False, None, 'Empty LLM response.'
        try:
            data = json.loads(_strip_markdown_fence(raw_response))
        except json.JSONDecodeError as exc:
            return False, None, f'Invalid JSON: {exc}'
    else:
        return False, None, f'Unsupported LLM response type: {type(raw_response).__name__}'
    try:
        return True, LLMGameResponse.model_validate(data), None
    except ValidationError as exc:
        return False, None, exc.json()
    except Exception as exc:
        return False, None, f'Unexpected validation error: {exc}'

def response_to_patch_dict(response: LLMGameResponse) -> dict[str, Any]:
    return response.model_dump(mode='python')

def _strip_markdown_fence(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith('```'):
        lines = stripped.splitlines()
        if lines and lines[0].startswith('```'):
            lines = lines[1:]
        if lines and lines[-1].strip() == '```':
            lines = lines[:-1]
        return '\n'.join(lines)
    return stripped
