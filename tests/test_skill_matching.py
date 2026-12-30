import json
import time
from io import BytesIO

import pytest
from PyPDF2 import PdfReader
from reportlab.pdfgen import canvas

from app import create_app
from app.services.recommendations import generate_recommendations
from app.services.scoring import calculate_overall_score, calculate_skill_score
from app.services.skill_matcher import SKILLS_FILE, compare_skills, extract_skills, normalize

DATA = json.loads(SKILLS_FILE.read_text(encoding="utf-8"))
TERMS = [
    (term, name)
    for skills in DATA["skills"].values()
    for name, aliases in skills.items()
    for term in [name, *aliases]
]


def analyze(job_description):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(40, 800, "Skills: Python")
    pdf.save()
    buffer.seek(0)
    return create_app().test_client().post("/", data={
        "resume": (buffer, "cv.pdf"),
        "job_description": job_description,
    })


def test_every_listed_spelling_finds_its_own_skill():
    wrong = {
        term: extract_skills(f"using {term}")
        for term, name in TERMS
        if extract_skills(f"using {term}") != [name]
    }
    assert wrong == {}


def test_no_spelling_belongs_to_two_skills():
    owners = {}
    for term, name in TERMS:
        assert owners.setdefault(normalize(term), name) == name, term


def test_settings_refer_to_listed_skills():
    names = {name for _, name in TERMS}
    terms = {term for term, _ in TERMS}

    assert set(DATA["everyday_words"]) <= names
    assert set(DATA["case_sensitive"]) <= terms
    for skill, implied in DATA["implies"].items():
        assert {skill, *implied} <= names


@pytest.mark.parametrize("text, expected", [
    ("We need TypeScript, AWS, PostgreSQL, Kubernetes", ["AWS", "Kubernetes", "PostgreSQL", "TypeScript"]),
    ("nodejs, Node JS and Node.js", ["Node.js"]),
    ("REST APIs", ["REST API"]),
    ("machine-learning", ["Machine Learning"]),
    ("machine\nlearning", ["Machine Learning"]),
    ("C, C++, C# and .NET", [".NET", "C", "C#", "C++"]),
    ("CI / CD pipelines", ["CI/CD"]),
    ("SQL Server", ["SQL Server"]),
    ("Registered nurse with CPR and patient care", ["CPR", "Nursing", "Patient Care"]),
    ("Bookkeeping, payroll and QuickBooks", ["Bookkeeping", "Payroll", "QuickBooks"]),
])
def test_skills_are_found_once(text, expected):
    assert extract_skills(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Python, Go, R", ["Go", "Python", "R"]),
    ("python, go, r", ["Go", "Python", "R"]),
    ("Tools\n• Excel\n• Word", ["Excel", "Word"]),
    ("Reporting in Excel", ["Excel", "Reporting"]),
    ("Go above and beyond, ready to go", []),
    ("You will excel in this role and spread the word", []),
    ("Work with C-level executives in R&D", []),
    ("React quickly to change", []),
    ("Taylor Swift, Manager", []),
    ("me@python.com", []),
    ("inject 5 ml", []),
])
def test_everyday_words_only_count_as_skills_in_context(text, expected):
    assert extract_skills(text) == expected


def test_specific_skill_covers_the_general_one():
    _, _, matched, missing, extra = compare_skills("PostgreSQL", "SQL, Docker")

    assert (matched, missing, extra) == (["SQL"], ["Docker"], ["PostgreSQL"])


def test_general_skill_does_not_cover_the_specific_one():
    _, _, matched, missing, _ = compare_skills("SQL", "PostgreSQL")

    assert (matched, missing) == ([], ["PostgreSQL"])


def test_long_text_is_fast():
    start = time.perf_counter()
    extract_skills("Led the team using Python and Go for all things. " * 10000)

    # Takes well under a second. The limit is loose so slow machines still pass.
    assert time.perf_counter() - start < 10


def test_no_score_without_job_skills():
    assert calculate_skill_score(set(), []) is None
    assert calculate_overall_score(None, 100) is None
    assert "Excellent match" not in " ".join(generate_recommendations(set(), []))


def test_page_and_report_say_when_no_skills_are_recognised():
    page = analyze("Come and join us, it will be fun").text

    assert "We didn't recognise any skills" in page
    assert "N/A" in page
    assert "None%" not in page
    assert "scoreChart\" class" not in page

    report = create_app().test_client().post("/export/pdf", json={
        "overall_score": None, "skill_score": None, "structure_score": 25,
    })
    assert report.status_code == 200
    assert "Not available" in PdfReader(BytesIO(report.data)).pages[0].extract_text()


def test_page_says_how_many_skills_the_score_is_based_on():
    assert "Your resume shows 1 of the 2 skills" in analyze("Python and Docker").text
