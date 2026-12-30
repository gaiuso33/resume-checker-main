import builtins
import os
from io import BytesIO

import pytest
from reportlab.pdfgen import canvas

from app import create_app


@pytest.fixture
def app():
    return create_app()


def make_pdf(*lines):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    for i, line in enumerate(lines):
        pdf.drawString(40, 800 - 20 * i, line)
    pdf.save()
    return buffer.getvalue()


def upload(app, content, filename="cv.pdf"):
    return app.test_client().post("/", data={
        "resume": (BytesIO(content), filename),
        "job_description": "python django",
    })


@pytest.fixture
def written_files(monkeypatch):
    """Record every named file opened for writing."""
    written = []
    real_open = builtins.open

    def recording_open(file, mode="r", *args, **kwargs):
        if isinstance(file, (str, os.PathLike)) and set(mode) & set("wax+"):
            written.append(str(file))
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", recording_open)
    return written


def test_resume_is_analyzed_without_being_saved(app, written_files):
    response = upload(app, make_pdf("Skills: python"))

    assert response.status_code == 200
    assert "Python" in response.text
    assert written_files == []


def test_unreadable_resume_is_not_saved(app, written_files):
    upload(app, b"not a pdf")

    assert written_files == []


def test_same_filename_does_not_mix_up_resumes(app, monkeypatch):
    """A second cv.pdf arrives while the first one is still being processed."""
    from app.routes import main

    real_extract = main.extract_text_from_pdf
    texts = []

    def extract(source):
        if not texts:
            texts.append(None)
            upload(app, make_pdf("Second person"))
            texts[0] = real_extract(source)
            return texts[0]
        texts.append(real_extract(source))
        return texts[-1]

    monkeypatch.setattr(main, "extract_text_from_pdf", extract)
    upload(app, make_pdf("First person"))

    assert texts == ["First person", "Second person"]
