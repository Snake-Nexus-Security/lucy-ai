import json
from functools import lru_cache

from learning.repetition import due_subjects
from learning.exam_runner import examine
from learning.engine import available_ram
from learning.mastery import connect as mastery_connect
from learning.mastery import sync_recognition_history


@lru_cache(maxsize=1)
def ensure_progress_linked():
    return sync_recognition_history(announce=False)


def previous_failed_concepts(topic):
    """Return the missed terms saved for this topic's next retest."""
    with mastery_connect() as db:
        row = db.execute(
            "SELECT review_focus FROM recognition_progress "
            "WHERE subject = ? COLLATE NOCASE",
            (topic,)
        ).fetchone()
    if not row or not row[0]:
        return []
    try:
        return list(dict.fromkeys(json.loads(row[0])))
    except (TypeError, ValueError):
        return []


def run(limit=5):
    ensure_progress_linked()
    subjects = due_subjects(limit)

    print("[REVISION] Subjects due:", len(subjects))

    completed = 0
    failed = 0

    for topic, previous_score in subjects:

        if available_ram() < 2500:
            print("[SAFETY] Insufficient available RAM.")
            break

        print("\n[REVISION] Subject:", topic)
        print("[REVISION] Previous score:", previous_score)

        try:
            focus_terms = previous_failed_concepts(topic)
            if focus_terms:
                print("[REVISION] Retesting missed concepts:", ", ".join(focus_terms))
            report = examine(topic, count=5, focus_terms=focus_terms)

            if report is None:
                print("[REVISION] Insufficient material.")
                failed += 1
                continue

            completed += 1

            difference = report["score"] - previous_score

            print("[REVISION] Current score:", report["score"])
            print(f"[REVISION] Change: {difference:+.1f} points")

        except Exception as error:
            failed += 1
            print("[REVISION ERROR]", error)

    print("\n[REVISION] Session complete.")
    print("Completed:", completed)
    print("Errors:", failed)


if __name__ == "__main__":
    run()
