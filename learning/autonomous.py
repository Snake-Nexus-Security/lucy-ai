import time
import json
from datetime import datetime

from learning.engine import (
    BASE,
    SUBJECTS,
    connect,
    research,
    embed,
    available_ram
)

from learning.discovery import (
    connect as queue_connect,
    discover
)

MAX_TOPICS = 10000
COOLDOWN = 60

def initialize():
    with queue_connect() as db:
        for topic in SUBJECTS:
            db.execute("""
                INSERT OR IGNORE INTO curriculum
                (topic, discovered_from)
                VALUES (?, 'Initial curriculum')
            """, (topic,))

    with connect() as db:
        completed = db.execute(
            "SELECT topic FROM lessons"
        ).fetchall()

    with queue_connect() as db:
        for (topic,) in completed:
            db.execute("""
                UPDATE curriculum
                SET status = 'indexed'
                WHERE topic = ?
            """, (topic,))

def next_topic():
    with queue_connect() as db:
        return db.execute("""
            SELECT topic FROM curriculum
            WHERE status = 'pending'
            AND attempts < 3
            ORDER BY rowid
            LIMIT 1
        """).fetchone()

def learn(topic):
    print(f"[LUCY] Studying: {topic}", flush=True)

    content, source = research(topic)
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

    with queue_connect() as db:
        db.execute("""
            UPDATE curriculum
            SET status = 'indexed'
            WHERE topic = ?
        """, (topic,))

    report = BASE / "reports/learning" / (
        datetime.now().strftime("%Y-%m-%d") + ".txt"
    )

    with report.open("a") as file:
        file.write(
            f"{datetime.now()}\n"
            f"Studied: {topic}\n"
            f"Source: {source}\n"
            "Status: Indexed, not independently verified\n\n"
        )

    print("[LUCY] Knowledge stored.")

    try:
        discover(topic)
    except Exception as error:
        print("[DISCOVERY ERROR]", error)

def main():
    initialize()

    print("[LUCY] Autonomous education online.")
    print("[LUCY] Dynamic curriculum activated.")

    while True:
        try:
            if available_ram() < 2048:
                print("[LUCY] Low memory. Pausing education.")
                time.sleep(120)
                continue

            with connect() as db:
                total = db.execute(
                    "SELECT COUNT(*) FROM lessons"
                ).fetchone()[0]

            if total >= MAX_TOPICS:
                print("[LUCY] Knowledge limit reached.")
                break

            row = next_topic()

            if not row:
                print("[LUCY] No pending subjects.")
                break

            topic = row[0]

            try:
                learn(topic)
            except Exception as error:
                print("[LEARNING ERROR]", error)

                with queue_connect() as db:
                    db.execute("""
                        UPDATE curriculum
                        SET attempts = attempts + 1
                        WHERE topic = ?
                    """, (topic,))

                time.sleep(120)
                continue

            print("[LUCY] Preparing next lesson.")
            time.sleep(COOLDOWN)

        except KeyboardInterrupt:
            print("\n[LUCY] Education paused, sir.")
            break

if __name__ == "__main__":
    main()
