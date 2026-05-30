from __future__ import annotations
from typing import Any
MAX_TEXT_LEN = 4000
MAX_SHORT_TEXT_LEN = 700

def ensure_optional_text(value: Any) -> str | None:
    if value is None or not isinstance(value, str):
        return None
    value = value.strip()
    return value[:MAX_SHORT_TEXT_LEN].rstrip() if value else None

def ensure_text_list(value: Any) -> list[str]:
    out: list[str] = []
    for item in value if isinstance(value, list) else []:
        text = ensure_optional_text(item)
        if text and text not in out:
            out.append(text)
    return out

def clamp_relation(value: int) -> int:
    return max(-10, min(10, int(value)))

def int_delta(value: Any) -> int:
    try: return int(value)
    except Exception: return 0
