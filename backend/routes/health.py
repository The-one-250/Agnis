from flask import Blueprint, jsonify

health_bp = Blueprint("health", __name__)


@health_bp.get("/api/health")
def health():
    return jsonify(
        {
            "data": {"status": "healthy", "service": "AGNIS API"},
            "error": None,
        }
    )
