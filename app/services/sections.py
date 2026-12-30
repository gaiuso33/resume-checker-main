"""Find which sections a resume has, by looking for heading lines."""
import re

# A heading must contain one of these terms...
SECTION_TERMS = {
    "Experience": [
        "experience", "experiences", "employment", "work history", "career history",
        "job history", "professional background", "internship", "internships",
    ],
    "Education": [
        "education", "academic background", "academic history", "academic qualifications",
        "educational background", "educational qualifications", "academics",
    ],
    "Skills": [
        "skills", "skill", "competencies", "competences", "expertise", "proficiencies",
        "tech stack", "technologies",
    ],
    # Projects do not suit every job, so similar evidence counts in their place
    "Projects (or Certifications, Awards or Volunteering)": [
        "project", "projects", "portfolio",
        "certification", "certifications", "certificate", "certificates", "licenses", "licences",
        "award", "awards", "honors", "honours", "achievements", "accomplishments",
        "volunteer", "volunteering", "community service",
    ],
}

# ...and any other words must come from this list, so a sentence is not a heading
OTHER_HEADING_WORDS = set("""
    a academic activities additional and areas background career
    clinical core courses creative design development
    extracurricular freelance hard history industry interests it key languages
    leadership main major my notable of open other personal practical professional
    qualifications recent related relevant research responsibilities school selected
    set sets side soft software source strengths summary teaching technical tools
    training university work
""".split())

TERM_PATTERNS = {
    section: re.compile(r"\b(?:" + "|".join(terms) + r")\b")
    for section, terms in SECTION_TERMS.items()
}

# Headings with the spaces removed, for PDFs that split words ("EDUCA TION")
ALL_WORDS = {
    word for terms in SECTION_TERMS.values() for term in terms for word in term.split()
} | OTHER_HEADING_WORDS
SQUASHED_HEADING = re.compile("(?:" + "|".join(sorted(ALL_WORDS, key=len, reverse=True)) + ")+")
MAX_SQUASHED_LENGTH = 40


def join_spaced_letters(line):
    """Turn "W O R K  H I S T O R Y" into "WORK HISTORY"."""
    if not re.fullmatch(r"\s*\S(?:\s+\S){3,}\s*", line):
        return line
    return " ".join(re.sub(r"\s", "", word) for word in re.split(r"\s{2,}", line.strip()))


def find_terms(text):
    return [section for section, pattern in TERM_PATTERNS.items() if pattern.search(text)]


def sections_in_split_heading(text):
    """Handle "EDUCA TION", where the PDF has a gap inside a word."""
    squashed = re.sub(r"[^A-Z]", "", text).lower()
    if not text.isupper() or len(squashed) > MAX_SQUASHED_LENGTH:
        return []
    if not SQUASHED_HEADING.fullmatch(squashed):
        return []
    return [
        section for section, terms in SECTION_TERMS.items()
        if any(term.replace(" ", "") in squashed for term in terms)
    ]


def sections_in_heading(text):
    original = text
    text = re.sub(r"[^a-z]+", " ", text.lower()).strip()
    found = find_terms(text)

    leftover = text
    for pattern in TERM_PATTERNS.values():
        leftover = pattern.sub(" ", leftover)

    if found and set(leftover.split()) <= OTHER_HEADING_WORDS:
        return found
    return sections_in_split_heading(original)


def heading_text(line):
    """Return the part of a line that could be a heading, or an empty string."""
    line = join_spaced_letters(line)
    line = re.sub(r"^[^A-Za-z]+", "", line).rstrip()

    # A lowercase start or a full stop means the line is part of a sentence
    if not line[:1].isupper() or line.endswith((".", ",", ";")) and ":" not in line:
        return ""

    # "Skills: Python, SQL"
    if ":" in line:
        return line.split(":", 1)[0]

    # "EXPERIENCE Software Engineer", which PDFs can produce from two columns
    capitals = re.match(r"[A-Z]{4,}\b(?:[ &/]+[A-Z]{2,}\b)*", line)
    if capitals and re.match(r"\s.*[a-z\d]", line[capitals.end():]):
        return capitals.group()

    # "EducationB.Sc. Statistics", where the PDF lost the line break
    glued = re.match(r"[A-Z][a-z]+(?: [A-Z]?[a-z]+)*(?=[A-Z])", line)
    if glued:
        return glued.group()

    return line


def find_sections(resume_text):
    found = set()
    for line in resume_text.splitlines():
        found.update(sections_in_heading(heading_text(line)))

    return [section for section in SECTION_TERMS if section in found]


def find_missing_sections(resume_text):
    found = find_sections(resume_text)
    return [section for section in SECTION_TERMS if section not in found]
