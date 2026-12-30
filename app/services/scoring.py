from app.services.sections import SECTION_TERMS, find_sections

def calculate_skill_score(job_skills, matched_skills):
    """Return None when the job lists no known skills, because there is nothing to score."""
    if not job_skills:
        return None

    return int((len(matched_skills) / len(job_skills)) * 100)

def calculate_structure_score(resume_text):
    return int(len(find_sections(resume_text)) / len(SECTION_TERMS) * 100)

def calculate_overall_score(skill_score, structure_score):
    if skill_score is None:
        return None

    return int((skill_score * 0.7) + (structure_score * 0.3))
