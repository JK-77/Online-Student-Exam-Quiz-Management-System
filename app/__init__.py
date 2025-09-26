import os
from flask import Flask
from dotenv import load_dotenv


def create_app() -> Flask:
    load_dotenv()

    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret")

    # Register route blueprint
    from .routes import bp as main_bp
    app.register_blueprint(main_bp)

    @app.after_request
    def set_cache_headers(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    return app
