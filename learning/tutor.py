def teach(report):
    lessons = []

    # Give the functional exercise a useful next step instead of returning
    # an empty lesson when its restricted evaluator rejects the answer.
    functional = report.get("checks", {}).get("functional", {})
    if not functional.get("passed", True):
        lessons.append(
            "Define exactly one Python function named add with two ordinary "
            "parameters, a and b. Its body should contain one return statement "
            "that returns a + b. Do not hard-code a result or subtract; Lucy "
            "checks positive, negative, zero, large and fractional inputs."
        )

    requirements = report.get("checks", {}).get(
        "requirements", {}
    )

    failed = requirements.get("failed_requirements", [])

    knowledge = {
        "external_psram": (
            "MALLOC_CAP_SPIRAM requests external SPI RAM. "
            "Do not combine unrelated memory capabilities."
        ),
        "allocation_size": (
            "Replace heap_caps_malloc(size, ...) with "
            "heap_caps_malloc(4096, MALLOC_CAP_SPIRAM). "
            "Remove the unnecessary size parameter "
            "from the function declaration."
        ),
        "logging_header": (
            "ESP_LOGE requires esp_log.h. "
            "Alternatively, handle failure without logging."
        ),
        "cleanup": (
            "Release allocated memory using heap_caps_free."
        ),
        "failure_handling": (
            "Check whether the returned pointer is nullptr "
            "before accessing the allocated memory."
        ),
        "required_header": (
            "Include esp_heap_caps.h."
        )
    }

    for requirement in failed:
        if requirement in knowledge:
            lessons.append(knowledge[requirement])

    if not lessons:
        checks = report.get("checks", {})
        failed_groups = [
            name for name, check in checks.items()
            if isinstance(check, dict) and not check.get("passed", True)
        ]
        if failed_groups:
            lessons.append(
                "Review the failed " + ", ".join(failed_groups)
                + " check and make the smallest change that satisfies the "
                "stated requirements. Return the complete corrected solution."
            )

    return "\n".join(lessons)
