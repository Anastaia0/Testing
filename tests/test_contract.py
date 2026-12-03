from decimal import Decimal

import pytest

from bonuses.orders import HttpOrderClient, Order, OrderServiceError


def test_order_lookup_sends_the_order_id(order_server):
    HttpOrderClient(order_server.url).get_order("order-1")
    assert order_server.requests == [("GET", "/orders/order-1")]


def test_order_response_reads_all_required_fields(order_server):
    order = HttpOrderClient(order_server.url).get_order("order-1")
    assert order == Order("order-1", "user-1", Decimal("1000"), Decimal("0"), "PAID")


@pytest.mark.parametrize("field", ["orderId", "userId", "totalAmount", "bonusPaid", "status"])
def test_order_response_rejects_missing_fields(order_server, field):
    del order_server.body[field]
    with pytest.raises(OrderServiceError, match="invalid_order_data"):
        HttpOrderClient(order_server.url).get_order("order-1")


def test_order_amounts_give_a_valid_cash_payment(order_server):
    order_server.body.update(totalAmount=1000.20, bonusPaid=300)
    order = HttpOrderClient(order_server.url).get_order("order-1")
    assert order.total_amount - order.bonus_paid == Decimal("700.20")


@pytest.mark.parametrize("bonus_paid", [-1, 1001])
def test_inconsistent_order_amounts_are_rejected(order_server, bonus_paid):
    order_server.body["bonusPaid"] = bonus_paid
    with pytest.raises(OrderServiceError, match="invalid_order_data"):
        HttpOrderClient(order_server.url).get_order("order-1")


@pytest.mark.parametrize("field", ["orderId", "userId"])
@pytest.mark.parametrize("value", ["", 123])
def test_order_identifiers_must_be_nonempty_strings(order_server, field, value):
    order_server.body[field] = value
    with pytest.raises(OrderServiceError, match="invalid_order_data"):
        HttpOrderClient(order_server.url).get_order("order-1")


@pytest.mark.parametrize("status", ["PAID", "PENDING_PAYMENT", "REFUNDED"])
def test_order_status_is_passed_through(order_server, status):
    order_server.body["status"] = status
    assert HttpOrderClient(order_server.url).get_order("order-1").status == status
