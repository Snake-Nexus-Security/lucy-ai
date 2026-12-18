def build_lesson(objective, references, requirements,
                 restrictions=None):

    sections = [
        "LEARNING OBJECTIVE:",
        objective,
        "",
        "TECHNICAL REFERENCES:"
    ]

    sections.extend(references)
    sections.append("")
    sections.append("REQUIREMENTS:")

    for number, requirement in enumerate(requirements, 1):
        sections.append(f"{number}. {requirement}")

    if restrictions:
        sections.append("")
        sections.append("RESTRICTIONS:")
        sections.extend(restrictions)

    sections.append("")
    sections.append("Return only the requested solution.")

    return "\n".join(sections)
