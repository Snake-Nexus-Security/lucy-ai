import re
import random

from learning.engine import connect

STOPWORDS = {
    "which", "their", "there", "these", "those",
    "where", "while", "would", "could", "should",
    "because", "however", "through", "within",
    "being", "other", "often", "usually", "using"
}


def generate_exam(topic, count=5, focus_terms=None):
    with connect() as db:
        row = db.execute(
            "SELECT content, source FROM lessons WHERE topic = ?",
            (topic,)
        ).fetchone()

    if not row:
        raise ValueError("Subject not indexed")

    content, source = row
    if not content:
        return []

    sentences = re.split(r"(?<=[.!?])\s+", content)
    focus = {str(term).strip().casefold() for term in (focus_terms or []) if str(term).strip()}

    vocabulary = sorted({
        word.lower()
        for word in re.findall(r"\b[a-zA-Z]{4,}\b", content)
        if word.lower() not in STOPWORDS
    })

    if len(vocabulary) < 4:
        return []

    question_pool = []
    for sentence_index, sentence in enumerate(sentences):
        if not 35 <= len(sentence) <= 500:
            continue

        word_candidates = [
            word for word in vocabulary
            if len(re.findall(
                rf"\b{re.escape(word)}\b",
                sentence, re.I
            )) == 1
        ]

        if not word_candidates:
            continue

        nearby = []
        for offset in (-1, 1, -2, 2):
            index = sentence_index + offset
            if 0 <= index < len(sentences):
                neighbour = sentences[index].strip()
                if len(neighbour) >= 35:
                    nearby.append(neighbour)
            if len(nearby) == 2:
                break
        context = " ".join(nearby)[:700]
        random.shuffle(word_candidates)
        for correct in word_candidates:
            focused = correct.casefold() in focus
            question_pool.append((not focused, sentence_index, sentence, correct, context))

    random.shuffle(question_pool)
    question_pool.sort(key=lambda item: item[0])
    questions = []
    per_sentence = {}
    deferred = []

    for item in question_pool:
        _, sentence_index, sentence, correct, context = item
        # Prefer distinct sentences, while still allowing short source pages
        # to produce the requested question count from separate key terms.
        if per_sentence.get(sentence_index, 0) >= 2:
            deferred.append(item)
            continue
        per_sentence[sentence_index] = per_sentence.get(sentence_index, 0) + 1

        masked = re.sub(
            rf"\b{re.escape(correct)}\b",
            "________",
            sentence,
            count=1,
            flags=re.I
        )
        lesson_context = context or masked

        alternatives = random.sample(
            [word for word in vocabulary if word != correct],
            3
        )

        options = alternatives + [correct]
        random.shuffle(options)

        questions.append({
            "topic": topic,
            "question": masked,
            "lesson_context": lesson_context,
            "concept": correct,
            "options": dict(zip("ABCD", options)),
            "correct": "ABCD"[options.index(correct)],
            "source": source
        })

        if len(questions) >= count:
            break

    if len(questions) < count:
        for _, _, sentence, correct, context in deferred:
            masked = re.sub(
                rf"\b{re.escape(correct)}\b",
                "________",
                sentence,
                count=1,
                flags=re.I
            )
            lesson_context = context or masked
            alternatives = random.sample(
                [word for word in vocabulary if word != correct], 3
            )
            options = alternatives + [correct]
            random.shuffle(options)
            questions.append({
                "topic": topic,
                "question": masked,
                "lesson_context": lesson_context,
                "concept": correct,
                "options": dict(zip("ABCD", options)),
                "correct": "ABCD"[options.index(correct)],
                "source": source
            })
            if len(questions) >= count:
                break

    return questions


if __name__ == "__main__":
    import sys
    import json

    topic = " ".join(sys.argv[1:])

    print(json.dumps(
        generate_exam(topic),
        indent=2
    ))
