import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def count(database, query):
    path = BASE / "memory" / database

    if not path.exists():
        return 0

    with sqlite3.connect(path, timeout=30) as db:
        return db.execute(query).fetchone()[0]


def recognition_link_count(query):
    path = BASE / "memory/mastery.db"
    if not path.exists():
        return 0
    try:
        with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
            return db.execute(query).fetchone()[0] or 0
    except sqlite3.Error:
        return 0


def statistics():
    return {
        "indexed_subjects": count(
            "knowledge.db",
            "SELECT COUNT(*) FROM lessons"
        ),
        "technical_sections": count(
            "chunks.db",
            "SELECT COUNT(*) FROM chunks"
        ),
        "pending_subjects": count(
            "curriculum.db",
            "SELECT COUNT(*) FROM curriculum WHERE status='pending'"
        ),
        "verified_records": count(
            "verified.db",
            "SELECT COUNT(*) FROM verified_knowledge"
        ),
        "recognition_subjects": count(
            "revision.db",
            "SELECT COUNT(*) FROM revision"
        ),
        "recognition_linked_subjects": recognition_link_count(
            "SELECT COUNT(*) FROM recognition_progress WHERE lesson_linked=1"
        ),
        "linked_recognition_passes": recognition_link_count(
            "SELECT COUNT(*) FROM recognition_progress WHERE lesson_linked=1 AND score>=80"
        ),
        "linked_recognition_needs_revision": recognition_link_count(
            "SELECT COUNT(*) FROM recognition_progress WHERE lesson_linked=1 AND score<80"
        ),
        "recognition_passes": count(
            "revision.db",
            "SELECT COUNT(*) FROM revision WHERE score >= 80"
        ),
        "revision_required": count(
            "revision.db",
            "SELECT COUNT(*) FROM revision WHERE score < 80"
        ),
        "corrections": count(
            "corrections.db",
            "SELECT COUNT(*) FROM corrections"
        )
    }


def education_summary():
    s = statistics()

    return (
        "My educational database contains "
        f"{s['indexed_subjects']} indexed subjects "
        f"and {s['technical_sections']} searchable technical sections. "
        f"{s['pending_subjects']} subjects remain pending. "
        f"Recognition results are linked to indexed lesson sources for "
        f"{s['recognition_linked_subjects']} assessed subjects. "
        f"{s['linked_recognition_passes']} currently pass and "
        f"{s['linked_recognition_needs_revision']} need focused revision. "
        f"I have {s['verified_records']} functionally validated "
        "knowledge records; recognition passes do not count as functional mastery. "
        f"{s['corrections']} permanent technical corrections."
    )


if __name__ == "__main__":
    print("[LUCY ACADEMY] EDUCATIONAL STATISTICS")

    for key, value in statistics().items():
        print(f"{key.replace('_', ' ').title()}: {value}")

    print("\n[BRIEFING]")
    print(education_summary())
