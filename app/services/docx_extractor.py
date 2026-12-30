from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn

from app.services.errors import ResumeReadError

DAMAGED = (
    "We couldn't read this Word file. It may be damaged or not a real .docx file. "
    "Please save it again or export it as a PDF."
)
PROTECTED = (
    "This Word file is password-protected or in an older format. "
    "Please save an unlocked copy as .docx or PDF."
)
TOO_BIG_INSIDE = "This Word file is too large to read. Please export it as a PDF."
NO_TEXT = (
    "We couldn't find any text in this Word file. It may only contain images. "
    "Please upload a version with selectable text."
)

# Locked .docx files and old .doc files both start with these bytes
OLD_OFFICE_FORMAT = bytes.fromhex("D0CF11E0A1B11AE1")

# A .docx is a zip, so a small upload can expand enough to overload the server.
# Text is slow to process and a real resume has little, so it has a lower limit.
MAX_UNZIPPED_BYTES = 50 * 1024 * 1024
MAX_UNZIPPED_TEXT_BYTES = 5 * 1024 * 1024

FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"


def extract_text_from_docx(docx_file):
    if docx_file.read(len(OLD_OFFICE_FORMAT)) == OLD_OFFICE_FORMAT:
        raise ResumeReadError(PROTECTED)
    docx_file.seek(0)

    # Damaged files raise many unrelated errors, so they are all treated the same way
    try:
        with ZipFile(docx_file) as archive:
            too_big = expands_too_much(archive.infolist())
        if not too_big:
            docx_file.seek(0)
            lines = read_lines(Document(docx_file))
    except Exception as error:
        raise ResumeReadError(DAMAGED) from error

    if too_big:
        raise ResumeReadError(TOO_BIG_INSIDE)

    text = "\n".join(lines).strip()
    if not text:
        raise ResumeReadError(NO_TEXT)

    return text


def expands_too_much(items):
    total = sum(item.file_size for item in items)
    # Pictures are the only parts that are not text
    text = sum(item.file_size for item in items if "/media/" not in item.filename)
    return total > MAX_UNZIPPED_BYTES or text > MAX_UNZIPPED_TEXT_BYTES


def read_lines(document):
    # Contact details are often in the page header
    parts = []
    for section in document.sections:
        for header in (section.first_page_header, section.header):
            if not header.is_linked_to_previous:
                parts.append(header._element)
    parts.append(document.element.body)

    return [line for part in parts for line in paragraph_lines(part)]


def paragraph_lines(element):
    """Return the text of every paragraph in reading order.

    This walks the XML because python-docx's own paragraph list leaves out
    tables and text boxes, which many resume templates use for their layout.
    """
    lines = []
    stack = [(element, None)]

    while stack:
        node, line = stack.pop()
        # Word stores each text box twice, with an old-format copy as the fallback
        if node.tag == FALLBACK:
            continue
        if node.tag == qn("w:p"):
            line = []
            lines.append(line)
        elif line is not None:
            if node.tag == qn("w:t"):
                line.append(node.text or "")
            elif node.tag == qn("w:tab"):
                line.append(" ")
            elif node.tag in (qn("w:br"), qn("w:cr")):
                line.append("\n")
            elif node.tag == qn("w:noBreakHyphen"):
                line.append("-")

        stack.extend((child, line) for child in reversed(node))

    return ["".join(line) for line in lines]
