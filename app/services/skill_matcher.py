"""Find known skills in text. The skills are listed in app/data/skills.json."""
import json
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

SKILLS_FILE = Path(__file__).resolve().parent.parent / "data" / "skills.json"

EMAIL = re.compile(r"\S{1,100}@\S{1,100}")
TERM_START = re.compile(r"(?<![a-z0-9])[a-z0-9.]", re.IGNORECASE)
CONTEXT_LENGTH = 80


def normalize(term):
    """Give "Node.js", "node js" and "NodeJS" the same key."""
    return re.sub(r"[\s.\-–]+", "", term.lower())


def term_pattern(term):
    pattern = re.escape(term.lower())
    pattern = re.sub(r"(\\ |\\-)", r"[\\s\\-–]+", pattern)
    pattern = re.sub(r"\\\.js$", r"[\\s.]?js", pattern)
    pattern = pattern.replace("/", r"\s*/\s*")

    if term[-1].isalpha():
        if len(term) > 2 and term[-1].lower() != "s":
            pattern += "s?"
        # Stops "C" matching in "C++" and "C#"
        pattern += r"(?![+#])"
    return pattern


@lru_cache(maxsize=1)
def load_skills():
    data = json.loads(SKILLS_FILE.read_text(encoding="utf-8"))

    lookup = {}
    terms = []
    for skills in data["skills"].values():
        for name, aliases in skills.items():
            for term in [name, *aliases]:
                lookup[normalize(term)] = name
                terms.append(term)

    # Longest first, so "SQL Server" is one skill and not also "SQL"
    terms.sort(key=len, reverse=True)

    # Grouped by first character, so only a few terms are tried at each word
    by_first_character = defaultdict(list)
    for term in terms:
        by_first_character[term[0].lower()].append(term_pattern(term))
    finders = {
        character: re.compile("(?:" + "|".join(patterns) + ")(?![a-z0-9])", re.IGNORECASE)
        for character, patterns in by_first_character.items()
    }

    ignored = re.compile(
        r"\b(?:" + "|".join(re.escape(phrase) for phrase in data["ignore_phrases"]) + r")\b",
        re.IGNORECASE,
    )
    return {
        "lookup": lookup,
        "finders": finders,
        "ignored": ignored,
        "everyday_words": {word.lower() for word in data["everyday_words"]},
        "case_sensitive": {term.lower(): term for term in data["case_sensitive"]},
        "implies": data["implies"],
    }


def find_terms(text, finders):
    position = 0
    while start := TERM_START.search(text, position):
        finder = finders.get(start.group().lower())
        match = finder.match(text, start.start()) if finder else None
        if match:
            yield match
        position = match.end() if match else start.end()


def is_used_as_skill(text, start, end):
    """Tell "Python, Go, R" apart from "ready to go".

    Some skill names are also everyday words, so they only count when the text
    around them looks like a list of tools or a phrase such as "using Go".
    """
    before = text[max(0, start - CONTEXT_LENGTH):start].rpartition("\n")[2]
    after = text[end:end + CONTEXT_LENGTH].partition("\n")[0]

    # "C-level", "R&D" and "C.V." are not skills
    if re.match(r"[-–&'’]\w|\s?&\s?D\b|\.\w", after):
        return False
    if re.match(r"\s+(programming|developer|language|skills|spreadsheets?|scripts?|formulas?)\b", after, re.I):
        return True
    if re.search(r"\b(in|with|using)\s+$", before, re.I):
        return True

    ends_line = re.match(r"\s*\.?\s*$", after)
    if ends_line and re.fullmatch(r"\W*", before):
        return True

    listed_before = re.search(r"[,/|;(:]\s*$", before)
    listed_after = re.match(r"\s*[,/|;)•·]", after)

    if text[start].islower():
        return bool(listed_before and (listed_after or ends_line))

    if listed_before or re.search(r"(\b(and|or|of)|&)\s+$", before, re.I):
        return True
    if ends_line and re.search(r"[•·]\s*$", before):
        return True
    # "Go, Python" counts, but a name such as "Taylor Swift, Manager" does not
    return bool(listed_after and not re.search(r"\b[A-Z]\w*\s+$", before))


def extract_skills(text):
    skills = load_skills()
    text = EMAIL.sub(" ", text)
    text = skills["ignored"].sub(" ", text)
    found = set()

    for match in find_terms(text, skills["finders"]):
        term = match.group()
        exact = skills["case_sensitive"].get(term.lower())
        if exact and term != exact:
            continue
        if term.lower() in skills["everyday_words"] and not is_used_as_skill(text, *match.span()):
            continue

        key = normalize(term)
        found.add(skills["lookup"].get(key) or skills["lookup"][key.removesuffix("s")])

    return sorted(found, key=str.lower)


def add_implied(found):
    """Someone who lists PostgreSQL also knows SQL."""
    implies = load_skills()["implies"]
    known = set(found)
    for skill in found:
        known.update(implies.get(skill, []))
    return known


def compare_skills(resume_text, job_text):
    resume_skills = set(extract_skills(resume_text))
    job_skills = set(extract_skills(job_text))
    known = add_implied(resume_skills)

    matched = sorted(job_skills & known, key=str.lower)
    missing = sorted(job_skills - known, key=str.lower)
    extra = sorted(resume_skills - job_skills, key=str.lower)

    return resume_skills, job_skills, matched, missing, extra
