from .models import Order

METRICS = ["total", "shipping"]


def monthly_summary(month):
    rows = Order.objects.filter(created_at__month=month)
    return {m: sum(getattr(o, f"{m}_amount", 0) for o in rows) for m in METRICS}
