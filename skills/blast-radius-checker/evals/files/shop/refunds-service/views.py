from .models import Refund


def refund_total(order_number):
    return sum(r.total_amount for r in Refund.objects.filter(order_number=order_number))
