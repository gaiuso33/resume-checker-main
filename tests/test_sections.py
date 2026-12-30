from io import BytesIO

import pytest
from reportlab.pdfgen import canvas

from app import create_app
from app.services.scoring import calculate_structure_score
from app.services.sections import find_missing_sections, find_sections


@pytest.mark.parametrize("line, sections", [
    ("Experience", ["Experience"]),
    ("WORK EXPERIENCE", ["Experience"]),
    ("Work History", ["Experience"]),
    ("Employment History:", ["Experience"]),
    ("Professional Background", ["Experience"]),
    ("Internships", ["Experience"]),
    ("Academic Background", ["Education"]),
    ("Education & Certifications", ["Education"]),
    ("Technical Skills", ["Skills"]),
    ("Core Competencies", ["Skills"]),
    ("Skills: Python, SQL", ["Skills"]),
    ("Personal Projects", ["Projects"]),
    ("Skills and Projects", ["Skills", "Projects"]),
    ("• 2. Education", ["Education"]),
    ("E D U C A T I O N", ["Education"]),
    ("W O R K  H I S T O R Y", ["Experience"]),
    ("EXPERIENCE Software Engineer, 2024", ["Experience"]),
    ("WORK EXPERIENCE 2020 - 2024", ["Experience"]),
    ("EDUCA TION", ["Education"]),
    ("EDUCA TION B.Sc. Statistics", ["Education"]),
    ("TECHNI CAL SKI LLS", ["Skills"]),
    ("EducationB.Sc. Statistics", ["Education"]),
    ("Work ExperienceSales Assistant", ["Experience"]),
])
def test_headings_are_recognised(line, sections):
    assert find_sections(line) == sections


@pytest.mark.parametrize("line", [
    "inexperienced, skillset, uneducated",
    "Inexperienced",
    "5 years of experience in sales",
    "Experience with Python and Flask",
    "I have strong communication skills",
    "Skills.",
    "experience",
    "Worked on projects for the Ministry of Education",
    "Project Manager, Acme Ltd",
    "PROJECT MANAGER, Acme Ltd",
    "PROJECT MANAGER Acme Ltd",
    "INEXPERIENCED",
    "GitHub",
    "Led projects: website and app",
    "",
])
def test_mentions_are_not_headings(line):
    assert find_sections(line) == []


def test_score_counts_sections():
    resume = "Work History\nSold shoes\nEducation\nB.Sc. Statistics"

    assert calculate_structure_score(resume) == 50
    assert find_missing_sections(resume) == ["Skills", "Projects"]
    assert calculate_structure_score("inexperienced, skillset, uneducated") == 0


def analyze(*lines):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    for i, line in enumerate(lines):
        pdf.drawString(40, 800 - 20 * i, line)
    pdf.save()
    buffer.seek(0)
    return create_app().test_client().post("/", data={
        "resume": (buffer, "cv.pdf"),
        "job_description": "Python",
    }).text


def test_page_lists_missing_sections():
    page = analyze("Experience", "Education", "Built things with Python")

    assert "Sections not found: Skills, Projects" in page
    assert "find these sections: Skills, Projects" in page


def test_page_says_when_nothing_is_missing():
    page = analyze("Experience", "Education", "Skills", "Projects")

    assert "All main sections found" in page
    assert "find these sections" not in page
