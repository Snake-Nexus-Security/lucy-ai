import sqlite3
import json
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).resolve().parents[1]


def education_report():
    today = datetime.now().strftime("%Y-%m-%d")

    with sqlite3.connect(
        BASE / "memory/knowledge.db", timeout=30
    ) as db:

        total = db.execute(
            "SELECT COUNT(*) FROM lessons"
        ).fetchone()[0]

        studied_today = db.execute(
            "SELECT COUNT(*) FROM lessons "
            "WHERE studied LIKE ?",
            (today + "%",)
        ).fetchone()[0]

        recent = db.execute(
            "SELECT topic FROM lessons "
            "ORDER BY id DESC LIMIT 15"
        ).fetchall()

    with sqlite3.connect(
        BASE / "memory/curriculum.db", timeout=30
    ) as db:

        curriculum = db.execute(
            "SELECT COUNT(*) FROM curriculum"
        ).fetchone()[0]

        pending = db.execute(
            "SELECT COUNT(*) FROM curriculum "
            "WHERE status = 'pending'"
        ).fetchone()[0]

    report = [
        f"Total indexed lessons: {total}",
        f"Lessons indexed today: {studied_today}",
        f"Total curriculum: {curriculum}",
        f"Pending subjects: {pending}",
        "Most recently indexed subjects:"
    ]

    report.extend(row[0] for row in recent)

    exams = sorted(
        (BASE / "reports/examinations").glob("*.json")
    )

    if exams:
        exam = json.loads(exams[-1].read_text())

        report.append(
            f"Latest examination: {exam['score']}"
            f" out of {exam['maximum']}"
        )

        report.append("Revision required:")

        for item in exam.get("revision_required", []):
            report.append(item["question"])
            report.append(
                "Correct answer: " + item["correct_text"]
            )

    report.append(
        "Indexed information does not establish mastery. "
        "Improvement must be confirmed through examinations."
    )

    return "\n".join(report)


if __name__ == "__main__":
    print(education_report())
