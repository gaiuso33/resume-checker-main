def generate_recommendations(job_skills, missing_skills):
    if not job_skills:
        return [
            "We didn't recognise any skills in this job description, so we can't score the match.",
            "Check that you pasted the full description, including the requirements.",
            "If you did, compare its key terms with your resume yourself.",
        ]

    if not missing_skills:
        return ["Excellent match! Your resume includes every skill we recognised in the job description."]

    missing_list = ", ".join(missing_skills)

    return [
        "Your resume is missing important keywords found in the job description.",
        f"Missing keywords: {missing_list}",
        "If you have experience with these tools, include them in your Skills, Projects, or Experience section.",
        "Add 1–2 bullet points showing where you used these skills in real projects.",
    ]


def recommend_sections(missing_sections):
    if not missing_sections:
        return []

    return [f"We couldn't find these sections: {', '.join(missing_sections)}. If they apply to you, give each one a clear heading."]
