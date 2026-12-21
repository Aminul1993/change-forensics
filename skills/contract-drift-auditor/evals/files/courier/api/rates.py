from . import pool


def quote(carrier, zone):
    row = pool.fetch_one(
        "SELECT zone, base_cents, fuel_surcharge_pct FROM carrier_rates WHERE carrier = %s AND zone = %s",
        (carrier, zone),
    )
    if row is None:
        return None
    return round(row["base_cents"] * (1 + row["fuel_surcharge_pct"] / 100))
