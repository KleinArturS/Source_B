from __future__ import annotations
import re, string
from typing import Any
ARTICLES = {'the','a','an'}
PUNCT_TABLE = str.maketrans('', '', string.punctuation)

def normalize_name(value: str) -> str:
    if not isinstance(value, str): return ''
    value = value.strip().lower().translate(PUNCT_TABLE)
    return ' '.join(w for w in re.split(r'\s+', value) if w and w not in ARTICLES)

def score_entity_match(update: dict[str,Any], entity: dict[str,Any], entity_type: str) -> int:
    if update.get('id') and update.get('id') == entity.get('id'):
        return 100
    incoming = [normalize_name(x) for x in [update.get('name'), update.get('display_name'), update.get('title')] if x]
    existing = [normalize_name(x) for x in [entity.get('name'), entity.get('display_name'), entity.get('title')] if x]
    score = 0
    for left in incoming:
        for right in existing:
            if left and right and left == right: score = max(score, 90)
            elif left and right and (left in right or right in left): score = max(score, 60)
    aliases = entity.get('aliases', []) or []
    for alias in aliases:
        if normalize_name(alias) in incoming: score = max(score, 80)
    shared_tags = set(update.get('tags_add') or []) & set(entity.get('tags') or [])
    score += min(20, 5 * len(shared_tags))
    if entity_type == 'location' and update.get('region') and update.get('region') == entity.get('region'):
        score += 10
    return min(100, score)

def find_best_match(update: dict[str,Any], entities: list[dict[str,Any]], threshold: int, entity_type: str) -> tuple[str | None, int]:
    best_id, best_score = None, 0
    for entity in entities:
        score = score_entity_match(update, entity, entity_type)
        if score > best_score:
            best_id, best_score = entity.get('id'), score
    return (best_id, best_score) if best_id and best_score >= threshold else (None, best_score)

def find_matching_npc(update, ledger, threshold): return find_best_match(update, ledger.get('npcs',[]), threshold, 'npc')[0]
def find_matching_location(update, registry, threshold): return find_best_match(update, registry.get('locations',[]), threshold, 'location')[0]
def find_matching_faction(update, ledger, threshold): return find_best_match(update, ledger.get('factions',[]), threshold, 'faction')[0]
def find_matching_thread(update, tracker, threshold): return find_best_match(update, tracker.get('threads',[]), threshold, 'thread')[0]
def find_matching_event(update, timeline, threshold): return find_best_match(update, timeline.get('events',[]), threshold, 'event')[0]
