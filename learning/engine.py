import json
import sqlite3
import math
import sys
from pathlib import Path
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.parse import urlencode, quote

BASE = Path(__file__).resolve().parents[1]
DB = BASE / "memory/knowledge.db"
API = "http://127.0.0.1:11434"

SUBJECTS = [
    "Python programming language",
    "C++ programming language",
    "Rust programming language",
    "Embedded system",
    "ESP32",
    "FreeRTOS",
    "Printed circuit board",
    "Integrated circuit",
    "Microcontroller",
    "Serial Peripheral Interface",
    "I2C",
    "Universal asynchronous receiver-transmitter",
    "Digital electronics",
    "Operating system",
    "Linux kernel",
    "Computer architecture",
    "Data structure",
    "Algorithm",
    "Software testing",
    "Software engineering",
    "Computer networking",
    "Cryptography",
    "Robotics",
    "Machine learning",
    "Artificial intelligence",
    "Electrical engineering",
    "Control theory",
    "Digital signal processing"
]

def connect():
    db = sqlite3.connect(DB, timeout=30)
    db.execute("""
        CREATE TABLE IF NOT EXISTS lessons (
            id INTEGER PRIMARY KEY,
            topic TEXT UNIQUE,
            content TEXT,
            source TEXT,
            embedding TEXT,
            studied TEXT
        )
    """)
    db.commit()
    return db

def request_json(url, payload=None):
    headers = {
        "User-Agent": "LucyAI/0.3 (Snake Nexus Security; https://snakenexussecurity.netlify.app)",
        "Content-Type": "application/json"
    }

    request = Request(
        url,
        data=json.dumps(payload).encode() if payload else None,
        headers=headers
    )

    with urlopen(request, timeout=180) as response:
        return json.loads(response.read(2000000))

def embed(text, query=False):
    prefix = "search_query: " if query else "search_document: "

    result = request_json(
        API + "/api/embed",
        {
            "model": "nomic-embed-text",
            "input": prefix + text,
            "keep_alive": 0,
            "options": {"num_thread": 2, "num_gpu": 0}
        }
    )

    return result["embeddings"][0]

def research(topic):
    params = urlencode({
        "action": "query",
        "prop": "extracts",
        "explaintext": 1,
        "exchars": 6000,
        "redirects": 1,
        "titles": topic,
        "format": "json"
    })

    result = request_json(
        "https://en.wikipedia.org/w/api.php?" + params
    )

    pages = result["query"]["pages"]
    page = next(iter(pages.values()))

    content = page.get("extract", "").strip()
    title = page.get("title", topic)

    if not content:
        raise RuntimeError("No educational material found")

    source = "https://en.wikipedia.org/wiki/" + quote(
        title.replace(" ", "_")
    )

    return content, source

def available_ram():
    with open("/proc/meminfo") as file:
        for line in file:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    return 0

def study():
    if available_ram() < 2048:
        print("[LUCY] Study postponed: insufficient memory.")
        return

    with connect() as db:
        completed = {
            row[0] for row in db.execute(
                "SELECT topic FROM lessons"
            )
        }

        remaining = [
            topic for topic in SUBJECTS
            if topic not in completed
        ]

        if not remaining:
            print("[LUCY] Initial curriculum completed.")
            return

        topic = remaining[0]

        print("[LUCY] Studying:", topic)

        content, source = research(topic)
        vector = embed(content)

        db.execute("""
            INSERT OR IGNORE INTO lessons
            (topic, content, source, embedding, studied)
            VALUES (?, ?, ?, ?, ?)
        """, (
            topic,
            content,
            source,
            json.dumps(vector),
            datetime.now().isoformat()
        ))

        db.commit()

    report = BASE / "reports/learning" / (
        datetime.now().strftime("%Y-%m-%d") + ".txt"
    )

    with report.open("a") as file:
        file.write(
            f"{datetime.now()}\n"
            f"Studied: {topic}\n"
            f"Source: {source}\n"
            f"Status: Indexed, not independently verified\n\n"
        )

    print("[LUCY] Knowledge stored successfully.")
    print("[LUCY] Source:", source)
    print("[LUCY] Report:", report)

def similarity(a, b):
    if len(a) != len(b):
        return 0.0

    dot = sum(x*y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x*x for x in a))
    norm_b = math.sqrt(sum(y*y for y in b))

    return dot / (norm_a * norm_b) if norm_a and norm_b else 0

def retrieve(question, limit=2, min_score=0.50):
    import re

    stopwords = {
        "lucy", "explain", "what", "how", "does",
        "using", "your", "the", "and", "about",
        "with", "from", "knowledge", "educational",
        "database", "computer", "computers"
    }

    def keywords(text):
        return {
            word for word in re.findall(
                r"[a-z0-9]+", text.lower()
            )
            if len(word) > 2 and word not in stopwords
        }

    query_words = keywords(question)

    with connect() as db:
        rows = db.execute("""
            SELECT topic, content, source, embedding
            FROM lessons
        """).fetchall()

    if not rows:
        return ""

    vector = embed(question, query=True)
    ranked = []

    for topic, content, source, stored in rows:
        if not content or not stored:
            continue

        try:
            score = similarity(vector, json.loads(stored))
        except (ValueError, TypeError):
            continue

        if not math.isfinite(score):
            continue

        title_words = keywords(topic)
        overlap = query_words & title_words

        if score < min_score:
            continue

        if query_words and not overlap:
            if score < 0.70:
                continue

        bonus = min(len(overlap) * 0.08, 0.24)

        ranked.append((
            score + bonus, score,
            topic, content, source
        ))

    ranked.sort(key=lambda row: row[0], reverse=True)

    best_score = max((r[1] for r in ranked), default=0)
    results = []
    seen_sources = set()

    for rank, score, topic, content, source in ranked:
        if len(results) >= limit:
            break

        if score < best_score - 0.10:
            continue

        if source and source in seen_sources:
            continue

        if source:
            seen_sources.add(source)

        print(
            f"[RETRIEVAL] {topic} | "
            f"similarity={score:.3f}"
        )

        results.append(
            f"Topic: {topic}\n"
            f"Source: {source}\n"
            f"Reference material: {content[:2000]}"
        )

    if not results:
        print("[RETRIEVAL] No relevant references.")

    return "\n\n".join(results)


def status():
    with connect() as db:
        rows = db.execute(
            "SELECT topic, studied FROM lessons ORDER BY id"
        ).fetchall()

    print("[LUCY] ENGINEERING EDUCATION REPORT")
    print(f"Topics indexed: {len(rows)}/{len(SUBJECTS)}")

    for topic, date in rows:
        print(f"  {topic} | {date[:10]}")

if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "study"

    if command == "study":
        study()
    elif command == "status":
        status()
    elif command == "search":
        print(retrieve(" ".join(sys.argv[2:])))
    else:
        print("Commands: study, status, search")
