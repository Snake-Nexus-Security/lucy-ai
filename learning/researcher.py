from learning.exam_runner import examine
import json
from datetime import datetime

from learning.engine import connect, research, embed
from learning.curriculum import select_subjects
from learning.indexer import index_topic
from learning.discovery import connect as curriculum_connect


def study_topic(topic):
    print("[RESEARCH] Studying:", topic, flush=True)

    with connect() as db:
        existing = db.execute(
            "SELECT topic FROM lessons WHERE topic = ?",
            (topic,)
        ).fetchone()

    if not existing:
        from learning.internet import SOURCES, fetch

        if topic in SOURCES:
            print("[SOURCE] Official technical documentation")
            content, source = fetch(SOURCES[topic])
        else:
            content, source = research(topic)

        if not content or len(content) < 200:
            raise ValueError("Insufficient research material")

        vector = embed(content)

        with connect() as db:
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

    index_topic(topic)

    with curriculum_connect() as db:
        db.execute("""
            UPDATE curriculum
            SET status = 'indexed'
            WHERE topic = ?
        """, (topic,))

    print("[RESEARCH] Indexed:", topic)


def run(limit=3):
    # Lucy public reference expansion: nonfatal, one source per research invocation.
    try:
        from learning.web_library import run_one as public_study
        public_study()
    except Exception as error:
        print("[WEB STUDY] Skipped:", error, flush=True)
    subjects = select_subjects(limit)

    completed = 0
    failed = 0

    for subject in subjects:
        topic = subject["topic"]

        try:
            study_topic(topic)
            completed += 1

            try:
                print("[ACADEMY] Examining:", topic)
                result = examine(topic, count=5)

                if result is None:
                    print("[ACADEMY] Insufficient exam material.")
                elif result["passed"]:
                    print("[ACADEMY] Recognition exam passed.")
                else:
                    print("[ACADEMY] Revision required.")

            except Exception as error:
                print("[EXAM ERROR]", topic, error)


        except Exception as error:
            failed += 1
            print("[RESEARCH ERROR]", topic, error)

            with curriculum_connect() as db:
                db.execute("""
                    UPDATE curriculum
                    SET attempts = attempts + 1
                    WHERE topic = ?
                """, (topic,))

    print("\n[RESEARCH] Session complete.")
    print("Subjects indexed:", completed)
    print("Failed:", failed)


if __name__ == "__main__":
    run()
