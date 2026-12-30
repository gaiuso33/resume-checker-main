import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "CHANGE_ME_IN_PRODUCTION")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB max upload size