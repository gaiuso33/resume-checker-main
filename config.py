import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "CHANGE_ME_IN_PRODUCTION")
    MAX_RESUME_MB = 5
    # The whole request, with room for the job description on top of the resume
    MAX_CONTENT_LENGTH = (MAX_RESUME_MB + 1) * 1024 * 1024
