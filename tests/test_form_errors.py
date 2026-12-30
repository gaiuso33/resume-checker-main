from io import BytesIO

import pytest

from app import create_app

MB = 1024 * 1024
JOB = "Python developer\n</textarea><b>R&D</b>"
ESCAPED_JOB = "Python developer\n&lt;/textarea&gt;&lt;b&gt;R&amp;D&lt;/b&gt;</textarea>"


@pytest.fixture
def client():
    return create_app().test_client()


def submit(client, content, filename="cv.pdf"):
    return client.post("/", data={
        "resume": (BytesIO(content), filename),
        "job_description": JOB,
    })


@pytest.mark.parametrize("content, filename, message", [
    (b"", "", "Please upload a resume."),
    (b"hello", "cv.txt", "Only PDF and Word (.docx) resumes are allowed"),
    (b"not a pdf", "cv.pdf", "may be damaged"),
    (b"x" * (5 * MB + 1), "cv.pdf", "too large"),
], ids=["no-file", "wrong-type", "damaged", "over-the-limit"])
def test_job_description_is_kept_after_an_error(client, content, filename, message):
    page = submit(client, content, filename).text

    assert message in page
    assert ESCAPED_JOB in page


def test_file_at_the_limit_is_not_too_large(client):
    page = submit(client, b"x" * (5 * MB)).text

    assert "That file is too large. Please upload a resume of up to 5 MB." not in page
    assert "may be damaged" in page


def test_very_large_file_shows_the_form(client):
    response = submit(client, b"x" * (8 * MB))

    assert response.status_code == 413
    assert "That file is too large. Please upload a resume of up to 5 MB." in response.text
    assert "<form" in response.text


def test_form_states_the_limit_and_starts_empty(client):
    page = client.get("/").text

    assert "up to 5 MB" in page
    assert 'here..."></textarea>' in page
