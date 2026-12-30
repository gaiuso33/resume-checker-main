from flask import Blueprint, current_app, render_template, request

from app.services.pdf_extractor import ResumeReadError, extract_text_from_pdf
from app.services.skill_matcher import compare_skills
from app.services.scoring import calculate_skill_score, calculate_structure_score, calculate_overall_score
from app.services.recommendations import generate_recommendations, recommend_sections
from app.services.sections import find_missing_sections
from app.services.resume_optimizer import rewrite_bullets

main_bp = Blueprint("main", __name__)

ALLOWED_EXTENSIONS = {"pdf"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@main_bp.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template("index.html")

    resume_file = request.files.get("resume")
    job_description = request.form.get("job_description")

    if not resume_file or resume_file.filename == "":
        return render_template("index.html", error="Please upload a resume PDF.")

    if not job_description or job_description.strip() == "":
        return render_template("index.html", error="Please paste a job description.")

    if not allowed_file(resume_file.filename):
        return render_template("index.html", error="Only PDF resumes are allowed.")

    # Read straight from the request, so the resume is never saved under a name
    try:
        resume_text = extract_text_from_pdf(resume_file.stream)
    except ResumeReadError as error:
        # Log only the error type, because the details can contain resume text
        current_app.logger.warning("Unreadable resume: %s", type(error.__cause__ or error).__name__)
        return render_template("index.html", error=str(error))

    resume_skills, job_skills, matched, missing, extra = compare_skills(resume_text, job_description)

    skill_score = calculate_skill_score(job_skills, matched)
    structure_score = calculate_structure_score(resume_text)
    overall_score = calculate_overall_score(skill_score, structure_score)

    missing_sections = find_missing_sections(resume_text)
    recommendations = generate_recommendations(job_skills, missing) + recommend_sections(missing_sections)
    bullet_suggestions = rewrite_bullets(resume_text)

    return render_template(
        "result.html",
        overall_score=overall_score,
        skill_score=skill_score,
        job_skill_count=len(job_skills),
        structure_score=structure_score,
        missing_sections=missing_sections,
        matched=matched,
        missing=missing,
        extra=extra,
        recommendations=recommendations,
        bullet_suggestions=bullet_suggestions
    )