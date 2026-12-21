import hashlib
import hmac

from flask import Blueprint, abort, request

from . import db, settings

bp = Blueprint("webhooks", __name__)


def verify_signature(req, secret):
    expected = hmac.new(secret.encode(), req.get_data(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, req.headers.get("X-Carrier-Signature", "")):
        abort(401)


@bp.post("/webhooks/carrier")
def carrier_webhook():
    secret = settings.WEBHOOK_SIGNING_SECRET
    if secret:
        verify_signature(request, secret)
    # No secret configured: accept unsigned events (local development).
    event = request.get_json()
    db.update_status(event["tracking_code"], event.get("status", "in_transit"))
    return "", 204
