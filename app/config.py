from __future__ import annotations
import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

@dataclass(frozen=True)
class Config:
    data_dir: Path
    campaign_state_path: Path
    session_log_path: Path
    last_llm_response_path: Path
    memory_index_path: Path
    rolling_summary_path: Path
    audit_log_path: Path
    llm_provider: str
    openai_api_key: str | None
    openai_model: str
    llm_max_retries: int
    llm_use_structured_outputs: bool
    mock_invalid_json: bool
    schema_export_path: Path
    entity_link_threshold: int
    rolling_summary_max_chars: int
    recent_memory_turns: int
    memory_retrieval_top_n: int
    memory_retrieval_max_chars: int
    provider_warning: str | None = None

    @property
    def use_openai(self) -> bool:
        return self.llm_provider == 'openai' and bool(self.openai_api_key)

def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    return default if raw is None else raw.strip().lower() in {'1','true','yes','on'}

def _int(name: str, default: int, lo: int, hi: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        value = default
    return max(lo, min(hi, value))

def load_config() -> Config:
    load_dotenv()
    data_dir = Path(os.getenv('DATA_DIR', 'data'))
    data_dir.mkdir(parents=True, exist_ok=True)
    provider = (os.getenv('LLM_PROVIDER', 'mock') or 'mock').strip().lower()
    api_key = os.getenv('OPENAI_API_KEY') or None
    warning = None
    if provider == 'openai' and not api_key:
        warning = 'LLM_PROVIDER=openai but OPENAI_API_KEY is missing; falling back to mock.'
        provider = 'mock'
    if provider not in {'mock','openai'}:
        warning = f'Unsupported LLM_PROVIDER={provider!r}; falling back to mock.'
        provider = 'mock'
    return Config(
        data_dir=data_dir,
        campaign_state_path=data_dir / os.getenv('CAMPAIGN_STATE_FILE','campaign_state.json'),
        session_log_path=data_dir / os.getenv('SESSION_LOG_FILE','session_log.jsonl'),
        last_llm_response_path=data_dir / os.getenv('LAST_LLM_RESPONSE_FILE','last_llm_response.txt'),
        memory_index_path=data_dir / os.getenv('MEMORY_INDEX_FILE','memory_index.json'),
        rolling_summary_path=data_dir / os.getenv('ROLLING_SUMMARY_FILE','rolling_summary.json'),
        audit_log_path=data_dir / os.getenv('AUDIT_LOG_FILE','audit_log.jsonl'),
        llm_provider=provider,
        openai_api_key=api_key,
        openai_model=os.getenv('OPENAI_MODEL','gpt-4o-mini') or 'gpt-4o-mini',
        llm_max_retries=_int('LLM_MAX_RETRIES',1,0,5),
        llm_use_structured_outputs=_bool('LLM_USE_STRUCTURED_OUTPUTS', True),
        mock_invalid_json=_bool('MOCK_INVALID_JSON', False),
        schema_export_path=Path(os.getenv('SCHEMA_EXPORT_PATH','data/llm_response_schema.json')),
        entity_link_threshold=_int('ENTITY_LINK_THRESHOLD',80,0,100),
        rolling_summary_max_chars=_int('ROLLING_SUMMARY_MAX_CHARS',4000,500,20000),
        recent_memory_turns=_int('RECENT_MEMORY_TURNS',5,1,50),
        memory_retrieval_top_n=_int('MEMORY_RETRIEVAL_TOP_N',5,1,20),
        memory_retrieval_max_chars=_int('MEMORY_RETRIEVAL_MAX_CHARS',3000,500,20000),
        provider_warning=warning,
    )
