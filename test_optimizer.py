from app.optimizer import Offer, calculate_discount


def test_percent_discount_respects_cap():
    offer = Offer(platform="swiggy", code="TEST", kind="percent", value=20, cap=100)
    assert calculate_discount(offer, subtotal=800, delivery=30) == 100


def test_minimum_order_is_enforced():
    offer = Offer(platform="swiggy", code="TEST", kind="flat", value=80, min_order=500)
    assert calculate_discount(offer, subtotal=499, delivery=30) == 0


def test_free_delivery_is_limited_to_delivery_charge():
    offer = Offer(platform="swiggy", code="TEST", kind="free_delivery", value=0)
    assert calculate_discount(offer, subtotal=500, delivery=35) == 35
