import re


def verify_psram_assignment(code):
    checks = {
        "required_header": bool(re.search(
            r'#include\s*[<"]esp_heap_caps\.h[>"]',
            code
        )),
        "external_psram": bool(re.search(
            r'heap_caps_malloc\s*\([^;]*\bMALLOC_CAP_SPIRAM\b',
            code
        )),
        "allocation_size": bool(re.search(
            r'heap_caps_malloc\s*\(\s*4096\s*,',
            code
        )),
        "cleanup": bool(re.search(
            r'\bheap_caps_free\s*\(',
            code
        )),
        "failure_handling": bool(re.search(
            r'if\s*\([^)]*(?:NULL|nullptr|!)',
            code
        )),
        "logging_header": (
            "ESP_LOG" not in code
            or "esp_log.h" in code
        )
    }

    return {
        "passed": all(checks.values()),
        "checks": checks,
        "failed_requirements": [
            name for name, passed in checks.items()
            if not passed
        ],
        "verification": "assignment-specific static checks"
    }


if __name__ == "__main__":
    bad = """
#include <esp_heap_caps.h>
void* allocate(size_t size) {
    return heap_caps_malloc(size, MALLOC_CAP_32BIT);
}
"""

    good = """
#include <esp_heap_caps.h>
void test_buffer() {
    void* ptr = heap_caps_malloc(
        4096, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT
    );
    if (!ptr) {
        return;
    }
    heap_caps_free(ptr);
}
"""

    for name, code in [
        ("Incorrect solution", bad),
        ("Reference solution", good)
    ]:
        print(name)
        print(verify_psram_assignment(code))
