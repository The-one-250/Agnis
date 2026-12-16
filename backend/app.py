import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from config import Config
from models.database import init_app as init_database
from routes.health import health_bp

load_dotenv(Path(__file__).resolve().parent / ".env", override=False)


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    init_database(app)

    if app.config["ENVIRONMENT"] == "production":
        if not app.config["SECRET_KEY"]:
            raise RuntimeError("SECRET_KEY must be configured in production.")
        if app.config["DEBUG"]:
            raise RuntimeError("Debug mode must be disabled in production.")
        app.config["SESSION_COOKIE_SECURE"] = True

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": app.config["FRONTEND_ORIGINS"],
                "allow_headers": ["Content-Type", "X-CSRF-Token"],
                "methods": ["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
            }
        },
        supports_credentials=True,
    )

    app.register_blueprint(health_bp)

    @app.get("/")
    def home():
        return jsonify(
            {
                "data": {
                    "name": "AGNIS Backend",
                    "message": "AGNIS API is running.",
                },
                "error": None,
            }
        )

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        messages = {
            400: ("bad_request", "The request could not be understood."),
            401: ("unauthorized", "Authentication is required."),
            403: ("forbidden", "You are not allowed to perform this action."),
            404: ("not_found", "The requested resource was not found."),
            405: ("method_not_allowed", "This method is not allowed."),
            413: ("request_too_large", "The request exceeds the size limit."),
            429: ("rate_limited", "Too many requests. Please try again later."),
        }
        code, message = messages.get(
            error.code or 500,
            ("http_error", "The request could not be completed."),
        )
        return (
            jsonify({"data": None, "error": {"code": code, "message": message}}),
            error.code or 500,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.error("Unhandled request error: %s", type(error).__name__)
        return (
            jsonify(
                {
                    "data": None,
                    "error": {
                        "code": "internal_error",
                        "message": "An unexpected error occurred.",
                    },
                }
            ),
            500,
        )

    if not app.testing:
        logging.getLogger("werkzeug").setLevel(logging.WARNING)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host=os.getenv("HOST", "127.0.0.1"),
        port=app.config["PORT"],
        debug=False,
    )
