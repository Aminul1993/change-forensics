import json

TOPIC = "order.completed"


def publish_completed(producer, order):
    producer.send(TOPIC, json.dumps({
        "event_id": str(order.pk),
        "order_id": order.pk,
        "customer_id": order.customer_id,
        "total_amount": str(order.total_amount),
    }).encode())
