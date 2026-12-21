from flask import Blueprint, abort, jsonify

from . import db

bp = Blueprint("tracking", __name__)


@bp.get("/tracking/<code>")
def track(code):
    row = db.find_by_tracking_code(code)
    if row is None:
        abort(404)
    return jsonify(row)
