from core.weather import weather_report
import json
import subprocess
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).resolve().parent

from core.voice import speak

def morning_briefing():
    now = datetime.now()
    current = now.strftime("%H:%M")

    with open(BASE / "data/schedule.json") as file:
        schedule = sorted(
            json.load(file),
            key=lambda e: e["time"]
        )

    past = [e for e in schedule if e["time"] <= current]
    upcoming = [e for e in schedule if e["time"] > current]

    if now.hour < 12:
        greeting = "Good morning"
    elif now.hour < 18:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"

    message = (
        f"{greeting}, sir. "
        f"It is currently {now.strftime('%I:%M %p')}. "
        f"Today is {now.strftime('%A, %d %B %Y')}. "
    )

    if now.hour < 9:
        message += "Your morning briefing is ready. "
    else:
        message += "I have reviewed your daily schedule. "

    if past:
        message += (
            f"{len(past)} scheduled activities have reached "
            "their allocated start times. "
        )

        if upcoming:
            message += (
                f"Your current scheduled activity is "
                f"{past[-1]['task']}. "
            )

    if upcoming:
        message += (
            f"You have {len(upcoming)} remaining "
            "scheduled activities today. "
        )

        for event in upcoming:
            time = datetime.strptime(
                event["time"], "%H:%M"
            ).strftime("%I:%M %p")

            message += f"At {time}, {event['task']}. "
    else:
        message += (
            "There are no further scheduled activities today. "
            "I recommend saving your work and enjoying your evening. "
        )

    try:
        from learning.statistics import education_summary
        message += "Here is my educational progress report. "
        message += education_summary() + " "
    except Exception as error:
        print("[ACADEMY REPORT ERROR]", error)
        message += "My educational report is currently unavailable. "

    message += "I am at your service, sir."

    message += " " + weather_report()
    speak(message)


if __name__ == "__main__":
    morning_briefing()
