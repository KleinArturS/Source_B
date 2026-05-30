from __future__ import annotations
import json, re
from typing import Any
from app.entity_linker import normalize_name
STOPWORDS = {'the','a','an','and','or','to','of','in','on','at','is','are','я','и','в','на','к','с','что','это'}

def add_turn_to_memory_index(index: dict[str, Any], *, turn_number: int, player_action: str, narration: str, state_changes_summary: str) -> dict[str, Any]:
    text = f'Player action: {player_action}. Summary: {state_changes_summary}. Narration: {narration[:500]}'
    entry = {'id': f'turn_{turn_number:04d}', 'turn_number': turn_number, 'type': 'turn_summary', 'keywords': sorted(_keywords(text))[:40], 'text': text}
    entries = [e for e in index.setdefault('entries', []) if e.get('id') != entry['id']]
    entries.append(entry); index['entries'] = entries[-500:]; index['last_indexed_turn'] = max(int(index.get('last_indexed_turn',0)), turn_number); index.setdefault('index_version','0.4')
    return index

def retrieve_relevant_memories(player_action: str, campaign_state: Any, world_bundle: dict[str, Any], rolling_summary: dict[str, Any], limit: int, max_chars: int) -> list[dict[str, Any]]:
    query_words = _keywords(_build_query(player_action, campaign_state, world_bundle)); candidates=[]
    for entry in world_bundle.get('memory_index',{}).get('entries',[]): candidates.append(_score('memory_index', entry.get('id'), entry.get('text',''), query_words, entry.get('turn_number',0)))
    for source, domain, key, turn_key in [('npc_ledger','npcs','npcs','last_seen_turn'),('location_registry','locations','locations','last_seen_turn'),('thread_tracker','threads','threads','updated_turn'),('event_timeline','events','events','turn_created')]:
        for row in world_bundle.get(domain,{}).get(key,[]): candidates.append(_score(source,row.get('id'),json.dumps(row,ensure_ascii=False),query_words,row.get(turn_key,0)))
    results=[c for c in candidates if c['score']>0]; results.sort(key=lambda x:x['score'], reverse=True)
    out=[]; used=0
    for r in results[:limit]:
        text=r['text']
        if used+len(text)>max_chars: text=text[:max(0,max_chars-used)]
        if not text: break
        rr=dict(r); rr['text']=text; out.append(rr); used += len(text)
    return out

def _build_query(player_action: str, campaign_state: Any, world_bundle: dict[str, Any]) -> str:
    scene = campaign_state.current_scene
    open_titles = ' '.join(t.get('title','') for t in world_bundle.get('threads',{}).get('threads',[]) if t.get('status') in {'open','advanced'})
    return ' '.join([player_action, str(scene.location_id or ''), str(scene.current_decision_point or ''), ' '.join(scene.active_npc_ids), open_titles])

def _score(source: str, entity_id: str | None, text: str, query_words: set[str], turn_number: int=0) -> dict[str, Any]:
    norm=normalize_name(text); score=0
    if entity_id and entity_id in norm: score += 100
    for word in query_words:
        if word and word in norm: score += 5
    score += min(10, max(0,int(turn_number))//10)
    return {'source':source,'id':entity_id or 'unknown','score':score,'text':text}

def _keywords(text: str) -> set[str]: return {w for w in re.split(r'\s+', normalize_name(text)) if len(w)>=3 and w not in STOPWORDS}
