from __future__ import annotations
from dataclasses import dataclass
from app.llm_client import LLMClient
from app.response_models import LLMGameResponse
from app.schema_exporter import get_llm_response_json_schema, get_schema_for_prompt
from app.structured_response_parser import parse_llm_response

@dataclass
class RetryResult:
    success: bool
    parsed_response: LLMGameResponse | None
    raw_response: str | dict | None
    error: str | None
    retry_used: bool

def retry_invalid_response(*, llm_client: LLMClient, original_prompt: str, invalid_response: str | dict | None, validation_error: str, max_retries: int, use_structured_outputs: bool) -> RetryResult:
    last_error = validation_error
    last_raw = invalid_response
    for _ in range(max_retries):
        repair_prompt = (
            f"Previous response did not validate. Error:\n{last_error}\n"
            f"Invalid response:\n{invalid_response}\n"
            f"Original prompt:\n{original_prompt}\n"
            f"Schema:\n{get_schema_for_prompt()}\n"
            "Return only valid JSON."
        )
        try:
            last_raw = llm_client.generate(repair_prompt, schema=get_llm_response_json_schema() if use_structured_outputs else None)
        except Exception as exc:
            last_error = f'LLM retry API error: {exc}'
            continue
        ok, parsed, error = parse_llm_response(last_raw)
        if ok:
            return RetryResult(True, parsed, last_raw, None, True)
        last_error = error or 'Unknown validation error after retry.'
    return RetryResult(False, None, last_raw, last_error, max_retries > 0)
