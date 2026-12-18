import sqlite3
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).resolve().parents[1]
DB = BASE / "memory/corrections.db"


def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB, timeout=30)
    db.row_factory = sqlite3.Row

    db.execute("""
        CREATE TABLE IF NOT EXISTS corrections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            question TEXT NOT NULL,
            incorrect_answer TEXT NOT NULL,
            corrected_answer TEXT NOT NULL,
            source TEXT NOT NULL,
            approved_by TEXT NOT NULL,
            created TEXT NOT NULL,
            revision_passed INTEGER DEFAULT 0,
            UNIQUE(topic, question)
        )
    """)

    db.commit()
    return db


def add_correction(
    topic, question, incorrect_answer,
    corrected_answer, source, approved_by
):
    with connect() as db:
        db.execute("""
            INSERT OR IGNORE INTO corrections (
                topic, question, incorrect_answer,
                corrected_answer, source,
                approved_by, created
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            topic, question, incorrect_answer,
            corrected_answer, source,
            approved_by, datetime.now().isoformat()
        ))


def get_corrections():
    with connect() as db:
        return [
            dict(row) for row in db.execute(
                "SELECT * FROM corrections ORDER BY id DESC"
            )
        ]


if __name__ == "__main__":
    records = get_corrections()
    print("[LUCY] EDUCATIONAL CORRECTIONS")
    print("Database:", DB)
    print("Stored corrections:", len(records))
    print("[LUCY] Corrections database operational.")


def retrieve_corrections(question, limit=3):
    import re

    stopwords = {
        "the", "and", "what", "how", "why",
        "can", "does", "lucy", "explain",
        "with", "from", "your", "about"
    }

    def keywords(text):
        return {
            word for word in re.findall(
                r"[a-z0-9]+", text.lower()
            )
            if len(word) > 2 and word not in stopwords
        }

    query = keywords(question)
    ranked = []

    for record in get_corrections():
        words = keywords(
            record["topic"] + " " + record["question"]
        )

        overlap = query & words

        if len(overlap) >= 2:
            ranked.append((len(overlap), record))

    ranked.sort(key=lambda item: item[0], reverse=True)

    results = []

    for score, record in ranked[:limit]:
        print("[CORRECTION RETRIEVED]", record["topic"])

        results.append(
            "Topic: " + record["topic"] + "\n"
            "Approved correction: "
            + record["corrected_answer"] + "\n"
            "Source: " + record["source"]
        )

    return "\n\n".join(results)


def exact_correction(question):
    import re

    def normalize(text):
        text = text.casefold().strip()
        text = re.sub(r"[?!.,]+$", "", text)
        return " ".join(text.split())

    query = normalize(question)

    matches = [
        record for record in get_corrections()
        if normalize(record["question"]) == query
    ]

    if not matches:
        return None

    answers = {
        record["corrected_answer"]
        for record in matches
    }

    if len(answers) != 1:
        print("[MEMORY] Conflicting corrections require review.")
        return None

    record = matches[0]

    print(
        "[MEMORY] Approved correction:",
        record["topic"],
        flush=True
    )

    return record["corrected_answer"]
