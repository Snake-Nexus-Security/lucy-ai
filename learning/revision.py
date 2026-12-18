from learning.tutor import teach
import json
import re
import urllib.request

from learning.assessment import assess
from intelligence.sdk import inspect_sdk

API = "http://localhost:11434/api/chat"
MODEL = "lucy:latest"


def generate_code(prompt, system_prompt=None, num_predict=1024):
    if system_prompt is None:
        system_prompt = (
            "You are Lucy, an engineering assistant. "
            "Return only source code. "
            "Never invent SDK functions or capabilities. "
            "Follow verified compiler feedback."
        )

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {"role": "user", "content": prompt}
        ],
        "stream": False,
        "keep_alive": "5m",
        "options": {
            "temperature": 0.1,
            "num_ctx": 2048,
            "num_predict": num_predict,
            "num_thread": 2,
            "num_gpu": 0
        }
    }

    request = urllib.request.Request(
        API,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(request, timeout=300) as response:
        result = json.load(response)

    code = result["message"]["content"].strip()

    match = re.search(
        r"```(?:cpp|c\+\+|python|c)?\s*\n(.*?)```",
        code,
        re.DOTALL
    )

    return match.group(1).strip() if match else code


def revise(question, language="cpp", target="native",
           max_attempts=3, assignment=None):

    if not 1 <= max_attempts <= 3:
        raise ValueError("Maximum three attempts")

    prompt = question

    if target == "esp32s3":
        sdk = inspect_sdk()
        prompt += (
            "\nValid heap capabilities:\n"
            + ", ".join(sdk["capabilities"])
            + "\nValid heap functions:\n"
            + ", ".join(sdk["functions"])
        )

    original_prompt = prompt

    for attempt in range(1, max_attempts + 1):
        print(
            f"[ACADEMY] Examination attempt "
            f"{attempt}/{max_attempts}",
            flush=True
        )

        code = generate_code(prompt)

        print("\n[LUCY] Generated solution:\n", code)

        report = assess(code, language, target, assignment)

        if report["passed"]:
            print("[ACADEMY] Preliminary checks passed.")
            print("[ACADEMY] Level:",
                  report["verification_level"])
            print("[ACADEMY] Mastery not yet verified.")
            return report

        feedback = json.dumps(report["checks"], indent=2)
        lesson = teach(report)
        feedback += "\nTECHNICAL LESSON:\n" + lesson
        print("[TUTOR]", lesson)


        print("[ACADEMY] Examination failed.")
        print("[ACADEMY] Verification feedback:")
        print(feedback)

        prompt = (
            original_prompt
            + "\nPrevious solution:\n" + code
            + "\nIndependent verification errors:\n"
            + feedback
            + "\nCorrect the errors and return revised code."
        )

    print("[ACADEMY] Human review required.")
    return report


if __name__ == "__main__":
    revise(
        "Write a C++ function that allocates 4096 bytes "
        "of external PSRAM on ESP32-S3 using heap_caps_malloc. "
        "Include esp_heap_caps.h, allocation failure handling "
        "and proper memory cleanup.",
        language="cpp",
        target="esp32s3"
    )
