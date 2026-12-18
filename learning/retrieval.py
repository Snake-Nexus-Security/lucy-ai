import json
import math
import sqlite3
from pathlib import Path
from contextlib import closing

from learning.engine import embed, similarity
from core.relevance import relevant, keywords

BASE = Path(__file__).resolve().parents[1]
GENERIC = {"system", "systems", "development", "engineering", "research", "memory", "architecture", "project", "projects", "current", "use", "working", "work"}


def title_anchor(question, topic):
    q = keywords(question) - GENERIC
    t = keywords(topic) - GENERIC
    return bool(q & t) or (len(keywords(question) & keywords(topic)) >= 2)


def rows_from(name, sql):
    path = BASE / "memory" / name
    if not path.is_file():
        return []
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True, timeout=5)) as db:
        return db.execute(sql).fetchall()


def retrieve_chunks(question, limit=3, min_score=0.55):
    # Search both stores, without embedding or rewriting old lessons.
    candidates = []
    for topic, source, section, content, stored in rows_from(
        "chunks.db", "SELECT topic, source, section, content, embedding FROM chunks"
    ):
        candidates.append((topic, source, str(section), content, stored, "section"))
    for topic, source, content, stored in rows_from(
        "knowledge.db", "SELECT topic, source, content, embedding FROM lessons"
    ):
        candidates.append((topic, source, "full lesson", content, stored, "lesson"))
    candidates = [r for r in candidates if r[0] and r[3] and r[4]
                  and title_anchor(question, r[0]) and relevant(question, r[0], r[3])]
    if not candidates:
        print("[PRECISION] No relevant title-anchored references.")
        return ""
    vector = embed(question, query=True)
    ranked = []
    for topic, source, section, content, stored, kind in candidates:
        try:
            score = similarity(vector, json.loads(stored))
        except (ValueError, TypeError, OverflowError):
            continue
        if math.isfinite(score) and score >= min_score:
            ranked.append((score + (0.015 if kind == "section" else 0), score, topic, source, section, content, kind))
    ranked.sort(key=lambda r: r[0], reverse=True)
    if not ranked:
        print("[PRECISION] No relevant references above threshold.")
        return ""
    best = max(r[1] for r in ranked)
    results, seen = [], set()
    for _, score, topic, source, section, content, kind in ranked:
        if len(results) >= limit:
            break
        if topic.casefold() in seen or score < best - 0.10:
            continue
        seen.add(topic.casefold())
        print(f"[PRECISION] {topic} | {kind} {section} | Score: {score:.3f}")
        if source and source.startswith("https://github.com/"):
            print("[GITHUB SOURCE]", source, flush=True)
        results.append(f"Topic: {topic}\nSource: {source}\nSection: {section}\nReference material (indexed, not independently verified):\n{content[:850]}")
    return "\n\n".join(results)


if __name__ == "__main__":
    import sys
    print(retrieve_chunks(" ".join(sys.argv[1:])))
