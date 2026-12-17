"""Loads the Revenue tab into the ledger on the first working day of each month."""
import csv


def load(path, ledger):
    with open(path, newline="") as handle:
        rows = csv.reader(handle)
        next(rows)
        for row in rows:
            ledger.post(day=row[0], vat=row[3], net=row[4])
