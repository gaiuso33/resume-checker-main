import PyPDF2


class ResumeReadError(Exception):
    """The resume could not be read. The message is shown to the user."""


DAMAGED = "We couldn't read this PDF. It may be damaged or not a real PDF. Please export it again and retry."
PROTECTED = "This PDF is password-protected or locked. Please upload an unlocked copy."
NO_TEXT = (
    "We couldn't find any text in this PDF. It may be a scan or an image. "
    "Please upload a version with selectable text."
)


def extract_text_from_pdf(pdf_file):
    # Damaged files make PyPDF2 raise many unrelated errors (KeyError, TypeError,
    # RecursionError and more), so any failure to parse is treated the same way.
    try:
        reader = PyPDF2.PdfReader(pdf_file)
        locked = reader.is_encrypted and not opens_without_password(reader)
    except Exception as error:
        raise ResumeReadError(DAMAGED) from error

    if locked:
        raise ResumeReadError(PROTECTED)

    try:
        pages = [page.extract_text() or "" for page in reader.pages]
    except Exception as error:
        raise ResumeReadError(DAMAGED) from error

    text = "\n".join(pages).strip()
    if not text:
        raise ResumeReadError(NO_TEXT)

    return text


def opens_without_password(reader):
    """Some PDFs only restrict editing or printing, and open with an empty password."""
    try:
        return bool(reader.decrypt(""))
    except Exception:
        # Raised for encryption types PyPDF2 cannot handle
        return False
