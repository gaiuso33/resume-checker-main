import os

from flask import Blueprint, current_app, render_template, request

from app.services.docx_extractor import extract_text_from_docx
from app.services.errors import ResumeReadError
from app.services.pdf_extractor import extract_text_from_pdf
from app.services.skill_matcher import compare_skills
from app.services.scoring import calculate_skill_score, calculate_structure_score, calculate_overall_score
from app.services.recommendations import generate_recommendations, recommend_sections
from app.services.sections import find_missing_sections
from app.services.resume_optimizer import rewrite_bullets

main_bp = Blueprint("main", __name__)

ALLOWED_EXTENSIONS = {"pdf", "docx"}

def file_extension(filename):
    return filename.rpartition(".")[2].lower() if "." in filename else ""

def is_too_large(file):
    size = file.seek(0, os.SEEK_END)
    file.seek(0)
    return size > current_app.config["MAX_RESUME_MB"] * 1024 * 1024

def render_form(error=None, job_description=None):
    if job_description is None:
        job_description = request.form.get("job_description", "") if request.method == "POST" else ""

    return render_template(
        "index.html",
        error=error,
        job_description=job_description,
        max_resume_mb=current_app.config["MAX_RESUME_MB"],
    )

def too_large_message():
    return f"That file is too large. Please upload a resume of up to {current_app.config['MAX_RESUME_MB']} MB."

@main_bp.errorhandler(413)
def request_too_large(error):
    # The form cannot be read here, because Flask rejected the request before parsing it
    return render_form(too_large_message(), job_description=""), 413

@main_bp.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_form()

    resume_file = request.files.get("resume")
    job_description = request.form.get("job_description")

    if not resume_file or resume_file.filename == "":
        return render_form("Please upload a resume.")

    if not job_description or job_description.strip() == "":
        return render_form("Please paste a job description.")

    extension = file_extension(resume_file.filename)
    if extension not in ALLOWED_EXTENSIONS:
        return render_form("Only PDF and Word (.docx) resumes are allowed.")

    if is_too_large(resume_file.stream):
        return render_form(too_large_message()), 413

    # Read straight from the request, so the resume is never saved under a name
    try:
        if extension == "docx":
            resume_text = extract_text_from_docx(resume_file.stream)
        else:
            resume_text = extract_text_from_pdf(resume_file.stream)
    except ResumeReadError as error:
        # Log only the error type, because the details can contain resume text
        current_app.logger.warning("Unreadable resume: %s", type(error.__cause__ or error).__name__)
        return render_form(str(error))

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