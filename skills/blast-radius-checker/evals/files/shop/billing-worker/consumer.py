import json
import logging

from .invoices import create_invoice

log = logging.getLogger(__name__)


def handle(message):
    event = json.loads(message.value)
    amount = event.get("total_amount", 0)
    create_invoice(order_id=event["order_id"], amount=amount)
    log.info("invoice created for order %s", event["order_id"])
