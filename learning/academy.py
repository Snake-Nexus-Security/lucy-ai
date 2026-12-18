from learning.promotion import promote
from learning.mastery import record_session
import json
from datetime import datetime
from pathlib import Path

from learning.teacher import build_lesson
from learning.revision import generate_code
from learning.assessment import assess
from learning.tutor import teach

BASE = Path(__file__).resolve().parents[1]
REPORTS = BASE / "reports/mastery"
REPORTS.mkdir(parents=True, exist_ok=True)

CURRICULUM = [
    {
        "subject": "ESP32-S3 PSRAM allocation",
        "language": "cpp",
        "target": "esp32s3",
        "assignment": "psram",
        "objective": (
            "Write one C++ function named test_psram() "
            "that takes no parameters."
        ),
        "references": [
            "void *heap_caps_malloc(size_t size, uint32_t caps);",
            "void heap_caps_free(void *ptr);",
            "MALLOC_CAP_SPIRAM selects external PSRAM.",
            "MALLOC_CAP_8BIT allows byte access."
        ],
        "requirements": [
            "Include esp_heap_caps.h.",
            "Allocate exactly 4096 bytes.",
            "Check whether the pointer is nullptr.",
            "Return if allocation fails.",
            "Free the buffer before returning."
        ],
        "restrictions": [
            "Do not use logging.",
            "Do not create additional functions."
        ]
    },
    {
        "subject": "Python arithmetic functions",
        "language": "python",
        "target": "native",
        "assignment": "arithmetic",
        "objective": "Write a Python function named add(a, b).",
        "references": [
            "Python uses + for numeric addition.",
            "Use return to return a value."
        ],
        "requirements": [
            "Accept two numeric arguments.",
            "Return their sum."
        ],
        "restrictions": [
            "Do not import external packages."
        ]
    }
]


def educate(subject):
    print("\n[ACADEMY] Studying:", subject["subject"])

    lesson = build_lesson(
        subject["objective"],
        subject["references"],
        subject["requirements"],
        subject["restrictions"]
    )

    prompt = lesson
    attempts = []

    for attempt in range(1, 4):
        print(f"[EXAM] Attempt {attempt}/3", flush=True)

        code = generate_code(prompt)

        result = assess(
            code,
            subject["language"],
            subject["target"],
            subject["assignment"]
        )

        attempts.append(result)

        if result["passed"]:
            print("[EXAM] Preliminary checks passed.")
            break

        feedback = teach(result)

        prompt = (
            lesson
            + "\nCORRECTIVE LESSON:\n"
            + feedback
            + "\nVERIFICATION ERRORS:\n"
            + json.dumps(result["checks"])
        )

        print("[EXAM] Revision required.")

    report = {
        "subject": subject["subject"],
        "timestamp": datetime.now().isoformat(),
        "passed": result["passed"],
        "mastery_verified": False,
        "attempts": attempts,
        "knowledge_promoted": False
    }

    filename = datetime.now().strftime(
        "academy-%Y%m%d-%H%M%S-%f.json"
    )

    (REPORTS / filename).write_text(
        json.dumps(report, indent=2)
    )

    report["knowledge_promoted"] = promote(
        subject["subject"], result
    )

    (REPORTS / filename).write_text(
        json.dumps(report, indent=2)
    )

    record_session(report)

    return report


def run():
    print("[LUCY ACADEMY] Education session started.")

    results = []

    for subject in CURRICULUM:
        try:
            results.append(educate(subject))
        except Exception as error:
            print("[ACADEMY ERROR]", error)

    passed = sum(r["passed"] for r in results)

    print("\n[LUCY ACADEMY] Session complete.")
    print("Subjects assigned:", len(CURRICULUM))
    print("Subjects assessed:", len(results))
    print("Preliminary passes:", passed)
    print("Verified mastery:", 0)
    print("Knowledge promoted:", sum(r["knowledge_promoted"] for r in results))
    print("Reports:", REPORTS)


if __name__ == "__main__":
    run()
