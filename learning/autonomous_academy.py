from learning.revision_runner import run as revise_due
import argparse
import time
from datetime import datetime

from learning.researcher import run as research
from learning.academy import run as examine
from learning.engine import available_ram

MIN_RAM_MB = 2500


def run(cycles=1, subjects=3):
    print("[AUTONOMOUS ACADEMY] Started")
    print("[TIME]", datetime.now().isoformat())

    for cycle in range(1, cycles + 1):

        if available_ram() < MIN_RAM_MB:
            print("[SAFETY] Insufficient available RAM.")
            break

        print(f"\n[CYCLE] {cycle}/{cycles}")

        print("[PHASE 0] Scheduled revisions")
        revise_due(limit=5)

        print("[PHASE 1] Research and indexing")
        research(limit=subjects)

        if available_ram() < MIN_RAM_MB:
            print("[SAFETY] Examination postponed.")
            break

        print("[PHASE 2] Education and examination")
        examine()

        print("[CYCLE] Completed.")

        if cycle < cycles:
            time.sleep(60)

    print("[AUTONOMOUS ACADEMY] Session finished.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--cycles", type=int, default=1
    )

    parser.add_argument(
        "--subjects", type=int, default=3
    )

    args = parser.parse_args()

    if not 1 <= args.cycles <= 100:
        parser.error("Cycles must be between 1 and 100.")

    if not 1 <= args.subjects <= 20:
        parser.error("Subjects must be between 1 and 20.")

    run(args.cycles, args.subjects)
