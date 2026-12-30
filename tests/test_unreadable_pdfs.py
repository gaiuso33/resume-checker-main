from io import BytesIO

import pytest
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

from app import create_app
from app.services import pdf_extractor


def make_pdf(text=None):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    if text:
        pdf.drawString(40, 800, text)
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def encrypt(content, user_password, algorithm="RC4-128"):
    writer = PdfWriter()
    writer.add_page(PdfReader(BytesIO(content)).pages[0])
    writer.encrypt(user_password, "owner-password", algorithm=algorithm)
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def upload(content):
    return create_app().test_client().post("/", data={
        "resume": (BytesIO(content), "cv.pdf"),
        "job_description": "python django",
    })


GOOD = make_pdf("Skills: python")


@pytest.mark.parametrize("content, message", [
    (b"not a pdf", "may be damaged"),
    (b"", "may be damaged"),
    (GOOD[:300], "may be damaged"),
    (GOOD.replace(b"/Pages", b"/Pagez"), "may be damaged"),
    (encrypt(GOOD, "secret"), "password-protected"),
    (make_pdf(), "find any text"),
], ids=["not-a-pdf", "empty", "cut-short", "broken-structure", "password", "no-text"])
def test_unreadable_pdf_shows_a_message_and_no_score(content, message):
    response = upload(content)

    assert response.status_code == 200
    assert message in response.text
    assert "Overall Score" not in response.text


@pytest.mark.parametrize("algorithm", ["RC4-128", "AES-128", "AES-256"])
def test_pdf_that_opens_without_a_password_is_analyzed(algorithm):
    response = upload(encrypt(GOOD, "", algorithm))

    assert "Overall Score" in response.text


def test_unsupported_encryption_is_reported_as_locked(monkeypatch):
    def fail(self, password):
        raise NotImplementedError

    monkeypatch.setattr(pdf_extractor.pypdf.PdfReader, "decrypt", fail)

    assert "password-protected" in upload(encrypt(GOOD, "")).text
