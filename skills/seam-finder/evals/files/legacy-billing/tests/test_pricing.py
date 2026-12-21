from billing.pricing import apply_discount, prorate


def test_prorate_half_month():
    assert prorate(3000, 15, 30) == 1500


def test_discount_is_capped():
    assert apply_discount(100000, 15, cap_cents=5000) == 95000
