import subprocess
import json
import time
import logging

from datetime import datetime
from lucy import BASE, speak, morning_briefing

logging.basicConfig(
    filename=BASE / "logs/scheduler.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

announced = set()
active_date = None
academy_process = None

def announce(task):
    name = task.lower()

    if "coffee" in name:
        speak(
            "Sir, I believe a coffee break is in order. "
            "Even brilliant minds require maintenance."
        )
    elif "lunch" in name:
        speak(
            "Sir, it is time for lunch. "
            "I recommend stepping away from your workstation."
        )
    elif "end of" in name:
        speak(
            "Sir, today's scheduled operations have concluded. "
            "Please ensure your work is saved and backed up. "
            "Excellent work today."
        )
    else:
        speak(
            f"Sir, your scheduled activity is now due. "
            f"{task}."
        )

print("[LUCY] Autonomous scheduler online.")
logging.info("Scheduler started")

while True:
    try:
        now = datetime.now()
        today = now.date()
        current = now.strftime("%H:%M")

        if active_date != today:
            announced.clear()
            active_date = today

        with open(BASE / "data/schedule.json") as file:
            schedule = json.load(file)

        if current == "22:00" and "academy" not in announced:
            if academy_process is None or academy_process.poll() is not None:
                with open(BASE / "logs/academy-output.log", "a") as output:
                    academy_process = subprocess.Popen(
                        [
                            str(BASE / ".venv/bin/python"),
                            "-u", "-m", "learning.night_academy",
                            "--cycles", "100"
                        ],
                        cwd=BASE,
                        stdout=output,
                        stderr=subprocess.STDOUT
                    )

                announced.add("academy")
                logging.info("Night Academy started")

        if current == "08:00" and "wake" not in announced:
            announced.add("wake")
            morning_briefing()

        for event in schedule:
            key = (event["time"], event["task"])

            if event["time"] == current and key not in announced:
                announced.add(key)
                logging.info("Announcing: %s", event["task"])
                announce(event["task"])

    except Exception:
        logging.exception("Scheduler error")

    time.sleep(5)
