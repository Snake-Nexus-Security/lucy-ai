import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DB = BASE / "memory/curriculum.db"

PRIORITIES = {
    "esp32": 100,
    "psram": 95,
    "pseudo-static ram": 95,
    "freertos": 95,
    "embedded": 90,
    "memory management": 90,
    "python": 90,
    "c++": 90,
    "microcontroller": 85,
    "debugging": 85,
    "software testing": 85,
    "linux": 85,
    "electronics": 80,
    "cybersecurity": 80,
    "network": 75,
    "cryptography": 75,
    "algorithm": 75,
    "mathematics": 75,
    "artificial intelligence": 75,
    "machine learning": 75,
    "semiconductor": 60,
    "memory": 60,
    "processor": 60
}


def priority(topic):
    name = topic.lower()

    return max(
        (
            score
            for keyword, score in PRIORITIES.items()
            if keyword in name
        ),
        default=10
    )


def select_subjects(limit=10):
    with sqlite3.connect(DB, timeout=30) as db:
        rows = db.execute("""
            SELECT topic, attempts
            FROM curriculum
            WHERE status = 'pending'
            AND attempts < 3
        """).fetchall()

    ranked = [
        {
            "topic": topic,
            "priority": priority(topic),
            "attempts": attempts
        }
        for topic, attempts in rows
    ]

    ranked.sort(
        key=lambda item: (
            -item["priority"],
            item["attempts"],
            item["topic"].lower()
        )
    )

    return ranked[:limit]


if __name__ == "__main__":
    print("[LUCY ACADEMY] Priority curriculum")

    for number, subject in enumerate(
        select_subjects(20), 1
    ):
        print(
            f'{number:02d}. {subject["topic"]}'
            f' | Priority: {subject["priority"]}'
            f' | Attempts: {subject["attempts"]}'
        )
