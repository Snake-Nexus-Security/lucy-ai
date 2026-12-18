import json
from datetime import datetime
from pathlib import Path

from intelligence.compiler import verify_code
from intelligence.sdk import verify_sdk_symbols

BASE = Path(__file__).resolve().parents[1]
REPORTS = BASE / "reports/verification"
REPORTS.mkdir(parents=True, exist_ok=True)


def assess(code, language="cpp", target="native",
           assignment=None):
    if target == "esp32s3" and language == "cpp":
        checks = {
            "sdk_symbols": verify_sdk_symbols(code)
        }
        level = "symbol inspection"

    elif target == "native":
        checks = {
            "compiler": verify_code(code, language)
        }
        level = "syntax verification"

    else:
        raise ValueError("Unsupported examination target")

    if assignment == "psram":
        from learning.requirements import verify_psram_assignment
        checks["requirements"] = verify_psram_assignment(code)
        level += " + assignment checks"
    elif assignment == "arithmetic":
        from learning.functional import verify_arithmetic
        checks["functional"] = verify_arithmetic(code)
        level += " + functional verification"
    elif assignment is not None:
        raise ValueError("Unknown assignment")

    passed = all(
        check["passed"] for check in checks.values()
    )

    report = {
        "timestamp": datetime.now().isoformat(),
        "language": language,
        "target": target,
        "passed": passed,
        "verification_level": level,
        "mastery_verified": False,
        "source_code": code,
        "checks": checks
    }

    filename = datetime.now().strftime(
        "%Y%m%d-%H%M%S-%f.json"
    )

    (REPORTS / filename).write_text(
        json.dumps(report, indent=2)
    )

    return report


if __name__ == "__main__":
    exams = [
        (
            "Native C++",
            "int main() { return 0; }",
            "cpp", "native"
        ),
        (
            "Python",
            "print('Lucy Academy')",
            "python", "native"
        ),
        (
            "ESP32-S3 valid allocation",
            "heap_caps_malloc(4096, MALLOC_CAP_SPIRAM);",
            "cpp", "esp32s3"
        ),
        (
            "ESP32-S3 invalid allocation",
            "heap_caps_malloc(4096, MALLOC_CAP_4KALIGN);",
            "cpp", "esp32s3"
        )
    ]

    for name, code, language, target in exams:
        result = assess(code, language, target)

        print("\n[EXAM]", name)
        print("[PASSED]", result["passed"])
        print("[LEVEL]", result["verification_level"])
        print("[MASTERY]", result["mastery_verified"])

        if not result["passed"]:
            print(json.dumps(result["checks"], indent=2))
