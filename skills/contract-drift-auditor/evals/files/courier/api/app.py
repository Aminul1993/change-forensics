from flask import Flask

from . import ratelimit, settings, shipments, tracking, webhooks


def create_app():
    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False
    ratelimit.install(app, per_minute=settings.RATE_LIMIT_PER_MINUTE)
    app.register_blueprint(shipments.bp)
    app.register_blueprint(tracking.bp)
    app.register_blueprint(webhooks.bp)
    return app
