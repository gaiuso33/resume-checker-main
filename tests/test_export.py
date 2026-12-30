import re
from io import BytesIO

import pytest
from PyPDF2 import PdfReader

from app import create_app

REPORT = {
    "overall_score": 65,
    "skill_score": 50,
    "structure_score": 100,
    "matched": ["python"],
    "missing": ["docker"],
    "recommendations": ["Add missing keywords."],
    "bullet_suggestions": ["Replace 'made' with 'built' in: Made an app"],
}


@pytest.fixture
def client():
    return create_app().test_client()


def read_pdf(response):
    pages = PdfReader(BytesIO(response.data)).pages
    text = " ".join(page.extract_text() for page in pages)
    return re.sub(r"\s+", " ", text), len(pages)


def test_report_contains_every_section(client):
    response = client.post("/export/pdf", json=REPORT)

    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    text, _ = read_pdf(response)
    for expected in ("65%", "50%", "100%", "python", "docker", "Add missing keywords.", "Made an app"):
        assert expected in text


def test_long_text_wraps_inside_the_page(client):
    words = [f"keyword{i}" for i in range(60)]
    response = client.post("/export/pdf", json={**REPORT, "recommendations": [", ".join(words)]})

    page_text = PdfReader(BytesIO(response.data)).pages[0].extract_text()
    assert all(word in page_text for word in words)
    assert max(len(line) for line in page_text.splitlines()) < 130


def test_long_lists_continue_on_the_next_page(client):
    skills = [f"skill{i}" for i in range(120)]
    text, page_count = read_pdf(client.post("/export/pdf", json={**REPORT, "missing": skills}))

    assert page_count > 1
    assert all(skill in text for skill in skills)


def test_markup_characters_are_printed_as_text(client):
    response = client.post("/export/pdf", json={**REPORT, "bullet_suggestions": ["Used <b>C & D</para>"]})

    assert response.status_code == 200
    assert "<b>C & D</para>" in read_pdf(response)[0]


@pytest.mark.parametrize("body", [
    None,
    [1],
    {},
    {**REPORT, "matched": 5},
    {**REPORT, "missing": [1]},
    {**REPORT, "overall_score": "65"},
    {**REPORT, "overall_score": 101},
])
def test_invalid_data_is_rejected(client, body):
    assert client.post("/export/pdf", json=body).status_code == 400


def test_non_json_body_is_rejected(client):
    assert client.post("/export/pdf", data="hello").status_code == 400
