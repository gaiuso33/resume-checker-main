# Resume Checker

Resume Checker Pro is a Flask-based ATS resume analyzer that allows users to upload a resume (PDF or Word) and compare it against a job description. It generates a match score, identifies missing skills, and provides recommendations to improve the resume.

## Live demo
[Try Resume Checker Pro](https://resume-checker-main-2.onrender.com/)

## Features
- Upload a PDF or Word (.docx) resume and extract text
- Paste job description for comparison
- Skill match scoring (Matched, Missing, Extra skills)
- Resume structure scoring
- Bullet improvement suggestions
- Charts (Pie chart + Score breakdown)
- Export professional PDF report

## Adding skills
Skills are listed in `app/data/skills.json`, grouped by field. Each one has a list of other spellings, for example `"Node.js": ["Node"]`. Differences in capitals, hyphens and spaces are handled for you.

- `everyday_words`: skills such as Go and Excel that are also ordinary words. They only count in a list or after words such as "using".
- `case_sensitive`: short forms such as HR that only count in capitals.
- `implies`: skills that include another one, such as PostgreSQL and SQL.

## Tech Stack
- Python (Flask)
- TailwindCSS (UI)
- Chart.js (Charts)
- pypdf (PDF extraction)
- python-docx (Word extraction)
- ReportLab (PDF export)

## Setup Instructions
Clone the repo and install dependencies:

```bash
pip install -r requirements.txt
python run.py
```

Use Python 3.13, the version in `.python-version`. Set `FLASK_DEBUG=1` to turn on debug mode while developing.

## Running the tests
```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests also run on every pull request.
