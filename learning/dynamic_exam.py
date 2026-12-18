import json
import re
from datetime import datetime
from pathlib import Path

from learning.engine import connect
from learning.revision import generate_code

BASE = Path(__file__).resolve().parents[1]
REPORTS = BASE / "reports/examinations"
REPORTS.mkdir(parents=True, exist_ok=True)


def examine_topic(topic):
    with connect() as db:
        row = db.execute("""
            SELECT content, source FROM lessons
            WHERE topic = ?
        """, (topic,)).fetchone()

    if not row:
        return None

    content, source = row

    sentences = re.split(r'(?<=[.!?])\s+', content)

    candidates = [
        sentence.strip()
        for sentence in sentences
        if 60 <= len(sentence.strip()) <= 350
    ]

    if not candidates:
        return None

    sentence = candidates[0]

    prompt = (
        f"Subject: {topic}\n"
        f"Reference: {content[:4000]}\n\n"
        "Copy the following sentence exactly from "
        "the reference material.\n"
        f"Sentence begins: {sentence[:40]}\n"
        "Return only the complete sentence."
    )

    answer = generate_code(
        prompt,
        system_prompt=(
            "You are Lucy completing a source extraction exercise. "
            "Copy the requested sentence exactly from the supplied "
            "reference. Return only that sentence."
        ),
        num_predict=256
    ).strip()

    expected = " ".join(sentence.split())
    actual = " ".join(answer.split())

    passed = actual == expected

    report = {
        "topic": topic,
        "source": source,
        "timestamp": datetime.now().isoformat(),
        "expected": expected,
        "answer": actual,
        "passed": passed,
        "verification": "source extraction",
        "mastery_verified": False
    }

    filename = datetime.now().strftime(
        "dynamic-%Y%m%d-%H%M%S-%f.json"
    )

    (REPORTS / filename).write_text(
        json.dumps(report, indent=2)
    )

    print("[EXAM]", topic)
    print("[EXPECTED]", expected)
    print("[ANSWER]", actual)
    print("[PASSED]", passed)

    return report


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        raise SystemExit("Specify a subject.")

    examine_topic(" ".join(sys.argv[1:]))
