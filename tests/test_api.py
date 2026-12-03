from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from bonuses.api import create_app
from bonuses.orders import Order
from bonuses.service import BonusService


class FakeOrders:
    status = "PAID"

    def get_order(self, order_id):
        return Order(order_id, "user-1", Decimal("1000"), Decimal("0"), self.status)


@pytest.fixture
def api(database):
    orders = FakeOrders()
    with TestClient(create_app(BonusService(database, orders))) as client:
        yield client, orders


def order_request(**fields):
    return {"userId": "user-1", "orderId": "order-1", "operationId": "op-1", **fields}


def balance(client):
    response = client.get("/users/user-1/balance")
    assert response.status_code == 200
    return response.json()["balance"]


def test_get_balance(api, seed_balance):
    client, _ = api
    seed_balance(250)
    assert balance(client) == 250
    assert balance(client) == 250


def test_repeated_spend_changes_the_balance_once(api, seed_balance):
    client, orders = api
    orders.status = "PENDING_PAYMENT"
    seed_balance(500)
    data = order_request(amount=100)
    for _ in range(2):
        response = client.post("/bonuses/spend", json=data)
        assert response.status_code == 200
        assert balance(client) == 400


@pytest.mark.parametrize(
    ("amount", "start", "reason"),
    [
        (-1, 200, "invalid_amount"),
        (0, 200, "invalid_amount"),
        (201, 200, "insufficient_balance"),
        (301, 1000, "order_limit"),
    ],
)
def test_invalid_spending_leaves_the_balance_unchanged(api, seed_balance, amount, start, reason):
    client, orders = api
    orders.status = "PENDING_PAYMENT"
    seed_balance(start)
    response = client.post("/bonuses/spend", json=order_request(amount=amount))
    assert response.status_code == 400
    assert response.json()["detail"] == reason
    assert balance(client) == start


def test_earn_for_a_paid_order(api, seed_balance):
    client, _ = api
    seed_balance(100)
    response = client.post("/bonuses/earn", json=order_request())
    assert response.status_code == 200
    assert balance(client) == 150


def test_repeated_earn_changes_the_balance_once(api, seed_balance):
    client, _ = api
    seed_balance(100)
    for _ in range(2):
        response = client.post("/bonuses/earn", json=order_request())
        assert response.status_code == 200
        assert balance(client) == 150


def test_unpaid_order_does_not_earn_bonuses(api, seed_balance):
    client, orders = api
    orders.status = "PENDING_PAYMENT"
    seed_balance(100)
    response = client.post("/bonuses/earn", json=order_request())
    assert response.status_code == 400
    assert response.json()["detail"] == "wrong_order_status"
    assert balance(client) == 100


def test_order_limit_applies_to_the_sum_of_spends(api, seed_balance):
    client, orders = api
    orders.status = "PENDING_PAYMENT"
    seed_balance(500)
    first = client.post("/bonuses/spend", json=order_request(amount=200))
    assert first.status_code == 200
    second = client.post("/bonuses/spend", json=order_request(operationId="op-2", amount=101))
    assert second.status_code == 400
    assert second.json()["detail"] == "order_limit"
    assert balance(client) == 300


def test_operation_id_cannot_be_used_for_a_different_amount(api, seed_balance):
    client, orders = api
    orders.status = "PENDING_PAYMENT"
    seed_balance(500)
    assert client.post("/bonuses/spend", json=order_request(amount=100)).status_code == 200
    response = client.post("/bonuses/spend", json=order_request(amount=50))
    assert response.status_code == 409
    assert balance(client) == 400
