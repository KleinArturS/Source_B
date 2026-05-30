# MVP 0.5 Verification and Recovery Notes

This file is intentionally included in the corrected full build as a human-readable verification record.
It documents what was restored, how to verify it, and what must not be regressed again.

## Non-negotiable architecture rule

MVP 0.5 is a web interface over the existing engine. It must not replace the narrative engine with a compact or simplified implementation. The web API must call the same GameService path that the console loop uses.

## Shared flow

Console and web share this flow:

1. load JSON state through WorldStateManager;
2. retrieve relevant memory through memory_retriever;
3. build prompt through prompt_builder;
4. call MockLLMClient or OpenAILLMClient;
5. parse and validate with structured_response_parser and Pydantic response_models;
6. retry via retry_handler when the structured response is invalid;
7. apply state changes through patch_applier;
8. link entities through entity_linker before creating duplicates;
9. update rolling_summary through summary_manager;
10. append memory_index through memory_retriever;
11. append session_log through StateManager;
12. append audit_log through audit_log;
13. save all JSON files through WorldStateManager.

## Verification commands

```bash
python -m py_compile main.py app/*.py
python main.py --self-test
python main_web.py
```

Open:

```text
http://127.0.0.1:8000
```

API smoke checks:

```bash
curl http://127.0.0.1:8000/api/snapshot
curl -X POST http://127.0.0.1:8000/api/action -H "Content-Type: application/json" -d '{"action":"I look around carefully."}'
curl -X POST http://127.0.0.1:8000/api/command -H "Content-Type: application/json" -d '{"command":"/summary"}'
```

## Regression guard

The following files are core engine files and must not be replaced by tiny stubs when adding UI:

- app/patch_applier.py
- app/entity_linker.py
- app/memory_retriever.py
- app/summary_manager.py
- app/world_state_manager.py
- app/structured_response_parser.py
- app/response_models.py
- app/retry_handler.py
- app/game_service.py

If a future build adds UI but any of these files shrink into placeholder implementations, reject the build.

## MVP 0.5 scope

Allowed:

- FastAPI backend;
- static HTML/CSS/vanilla JS frontend;
- local JSON/JSONL storage;
- same validation/retry/patch/memory/audit flow as console.

Not allowed:

- React;
- Next.js;
- Vue;
- database;
- authentication;
- Docker/cloud deployment;
- vector DB;
- embeddings;
- complex combat system.

## Expected browser layout

- left story/history panel;
- right tab panel with State, NPCs, Factions, Locations, Threads, Events, Memory, Summary, Audit, Raw;
- bottom input textarea;
- Send and Refresh controls;
- command buttons for Validate Last, Schema, Summary, Memory, Audit, Reset;
- status line with turn number, provider, structured_response_valid, patch_applied.

## Reset rule

Reset must require this exact payload:

```json
{"confirm":"RESET"}
```

Anything else must be rejected.

## Notes for 0.5.1

The next natural layer is memory management convenience, not another rewrite:

- /find
- /merge-location
- /merge-npc
- aliases
- pin-memory
- debug-prompt

Timeline automation belongs later, for example MVP 0.6.
