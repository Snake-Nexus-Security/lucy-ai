import re


def chunk_document(content, max_chars=1800, overlap=250):
    if not 0 <= overlap < max_chars:
        raise ValueError("Invalid chunk overlap")

    chunks = []

    sections = re.split(
        r"(?m)(?=^={2,6}\s*.+?\s*={2,6}\s*$)",
        content.strip()
    )

    for section in sections:
        section = section.strip()

        if not section:
            continue

        start = 0

        while start < len(section):
            end = min(start + max_chars, len(section))

            if end < len(section):
                boundary = section.rfind(
                    "\n", start + max_chars // 2, end
                )

                if boundary == -1:
                    boundary = section.rfind(
                        " ", start + max_chars // 2, end
                    )

                if boundary > start:
                    end = boundary

            chunk = section[start:end].strip()

            if chunk:
                chunks.append(chunk)

            if end >= len(section):
                break

            start = max(start + 1, end - overlap)

    return chunks
