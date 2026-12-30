import re

# Phrases are used where the single word would give a clumsy result,
# such as "managed for a team" from "responsible for a team"
WEAK_PHRASES = {
    "helped": "assisted",
    "worked on": "developed",
    "did": "implemented",
    "made": "built",
    "used": "utilized",
    "responsible for": "managed",
}

# Whole words only, so "did" is not found in "candidate" or "made" in "self-made"
WEAK_PATTERNS = {
    weak: re.compile(r"(?<![\w-])" + weak.replace(" ", r"\s+") + r"(?![\w-])", re.IGNORECASE)
    for weak in WEAK_PHRASES
}


def rewrite_bullets(resume_text):
    suggestions = []

    for line in resume_text.split("\n"):
        for weak, strong in WEAK_PHRASES.items():
            if WEAK_PATTERNS[weak].search(line):
                suggestions.append(f"Replace '{weak}' with '{strong}' in: {line.strip()}")

    return suggestions[:10]
