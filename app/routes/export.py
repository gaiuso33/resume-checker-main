from datetime import datetime
from io import BytesIO

from flask import Blueprint, jsonify, request, send_file

from app.services.report import build_report

export_bp = Blueprint("export", __name__, url_prefix="/export")

SCORE_FIELDS = ("overall_score", "skill_score", "structure_score")
# These are None when the job description lists no known skills
OPTIONAL_SCORES = ("overall_score", "skill_score")
LIST_FIELDS = ("matched", "missing", "recommendations", "bullet_suggestions")


def is_valid_report(data):
    if not isinstance(data, dict):
        return False

    # type() rather than isinstance(), because True and False count as ints
    scores_ok = all(
        (type(data.get(field)) is int and 0 <= data[field] <= 100)
        or (field in OPTIONAL_SCORES and field in data and data[field] is None)
        for field in SCORE_FIELDS
    )
    lists_ok = all(
        isinstance(data.get(field, []), list)
        and all(isinstance(item, str) for item in data.get(field, []))
        for field in LIST_FIELDS
    )
    return scores_ok and lists_ok


@export_bp.route("/pdf", methods=["POST"])
def export_pdf():
    data = request.get_json(silent=True)

    if not is_valid_report(data):
        return jsonify(error="The report data is missing or invalid."), 400

    filename = f"resume_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

    return send_file(
        BytesIO(build_report(data)),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )
