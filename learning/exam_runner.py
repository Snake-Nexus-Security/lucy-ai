from learning.repetition import schedule
import json
import re
from datetime import datetime
from pathlib import Path

from learning.exam_generator import generate_exam
from learning.revision import generate_code

BASE = Path(__file__).resolve().parents[1]
REPORTS = BASE / "reports/examinations"
REPORTS.mkdir(parents=True, exist_ok=True)


def examine(topic, count=5, focus_terms=None):
    questions = generate_exam(topic, count, focus_terms=focus_terms)

    if len(questions) < count:
        print(
            "[EXAM] Insufficient source material for a fair retest. "
            f"Generated {len(questions)} of {count} questions; no score was recorded."
        )
        return None

    results = []

    print("[EXAM] Subject:", topic)

    for number, question in enumerate(questions, 1):

        options = "\n".join(
            f"{key}. {value}"
            for key, value in question["options"].items()
        )

        prompt = (
            "Use the lesson notes to answer this source-based question. "
            "The notes come from Lucy's indexed lesson for this subject.\n\n"
            "LESSON NOTES:\n"
            + (question.get("lesson_context") or "No nearby lesson excerpt is available.")
            + "\n\nChoose the word that completes the statement. "
            "Return only A, B, C or D.\n\n"
            + question["question"]
            + "\n" + options
        )

        response = generate_code(
            prompt,
            system_prompt=(
                "You are Lucy taking a source-based multiple-choice exam. "
                "Choose the option best supported by the lesson text. "
                "Return exactly one capital letter: A, B, C or D."
            ),
            num_predict=8
        ).strip().upper()

        match = re.fullmatch(
            r"([ABCD])(?:[.)](?:\s+.+)?)?",
            response
        )
        answer = match.group(1) if match else None

        correct = answer == question["correct"]

        results.append({
            **question,
            "answer": answer,
            "raw_response": response,
            "passed": correct
        })

        print(
            f"[QUESTION {number}/{len(questions)}] "
            f"{'PASS' if correct else 'FAIL'}",
            flush=True
        )

    passed = sum(r["passed"] for r in results)
    score = 100 * passed / len(results)
    review_notes = []
    for result in results:
        if result["passed"]:
            continue
        correct_text = result.get("options", {}).get(result.get("correct"))
        if not correct_text:
            continue
        review_notes.append({
            "concept": result.get("concept", correct_text),
            "corrected_statement": result["question"].replace("________", correct_text),
            "source": result.get("source", "")
        })

    report = {
        "subject": topic,
        "timestamp": datetime.now().isoformat(),
        "questions": len(results),
        "correct": passed,
        "score": score,
        "passed": len(results) >= 5 and score >= 80,
        "verification": "source-based recognition",
        "lesson_linked": any(result.get("source") for result in results),
        "lesson_notes_used": sum(
            bool(result.get("lesson_context")) for result in results
        ),
        "focus_terms": list(focus_terms or []),
        "review_notes": review_notes,
        "mastery_verified": False,
        "knowledge_promoted": False,
        "results": results
    }

    filename = datetime.now().strftime(
        "recognition-%Y%m%d-%H%M%S-%f.json"
    )

    (REPORTS / filename).write_text(
        json.dumps(report, indent=2)
    )

    print("\n[EXAMINATION COMPLETE]")
    print("Subject:", topic)
    print("Correct:", passed, "/", len(results))
    print(f"Score: {score:.1f}%")
    print("Passed:", report["passed"])

    if review_notes:
        print("\n[REVIEW] Study these source-based corrections before the retest:")
        for note in review_notes:
            print("[MISSED CONCEPT]", note["concept"])
            print("[CORRECT FACT]", note["corrected_statement"])
            print("[SOURCE]", note["source"])

    schedule(topic, report["score"])

    from learning.mastery import record_recognition
    record_recognition(report)

    return report


if __name__ == "__main__":
    import sys
    examine(" ".join(sys.argv[1:]))
