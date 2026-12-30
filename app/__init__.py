from flask import Flask
from config import Config

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    from app.routes.main import main_bp
    from app.routes.export import export_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(export_bp)

    return app