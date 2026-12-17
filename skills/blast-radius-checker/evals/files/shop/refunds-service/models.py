from django.db import models


class Refund(models.Model):
    """Refunds live in their own database. total_amount here is the refund value typed in by the agent."""
    order_number = models.CharField(max_length=20)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "refunds"
