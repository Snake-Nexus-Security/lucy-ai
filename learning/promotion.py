import sqlite3
import hashlib
import json
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).resolve().parents[1]
DB = BASE / "memory/verified.db"


def connect():
    db = sqlite3.connect(DB, timeout=30)

    db.execute("""
        CREATE TABLE IF NOT EXISTS verified_knowledge (
            id INTEGER PRIMARY KEY,
            subject TEXT NOT NULL,
            content TEXT NOT NULL,
            evidence TEXT NOT NULL,
            verification TEXT NOT NULL,
            checksum TEXT UNIQUE NOT NULL,
            created TEXT NOT NULL
        )
    """)

    db.commit()
    return db


def promote(subject, result):
    if not result.get("passed"):
        return False

    functional = result.get("checks", {}).get("functional")

    if not functional or not functional.get("passed"):
        print("[MEMORY] Insufficient functional evidence.")
        return False

    tests = functional.get("tests", [])

    if not tests or not all(t["passed"] for t in tests):
        return False

    content = result["source_code"]

    checksum = hashlib.sha256(
        (subject + "\n" + content).encode()
    ).hexdigest()

    with connect() as db:
        cursor = db.execute("""
            INSERT OR IGNORE INTO verified_knowledge (
                subject, content, evidence,
                verification, checksum, created
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            subject,
            content,
            json.dumps(result["checks"]),
            result["verification_level"],
            checksum,
            datetime.now().isoformat()
        ))

        inserted = cursor.rowcount == 1

    if inserted:
        print("[MEMORY] Validated knowledge stored:", subject)
    else:
        print("[MEMORY] Knowledge already exists:", subject)

    return inserted


def status():
    with connect() as db:
        rows = db.execute("""
            SELECT subject, verification, created
            FROM verified_knowledge
            ORDER BY created DESC
        """).fetchall()

    print("[MEMORY] Verified records:", len(rows))

    for subject, verification, created in rows:
        print("\nSubject:", subject)
        print("Verification:", verification)
        print("Created:", created)


if __name__ == "__main__":
    status()
