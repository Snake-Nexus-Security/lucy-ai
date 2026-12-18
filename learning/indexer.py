import sqlite3
import json
import hashlib

from learning.engine import BASE, connect, embed
from learning.chunker import chunk_document

DB = BASE / "memory/chunks.db"


def connect_chunks():
    db = sqlite3.connect(DB, timeout=30)

    db.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY,
            topic TEXT NOT NULL,
            source TEXT NOT NULL,
            section INTEGER NOT NULL,
            content TEXT NOT NULL,
            embedding TEXT NOT NULL,
            checksum TEXT UNIQUE NOT NULL
        )
    """)

    db.execute("""
        CREATE INDEX IF NOT EXISTS idx_chunk_topic
        ON chunks(topic)
    """)

    db.commit()
    return db


def index_topic(topic):
    with connect() as db:
        row = db.execute("""
            SELECT content, source FROM lessons
            WHERE topic = ?
        """, (topic,)).fetchone()

    if not row:
        print("[INDEX] Topic not found:", topic)
        return

    content, source = row
    chunks = chunk_document(content)

    with connect_chunks() as db:
        for section, chunk in enumerate(chunks, 1):
            checksum = hashlib.sha256(
                (topic + "\n" + source + "\n" + chunk).encode()
            ).hexdigest()

            exists = db.execute(
                "SELECT 1 FROM chunks WHERE checksum = ?",
                (checksum,)
            ).fetchone()

            if exists:
                continue

            vector = embed(topic + "\n" + chunk)

            db.execute("""
                INSERT OR IGNORE INTO chunks
                (topic, source, section, content,
                 embedding, checksum)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                topic, source, section, chunk,
                json.dumps(vector), checksum
            ))

            db.commit()

            print(
                f"[INDEXED] {topic} | "
                f"Section {section}/{len(chunks)}",
                flush=True
            )


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        index_topic(" ".join(sys.argv[1:]))
    else:
        with connect_chunks() as db:
            count = db.execute(
                "SELECT COUNT(*) FROM chunks"
            ).fetchone()[0]

        print("[LUCY] Indexed sections:", count)
