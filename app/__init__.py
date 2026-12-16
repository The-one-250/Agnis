
from flask import Flask
from flask_cors import CORS
import os

def create_app():
    app = Flask(__name__)

    origins = os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5500"
    ).split(",")

    CORS(app, resources={
        r"/api/*": {"origins": origins}
    })

    from app.routes.health import health_bp
    app.register_blueprint(health_bp, url_prefix="/api")

    return app
