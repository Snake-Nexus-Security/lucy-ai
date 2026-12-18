import time
import fcntl
from pathlib import Path
from datetime import datetime, timedelta

from learning.researcher import run as research
from learning.revision_runner import run as revise
from learning.academy import run as examine
from learning.engine import available_ram

BASE = Path(__file__).resolve().parents[1]

MIN_RAM_MB = 2500
COOLDOWN = 60
LOW_RAM_WAIT = 300
PRACTICAL_INTERVAL = 5


def log(message):
    line = f"[{datetime.now().isoformat()}] {message}"
    print(line, flush=True)

    with (BASE / "logs/night-academy.log").open("a") as f:
        f.write(line + "\n")


def deadline():
    now = datetime.now()

    end = now.replace(
        hour=7, minute=55,
        second=0, microsecond=0
    )

    if end <= now:
        end += timedelta(days=1)

    return end


def run(max_cycles=100):
    lock = (BASE / "cache/night-academy.lock").open("a")

    try:
        fcntl.flock(
            lock,
            fcntl.LOCK_EX | fcntl.LOCK_NB
        )
    except BlockingIOError:
        print("[ACADEMY] Already running.")
        lock.close()
        return

    end = deadline()
    cycle = 0

    try:
        log("[ACADEMY] Night education started.")
        log(f"[ACADEMY] Deadline: {end}")

        while datetime.now() < end and cycle < max_cycles:

            if available_ram() < MIN_RAM_MB:
                log("[SAFETY] Low RAM. Pausing.")
                time.sleep(LOW_RAM_WAIT)
                continue

            cycle += 1

            log(f"[ACADEMY] Cycle {cycle}")

            try:
                revise(limit=2)

                if datetime.now() >= end:
                    break

                research(limit=1)

                if datetime.now() >= end:
                    break

                if cycle % PRACTICAL_INTERVAL == 0:
                    if available_ram() >= MIN_RAM_MB:
                        examine()

            except Exception as error:
                log(f"[ERROR] {error}")

            if cycle < max_cycles:
                remaining = (end - datetime.now()).total_seconds()

                if remaining > 0:
                    time.sleep(min(COOLDOWN, remaining))

    except KeyboardInterrupt:
        log("[ACADEMY] Stopped by operator.")

    finally:
        log(f"[ACADEMY] Cycles completed or attempted: {cycle}")
        log("[ACADEMY] Session finished.")
        lock.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--cycles", type=int, default=100)
    args = parser.parse_args()

    if not 1 <= args.cycles <= 100:
        parser.error("Cycles must be between 1 and 100.")

    run(args.cycles)
