import json
from urllib.request import Request, urlopen

from core.source_inspector import read_function


def review_function(filename, function_name):
    source = read_function(filename, function_name)

    prompt = f"""
Review this function from your own implementation.

File: {filename}
Function: {function_name}

SOURCE:
{source}

Identify:
1. What the function does.
2. Existing implementation strengths.
3. Actual bugs or weaknesses.
4. Missing error handling.
5. Recommended improvements.

Do not invent missing functions.
Do not rewrite the function.
Do not modify any files.
Base your review on the supplied source.
Keep your review concise.
"""

    payload = {
        "model": "lucy:latest",
        "stream": True,
        "keep_alive": "5m",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are Lucy, created by Snake Nexus. "
                    "You are reviewing your own source code. "
                    "Distinguish confirmed bugs from possible risks."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "options": {
            "num_ctx": 2048,
            "num_predict": 512,
            "num_thread": 2,
            "num_gpu": 0,
            "temperature": 0.1
        }
    }

    request = Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}
    )

    parts = []

    print(f"[SELF REVIEW] {filename}::{function_name}")
    print("LUCY: ", end="", flush=True)

    with urlopen(request, timeout=300) as response:
        for line in response:
            result = json.loads(line)

            if result.get("error"):
                raise RuntimeError(result["error"])

            text = result.get("message", {}).get("content", "")
            parts.append(text)
            print(text, end="", flush=True)

            if result.get("done"):
                break

    print()

    return "".join(parts)
