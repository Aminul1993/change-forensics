"""Monthly export for the accountants. Cron: 0 6 1 * *"""
import csv

QUERY = "SELECT * FROM orders WHERE status = 'completed'"


def export(cursor, path):
    cursor.execute(QUERY)
    names = [c[0] for c in cursor.description]
    with open(path, "w", newline="") as handle:
        out = csv.writer(handle)
        out.writerow(["order", "ledger_reference"])
        for row in cursor.fetchall():
            record = dict(zip(names, row))
            out.writerow([record["id"], record.get("legacy_ref") or "UNALLOCATED"])
