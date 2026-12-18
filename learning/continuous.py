import time
import logging

from learning.engine import study, connect, SUBJECTS, BASE

logging.basicConfig(
    filename=BASE / "logs/learning.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

print("[LUCY] Autonomous education activated.")
print("[LUCY] Engineering curriculum loaded.")
print("[LUCY] Independent study commencing.")

while True:
    try:
        with connect() as db:
            completed = db.execute(
                "SELECT COUNT(*) FROM lessons"
            ).fetchone()[0]

        if completed >= len(SUBJECTS):
            print("[LUCY] Initial curriculum completed.")
            break

        study()

        print("[LUCY] Resting for 60 seconds.")
        time.sleep(60)

    except KeyboardInterrupt:
        print("\n[LUCY] Education paused by creator.")
        break

    except Exception as error:
        logging.exception("Learning error")
        print(f"[LUCY] Study error: {error}")
        print("[LUCY] Retrying in 120 seconds.")
        time.sleep(120)
