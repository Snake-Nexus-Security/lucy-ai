import re
import hashlib
from pathlib import Path

SDK = (
    Path.home()
    / ".platformio/packages"
    / "framework-arduinoespressif32-libs"
    / "esp32s3/include"
)

HEADER = SDK / "heap/include/esp_heap_caps.h"


def inspect_sdk():
    content = HEADER.read_text()

    capabilities = sorted(set(re.findall(
        r"(?m)^#define\s+(MALLOC_CAP_\w+)\b",
        content
    )))

    functions = sorted(set(re.findall(
        r"(?m)^[ \t]*(?:void|size_t|esp_err_t|bool|int)"
        r"[ \t*]+(heap_caps_\w+)\s*\(",
        content
    )))

    return {
        "target": "ESP32-S3",
        "header": str(HEADER),
        "sha256": hashlib.sha256(
            content.encode()
        ).hexdigest(),
        "capabilities": capabilities,
        "functions": functions
    }


def verify_sdk_symbols(code):
    sdk = inspect_sdk()

    capabilities = set(re.findall(
        r"\bMALLOC_CAP_\w+\b", code
    ))

    functions = set(re.findall(
        r"\b(heap_caps_\w+)\s*\(", code
    ))

    unknown_caps = sorted(
        capabilities - set(sdk["capabilities"])
    )

    unknown_functions = sorted(
        functions - set(sdk["functions"])
    )

    return {
        "passed": not (
            unknown_caps or unknown_functions
        ),
        "unknown_capabilities": unknown_caps,
        "unknown_functions": unknown_functions,
        "source": sdk["header"],
        "verification": "SDK symbol inspection"
    }


if __name__ == "__main__":
    sdk = inspect_sdk()

    print("[SDK] Target:", sdk["target"])
    print("[SDK] Capabilities:", len(sdk["capabilities"]))
    print("[SDK] Functions:", len(sdk["functions"]))

    tests = [
        "heap_caps_malloc(4096, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);",
        "heap_caps_malloc(4096, MALLOC_CAP_SPIRAM | MALLOC_CAP_4KALIGN);",
        "heap_caps_get_free_size(MALLOC_CAP_INTERNAL);",
        "heap_caps_fake_function();"
    ]

    for code in tests:
        print("\n[TEST]", code)
        result = verify_sdk_symbols(code)
        print("[RESULT]", result["passed"])
        print("[INVALID CAPS]", result["unknown_capabilities"])
        print("[INVALID FUNCTIONS]", result["unknown_functions"])
