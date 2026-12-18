import sqlite3
from pathlib import Path
from datetime import datetime
from contextlib import closing
from functools import lru_cache
import json

BASE = Path(__file__).resolve().parents[1]
DB = BASE / "memory/mastery.db"


def connect():
    db = sqlite3.connect(DB, timeout=30)

    db.execute("""
        CREATE TABLE IF NOT EXISTS mastery (
            subject TEXT PRIMARY KEY,
            sessions INTEGER DEFAULT 0,
            attempts INTEGER DEFAULT 0,
            preliminary_passes INTEGER DEFAULT 0,
            verified_mastery INTEGER DEFAULT 0,
            knowledge_promoted INTEGER DEFAULT 0,
            last_studied TEXT
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS recognition_progress (
            subject TEXT PRIMARY KEY COLLATE NOCASE,
            score REAL NOT NULL,
            examinations INTEGER NOT NULL,
            outcome TEXT NOT NULL,
            lesson_linked INTEGER NOT NULL DEFAULT 0,
            indexed_sections INTEGER NOT NULL DEFAULT 0,
            review_focus TEXT NOT NULL DEFAULT '[]',
            last_exam TEXT,
            next_exam TEXT
        )
    """)

    columns = {row[1] for row in db.execute(
        "PRAGMA table_info(recognition_progress)"
    )}
    if "review_focus" not in columns:
        db.execute(
            "ALTER TABLE recognition_progress "
            "ADD COLUMN review_focus TEXT NOT NULL DEFAULT '[]'"
        )

    db.commit()
    return db


@lru_cache(maxsize=1)
def historical_review_focus():
    """Index missed concepts from the latest saved exam per subject."""
    reports_dir = BASE / "reports/examinations"
    latest = {}
    for path in sorted(
        reports_dir.glob("recognition-*.json"),
        key=lambda item: item.name,
        reverse=True
    ):
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        subject = str(report.get("subject", "")).casefold()
        if not subject or subject in latest:
            continue
        concepts = []
        for note in report.get("review_notes", []):
            concept = note.get("concept")
            if concept and concept not in concepts:
                concepts.append(concept)
        if not concepts:
            for result in report.get("results", []):
                if result.get("passed"):
                    continue
                concept = result.get("concept") or result.get("options", {}).get(
                    result.get("correct")
                )
                if concept and concept not in concepts:
                    concepts.append(concept)
        latest[subject] = concepts
    return latest


