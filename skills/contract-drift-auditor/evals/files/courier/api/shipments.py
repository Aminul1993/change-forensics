from flask import Blueprint, abort, jsonify, request

from . import db

bp = Blueprint("shipments", __name__, url_prefix="/shipments")


@bp.get("")
def list_shipments():
    """Return at most 100 shipments, newest first."""
    limit = int(request.args.get("limit", 50))
    status = request.args.get("status")
    return jsonify(db.list_shipments(limit=limit, status=status))


@bp.post("")
def create_shipment():
    data = request.get_json()
    if not data.get("recipient_email"):
        abort(400, "recipient_email is required")
    shipment = db.insert_shipment(
        reference=data["reference"],
        recipient_email=data["recipient_email"],
        priority=data.get("priority", "standard"),
        signature_required=data.get("signature_required", False),
    )
    return jsonify(shipment), 201


@bp.get("/<shipment_id>")
def get_shipment(shipment_id):
    shipment = db.get_shipment(shipment_id)
    if shipment is None:
        abort(404)
    return jsonify(shipment)
