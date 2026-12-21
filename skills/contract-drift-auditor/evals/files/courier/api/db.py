from . import pool

LIST_SQL = """
    SELECT id, tracking_code, status, priority, created_at
    FROM shipments
    WHERE (%s IS NULL OR status = %s)
    ORDER BY created_at ASC
    LIMIT %s
"""


def list_shipments(limit, status=None):
    return pool.fetch_all(LIST_SQL, (status, status, limit))


def insert_shipment(reference, recipient_email, priority, signature_required):
    return pool.fetch_one(
        "INSERT INTO shipments (tracking_code, reference, recipient_email, priority, signature_required) "
        "VALUES (%s, %s, %s, %s, %s) RETURNING id, tracking_code",
        (pool.new_tracking_code(), reference, recipient_email, priority, signature_required),
    )


def get_shipment(shipment_id):
    return pool.fetch_one("SELECT id, tracking_code, reference, status, priority FROM shipments WHERE id = %s", (shipment_id,))


def find_by_tracking_code(code):
    return pool.fetch_one("SELECT id, status, legacy_ref, updated_at FROM shipments WHERE tracking_code = %s", (code,))


def update_status(code, status):
    pool.execute("UPDATE shipments SET status = %s, updated_at = now() WHERE tracking_code = %s", (status, code))