def sync_recognition_history(topic=None, announce=True, review_focus=None):
    """Link recognition results to their indexed lesson and chunk records."""
    revision_db = BASE / "memory/revision.db"
    knowledge_db = BASE / "memory/knowledge.db"
    chunks_db = BASE / "memory/chunks.db"
    where = " WHERE topic = ? COLLATE NOCASE" if topic else ""

    with closing(sqlite3.connect(
        revision_db.resolve().as_uri() + "?mode=ro", uri=True, timeout=5
    )) as db:
        results = db.execute(
            "SELECT topic, score, examinations, last_exam, next_exam "
            "FROM revision" + where,
            (topic,) if topic else ()
        ).fetchall()

    if not results:
        return 0

    with closing(sqlite3.connect(
        knowledge_db.resolve().as_uri() + "?mode=ro", uri=True, timeout=5
    )) as db:
        lessons = {row[0].casefold() for row in db.execute(
            "SELECT topic FROM lessons WHERE topic IS NOT NULL"
        )}

    section_counts = {}
    if chunks_db.exists():
        with closing(sqlite3.connect(
            chunks_db.resolve().as_uri() + "?mode=ro", uri=True, timeout=5
        )) as db:
            for name, count in db.execute(
                "SELECT topic, COUNT(*) FROM chunks GROUP BY topic"
            ):
                section_counts[name.casefold()] = count

    if review_focus is not None:
        focus_index = {str(topic).casefold(): review_focus}
        stored_focus = {}
        recover_focus = set()
    else:
        with connect() as db:
            stored_focus = {
                subject.casefold(): focus
                for subject, focus in db.execute(
                    "SELECT subject, review_focus FROM recognition_progress"
                )
            }
        recover_focus = {
            subject.casefold() for subject, score, *_ in results
            if subject.casefold() not in stored_focus
            or (score < 80 and stored_focus[subject.casefold()] == "[]")
        }
        focus_index = (
            historical_review_focus() if recover_focus else {}
        )

    with connect() as db:
        for subject, score, examinations, last_exam, next_exam in results:
            linked = int(subject.casefold() in lessons)
            sections = section_counts.get(subject.casefold(), 0)
            focus_value = (
                focus_index.get(subject.casefold(), [])
                if review_focus is not None or subject.casefold() in recover_focus
                else json.loads(stored_focus.get(subject.casefold(), "[]"))
            )
            db.execute("""
                INSERT INTO recognition_progress (
                    subject, score, examinations, outcome,
                    lesson_linked, indexed_sections, review_focus,
                    last_exam, next_exam
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(subject) DO UPDATE SET
                    score = excluded.score,
                    examinations = excluded.examinations,
                    outcome = excluded.outcome,
                    lesson_linked = excluded.lesson_linked,
                    indexed_sections = excluded.indexed_sections,
                    review_focus = excluded.review_focus,
                    last_exam = excluded.last_exam,
                    next_exam = excluded.next_exam
            """, (
                subject, score, examinations,
                "passed" if score >= 80 else "needs revision",
                linked, sections,
                json.dumps(focus_value),
                last_exam, next_exam
            ))

        total, linked, passed, needs_revision = db.execute("""
            SELECT COUNT(*),
                   SUM(lesson_linked),
                   SUM(CASE WHEN score >= 80 THEN 1 ELSE 0 END),
                   SUM(CASE WHEN score < 80 THEN 1 ELSE 0 END)
            FROM recognition_progress
        """).fetchone()

    if announce:
        print(
            "[LEARNING LINK] Recognition results connected:",
            f"{linked or 0}/{total} indexed lessons;",
            f"{passed or 0} currently pass;",
            f"{needs_revision or 0} need revision."
        )
    return len(results)


def record_recognition(report):
    focus = list(dict.fromkeys(
        note["concept"] for note in report.get("review_notes", [])
        if note.get("concept")
    ))
    return sync_recognition_history(
        report["subject"], announce=False,
        review_focus=focus
    )


def record_session(report):
    with connect() as db:
        db.execute("""
            INSERT INTO mastery (
                subject, sessions, attempts,
                preliminary_passes, last_studied
            )
            VALUES (?, 1, ?, ?, ?)
            ON CONFLICT(subject) DO UPDATE SET
                sessions = sessions + 1,
                attempts = attempts + excluded.attempts,
                preliminary_passes = preliminary_passes
                    + excluded.preliminary_passes,
                last_studied = excluded.last_studied
        """, (
            report["subject"],
            len(report["attempts"]),
            int(report["passed"]),
            datetime.now().isoformat()
        ))


def status():
    with connect() as db:
        rows = db.execute("""
            SELECT subject, sessions, attempts,
                   preliminary_passes, verified_mastery
            FROM mastery
            ORDER BY subject
        """).fetchall()

    print("[LUCY ACADEMY] Educational records")

    for subject, sessions, attempts, passes, mastery in rows:
        print("\nSubject:", subject)
        print("Study sessions:", sessions)
        print("Examination attempts:", attempts)
        print("Preliminary passes:", passes)
        print("Verified mastery:", bool(mastery))

    with connect() as db:
        progress = db.execute("""
            SELECT COUNT(*), SUM(lesson_linked),
                   SUM(CASE WHEN score >= 80 THEN 1 ELSE 0 END),
                   SUM(CASE WHEN score < 80 THEN 1 ELSE 0 END)
            FROM recognition_progress
        """).fetchone()
    total, linked, passed, needs_revision = progress
    print("\n[LEARNING LINK] Recognition progress")
    print("Assessed subjects:", total or 0)
    print("Linked indexed lessons:", linked or 0)
    print("Latest passes:", passed or 0)
    print("Needs revision:", needs_revision or 0)
    print("Recognition scores are not functional mastery.")


if __name__ == "__main__":
    import sys
    if "--sync" in sys.argv:
        sync_recognition_history()
    status()
