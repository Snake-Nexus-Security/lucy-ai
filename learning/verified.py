import re
import json

from learning.promotion import connect

STOPWORDS = {
    "the", "and", "how", "what", "why",
    "can", "does", "lucy", "your", "with",
    "from", "write", "please", "using"
}


def keywords(text):
    return {
        word for word in re.findall(
            r"[a-z0-9]+", text.lower()
        )
        if len(word) > 2 and word not in STOPWORDS
    }


def retrieve_verified(question, limit=2):
    query = keywords(question)

    with connect() as db:
        rows = db.execute("""
            SELECT subject, content, verification,
                   evidence, created
            FROM verified_knowledge
        """).fetchall()

    ranked = []

    for subject, content, verification, evidence, created in rows:
        score = len(query & keywords(subject + " " + content))

        if score >= 2:
            ranked.append((
                score, subject, content,
                verification, evidence, created
            ))

    ranked.sort(key=lambda row: row[0], reverse=True)

    results = []

    for score, subject, content, verification, evidence, created in ranked[:limit]:
        checks = json.loads(evidence)
        tests = checks.get("functional", {}).get("tests", [])

        passed = sum(t["passed"] for t in tests)

        print("[VERIFIED MEMORY]", subject)
        print(f"[EVIDENCE] {passed}/{len(tests)} tests passed")

        results.append(
            f"Subject: {subject}\n"
            f"Verification: {verification}\n"
            f"Verified on: {created}\n"
            f"Previously tested solution:\n{content}\n"
            f"Recorded tests passed: {passed}/{len(tests)}\n"
            f"Actual examination evidence:\n"
            f"{json.dumps(tests, indent=2)}\n"
            "Do not invent examination results. "
            "Newly generated code is not automatically verified."
        )

    return "\n\n".join(results)
