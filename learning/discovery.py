import sqlite3
from urllib.parse import urlencode

from learning.engine import BASE, request_json

QUEUE = BASE / "memory/curriculum.db"

KEYWORDS = (
    "programming", "compiler", "algorithm",
    "computer", "software", "hardware",
    "electronics", "circuit", "processor",
    "microcontroller", "embedded", "memory",
    "linux", "kernel", "driver", "firmware",
    "robotics", "sensor", "network", "protocol",
    "engineering", "computing", "architecture",
    "debugging", "operating system", "esp32",
    "freertos", "semiconductor", "transistor"
)

def connect():
    db = sqlite3.connect(QUEUE, timeout=30)

    db.execute("""
        CREATE TABLE IF NOT EXISTS curriculum (
            topic TEXT PRIMARY KEY COLLATE NOCASE,
            discovered_from TEXT,
            status TEXT DEFAULT 'pending',
            attempts INTEGER DEFAULT 0
        )
    """)

    db.commit()
    return db

def discover(topic):
    params = urlencode({
        "action": "query",
        "prop": "links",
        "titles": topic,
        "redirects": 1,
        "plnamespace": 0,
        "pllimit": 200,
        "format": "json"
    })

    result = request_json(
        "https://en.wikipedia.org/w/api.php?" + params
    )

    pages = result["query"]["pages"]
    added = 0

    with connect() as db:
        for page in pages.values():
            for link in page.get("links", []):
                name = link["title"]

                if name.casefold() == topic.casefold():
                    continue

                if not any(
                    word in name.lower()
                    for word in KEYWORDS
                ):
                    continue

                cursor = db.execute("""
                    INSERT OR IGNORE INTO curriculum
                    (topic, discovered_from)
                    VALUES (?, ?)
                """, (name, topic))

                if cursor.rowcount:
                    added += 1
                    print("[DISCOVERED]", name)

                if added >= 10:
                    break

    print(f"[LUCY] Discovered {added} new topics.")
    return added

if __name__ == "__main__":
    import sys

    topic = " ".join(sys.argv[1:]) or "ESP32"
    discover(topic)
