import re


def route(question):
    q = question.lower().strip()

    if any(p in q for p in (
        "what have you learned",
        "what did you learn",
        "educational progress",
        "academy status",
        "study progress"
    )):
        return "academy"

    if any(p in q for p in (
        "my schedule", "my appointments",
        "my day", "my tasks"
    )):
        return "schedule"

    no_code = bool(re.search(
        r"\b(?:do not|don't|never|without)\s+"
        r"(?:writing|generating|write|generate|rewrite|provide)\b",
        q
    ))

    programming = bool(re.search(
        r"\b(write|generate|debug|fix|implement|"
        r"compile|rewrite|refactor)\b",
        q
    ))

    review = bool(re.search(
        r"\b(review|analyse|analyze|explain|evaluate|"
        r"inspect|mistake|weaknesses|critique)\b",
        q
    ))

    if no_code:
        return "review" if review else "technical"

    if programming:
        return "programming"

    if review:
        return "review"

    if re.search(
        r"\b(esp32|psram|sram|firmware|bluetooth|ble|"
        r"linux|kernel|python|arduino|memory|heap|"
        r"electronics|cybersecurity|network|encryption|"
        r"research|engineering|i2c|spi|uart|freertos|"
        r"sqlite|sql|database|rowcount|compiler|"
        r"authentication|validation)\b",
        q
    ) or "c++" in q:
        return "technical"

    return "conversation"


def token_limit(mode):
    return {
        "conversation": 384,
        "schedule": 256,
        "technical": 512,
        "programming": 1024,
        "review": 512,
        "academy": 256
    }.get(mode, 256)
