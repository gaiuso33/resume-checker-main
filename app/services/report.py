from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

SECTIONS = [
    ("Matched Skills", "matched", "None found."),
    ("Missing Skills", "missing", "None found."),
    ("Recommendations", "recommendations", "None."),
    ("Bullet Improvement Suggestions", "bullet_suggestions", "No weak bullet phrases detected."),
]


def format_score(score):
    return "Not available" if score is None else f"{score}%"


def build_report(data):
    """Return the report as PDF bytes. Nothing is written to disk."""
    styles = getSampleStyleSheet()
    body = styles["BodyText"]

    story = [
        Paragraph("Resume Checker Report", styles["Title"]),
        Paragraph(f"<b>Overall Score:</b> {format_score(data['overall_score'])}", body),
        Paragraph(f"<b>Skill Score:</b> {format_score(data['skill_score'])}", body),
        Paragraph(f"<b>Structure Score:</b> {format_score(data['structure_score'])}", body),
    ]

    for title, field, empty_text in SECTIONS:
        story.append(Spacer(1, 10))
        story.append(Paragraph(title, styles["Heading2"]))

        items = data.get(field) or []
        if not items:
            story.append(Paragraph(empty_text, body))

        for item in items:
            # Escaped because Paragraph treats < and & as markup
            story.append(Paragraph(escape(item), styles["Bullet"], bulletText="•"))

    buffer = BytesIO()
    SimpleDocTemplate(buffer, pagesize=letter, title="Resume Checker Report").build(story)
    return buffer.getvalue()
