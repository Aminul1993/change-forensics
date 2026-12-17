from rest_framework import serializers

from .models import Order


class OrderSerializer(serializers.ModelSerializer):
    # Rendered by djangorestframework-camel-case, so clients see camelCase keys.
    class Meta:
        model = Order
        fields = "__all__"
