import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DB = BASE / "memory/revision.db"

INTERVALS = [1, 3, 7, 14, 30, 60]


def connect():
    db = sqlite3.connect(DB, timeout=30)

    db.execute("""
        CREATE TABLE IF NOT EXISTS revision (
            topic TEXT PRIMARY KEY COLLATE NOCASE,
            score REAL NOT NULL,
            stage INTEGER DEFAULT 0,
            examinations INTEGER DEFAULT 0,
            last_exam TEXT,
            next_exam TEXT
        )
    """)

    db.commit()
    return db


def schedule(topic, score):
    now = datetime.now()

    with connect() as db:
        row = db.execute(
            "SELECT stage FROM revision WHERE topic = ?",
            (topic,)
        ).fetchone()

        stage = row[0] if row else 0

        if score >= 80:
            days = INTERVALS[stage]
            stage = min(stage + 1, len(INTERVALS) - 1)
            due = now + timedelta(days=days)
        else:
            stage = 0
            due = now + timedelta(hours=2)

        db.execute("""
            INSERT INTO revision (
                topic, score, stage, examinations,
                last_exam, next_exam
            )
            VALUES (?, ?, ?, 1, ?, ?)
            ON CONFLICT(topic) DO UPDATE SET
                score = excluded.score,
                stage = excluded.stage,
                examinations = examinations + 1,
                last_exam = excluded.last_exam,
                next_exam = excluded.next_exam
        """, (
            topic, score, stage,
            now.isoformat(), due.isoformat()
        ))

    print("[REVISION] Scheduled:", topic)
    print("[REVISION] Next examination:", due)

    return due


def due_subjects(limit=5):
    with connect() as db:
        return db.execute("""
            SELECT topic, score FROM revision
            WHERE next_exam <= ?
            ORDER BY next_exam
            LIMIT ?
        """, (
            datetime.now().isoformat(), limit
        )).fetchall()


def status():
    with connect() as db:
        rows = db.execute("""
            SELECT topic, score, examinations, next_exam
            FROM revision
            ORDER BY next_exam
        """).fetchall()

    print("[ACADEMY] Scheduled subjects:", len(rows))

    for topic, score, exams, due in rows:
        print(f"\nSubject: {topic}")
        print(f"Last score: {score}%")
        print("Examinations:", exams)
        print("Next revision:", due)


if __name__ == "__main__":
    status()
