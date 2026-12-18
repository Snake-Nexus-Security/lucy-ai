import json
import time
import random
from datetime import datetime, timedelta
from pathlib import Path

from learning.engine import (
    BASE, connect, embed, research,
    available_ram, request_json
)

from learning.discovery import (
    connect as queue_connect, discover
)

from learning.internet import SOURCES, fetch

API = "http://127.0.0.1:11434/api/chat"

now = datetime.now()
deadline = now.replace(
    hour=7, minute=55, second=0, microsecond=0
)

if deadline <= now:
    deadline += timedelta(days=1)

PRIORITIES = [
    "Static random-access memory",
    "Dynamic random-access memory",
    "Flash memory",
    "Memory fragmentation",
    "I2C",
    "Serial Peripheral Interface",
    "Universal asynchronous receiver-transmitter",
    "Voltage regulator",
    "Low-dropout regulator",
    "Buck converter",
    "MOSFET",
    "Bipolar junction transistor",
    "Decoupling capacitor",
    "FreeRTOS",
    "Deadlock",
    "Direct memory access",
    "Interrupt",
    "Watchdog timer",
    "Oscilloscope",
    "Logic analyzer",
]

def initialize():
    with queue_connect() as db:
        for topic in list(SOURCES) + PRIORITIES:
            db.execute("""
                INSERT OR IGNORE INTO curriculum
                (topic, discovered_from)
                VALUES (?, 'Examination 002 revision')
            """, (topic,))

def candidates():
    with queue_connect() as db:
        return db.execute("""
            SELECT topic FROM curriculum
            WHERE status = 'pending'
            AND attempts < 3
            ORDER BY
                CASE WHEN discovered_from =
                'Examination 002 revision'
                THEN 0 ELSE 1 END,
                rowid
            LIMIT 25
        """).fetchall()

def choose_topic():
    rows = candidates()

    if not rows:
        return None

    topics = [row[0] for row in rows]

    prompt = (
        "Choose your next educational subject. "
        "Your examination score was 130/200. "
        "Embedded systems and electronics require revision. "
        "Choose exactly one subject from this list. "
        "Return only its exact title:\n"
        + "\n".join(topics)
    )

    try:
        result = request_json(API, {
            "model": "lucy",
            "stream": False,
            "keep_alive": 0,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "options": {
                "num_predict": 60,
                "num_thread": 2,
                "num_gpu": 0,
                "temperature": 0.3
            }
        })

        choice = result["message"]["content"].strip()

        for topic in topics:
            if choice.casefold() == topic.casefold():
                return topic

    except Exception as error:
        print("[SELECTION ERROR]", error, flush=True)

    return topics[0]

def learn(topic):
    if topic in SOURCES:
        content, source = fetch(SOURCES[topic])
    else:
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
            UPDATE curriculum SET status = 'indexed'
            WHERE topic = ?
        """, (topic,))

    report = BASE / "reports/learning" / (
        datetime.now().strftime("%Y-%m-%d") + ".txt"
    )

    report.parent.mkdir(parents=True, exist_ok=True)

    with report.open("a") as file:
        file.write(
            f"{datetime.now()}\n"
            f"Subject: {topic}\n"
            f"Source: {source}\n"
            "Status: Indexed, not verified mastery\n\n"
        )

    print("[LUCY] Knowledge stored:", topic, flush=True)
    print("[LUCY] Source:", source, flush=True)

    if topic not in SOURCES:
        try:
            discover(topic)
        except Exception as error:
            print("[DISCOVERY ERROR]", error, flush=True)

def main():
    initialize()
    print("[LUCY] Independent night shift activated.")
    print("[LUCY] Education deadline:", deadline)
    print("[LUCY] Examination revision prioritized.")

    completed = 0

    while datetime.now() < deadline:

        if available_ram() < 2500:
            print("[LUCY] Memory protection active.")
            time.sleep(60)
            continue

        with connect() as db:
            total = db.execute(
                "SELECT COUNT(*) FROM lessons"
            ).fetchone()[0]

        if total >= 10000:
            break

        topic = choose_topic()

        if not topic:
            break

        if datetime.now() >= deadline:
            break

        print("[LUCY] Selected subject:", topic, flush=True)

        try:
            learn(topic)
            completed += 1

        except Exception as error:
            print("[RESEARCH ERROR]", error, flush=True)

            with queue_connect() as db:
                db.execute("""
                    UPDATE curriculum
                    SET attempts = attempts + 1
                    WHERE topic = ?
                """, (topic,))

        remaining = (deadline - datetime.now()).total_seconds()

        if remaining > 0:
            time.sleep(min(60, remaining))

    print("[LUCY] Night shift completed.")
    print("[LUCY] Subjects processed:", completed)
    print("[LUCY] Morning briefing pending.")

if __name__ == "__main__":
    main()
