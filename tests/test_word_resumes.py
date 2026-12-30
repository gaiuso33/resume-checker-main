from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from docx import Document
from docx.oxml import parse_xml

from app import create_app
from app.services import docx_extractor
from app.services.docx_extractor import extract_text_from_docx

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
MC = 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'


def save(document):
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def make_docx(*lines):
    document = Document()
    for line in lines:
        document.add_paragraph(line)
    return save(document)


def extract(document):
    return extract_text_from_docx(BytesIO(save(document)))


def upload(content, filename="cv.docx"):
    return create_app().test_client().post("/", data={
        "resume": (BytesIO(content), filename),
        "job_description": "python django",
    })


def test_word_resume_is_analyzed():
    for filename in ("cv.docx", "CV.DOCX"):
        page = upload(make_docx("Experience", "Skills", "Python"), filename).text

        assert "Your resume shows 1 of the 2 skills" in page
        assert "Sections not found: Education" in page


def test_text_is_read_in_order_from_headers_and_tables():
    document = Document()
    document.sections[0].header.paragraphs[0].text = "Ada Obi"
    document.add_paragraph("Skills")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Python"
    table.cell(0, 1).add_table(rows=1, cols=1).cell(0, 0).text = "Nested"
    document.add_paragraph("Education")

    lines = [line for line in extract(document).splitlines() if line]
    assert lines == ["Ada Obi", "Skills", "Python", "Nested", "Education"]


def test_text_box_is_read_once():
    document = Document()
    box = "<w:txbxContent><w:p><w:r><w:t>Projects</w:t></w:r></w:p></w:txbxContent>"
    document.add_paragraph("Before")._p.append(parse_xml(
        f"<w:r {W} {MC}><mc:AlternateContent><mc:Choice Requires='wps'>{box}</mc:Choice>"
        f"<mc:Fallback>{box}</mc:Fallback></mc:AlternateContent></w:r>"
    ))

    assert extract(document) == "Before\nProjects"


def test_line_breaks_and_tabs_separate_words():
    document = Document()
    document.add_paragraph("Skills\nPython\tDjango")

    assert extract(document) == "Skills\nPython Django"


@pytest.mark.parametrize("content, message", [
    (b"not a docx", "may be damaged"),
    (b"", "may be damaged"),
    (make_docx("Skills")[:500], "may be damaged"),
    (docx_extractor.OLD_OFFICE_FORMAT + b"rest", "password-protected or in an older format"),
    (make_docx(), "find any text"),
], ids=["not-a-docx", "empty", "cut-short", "locked-or-doc", "no-text"])
def test_unreadable_word_file_shows_a_message(content, message):
    response = upload(content)

    assert response.status_code == 200
    assert message in response.text
    assert "Overall Score" not in response.text


@pytest.mark.parametrize("part, size", [
    ("word/document.xml", docx_extractor.MAX_UNZIPPED_TEXT_BYTES + 1),
    ("word/media/image1.png", docx_extractor.MAX_UNZIPPED_BYTES + 1),
])
def test_file_that_expands_too_much_is_not_opened(monkeypatch, part, size):
    def fail(file):
        raise AssertionError("The file was opened")

    monkeypatch.setattr(docx_extractor, "Document", fail)
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr(part, b" " * size)

    assert "too large to read" in upload(buffer.getvalue()).text


def test_old_word_files_are_refused():
    assert "Only PDF and Word (.docx) resumes are allowed" in upload(b"x", "cv.doc").text


def test_form_accepts_both_formats():
    page = create_app().test_client().get("/").text

    assert "PDF or Word .docx, up to 5 MB" in page
    assert 'accept=".pdf,.docx"' in page
