import sqlite3
from contextlib import closing

from fastapi.testclient import TestClient

from bonuses.api import create_app
from bonuses.orders import HttpOrderClient
from bonuses.service import BonusService


def system_client(database, order_server):
    return TestClient(create_app(BonusService(database, HttpOrderClient(order_server.url))))


def saved_operations(database):
    with closing(sqlite3.connect(database.path)) as connection:
        return connection.execute(
            "SELECT operation_id, kind, delta FROM operations ORDER BY rowid"
        ).fetchall()


def test_purchase_credit_is_saved(database, order_server, order_request):
    order_server.body["totalAmount"] = 1019
    with system_client(database, order_server) as client:
        response = client.post("/bonuses/earn", json=order_request("earn-1"))
        assert response.status_code == 200
        assert response.json() == {"balance": 50}
    with system_client(database, order_server) as client:
        assert client.get("/users/user-1/balance").json() == {"balance": 50}
    assert saved_operations(database) == [("earn-1", "earn", 50)]


def test_order_limit_rejection_leaves_balance_unchanged(
    database, order_server, seed_balance, order_request
):
    seed_balance(500)
    order_server.body["status"] = "PENDING_PAYMENT"
    with system_client(database, order_server) as client:
        response = client.post("/bonuses/spend", json=order_request("spend-1", amount=400))
        assert response.status_code == 400
        assert response.json() == {"detail": "order_limit"}
        assert client.get("/users/user-1/balance").json() == {"balance": 500}
    assert saved_operations(database) == []


def test_balance_limit_rejection_leaves_balance_unchanged(
    database, order_server, seed_balance, order_request
):
    seed_balance(100)
    order_server.body["status"] = "PENDING_PAYMENT"
    with system_client(database, order_server) as client:
        response = client.post("/bonuses/spend", json=order_request("spend-1", amount=250))
        assert response.status_code == 400
        assert response.json() == {"detail": "insufficient_balance"}
        assert client.get("/users/user-1/balance").json() == {"balance": 100}
    assert saved_operations(database) == []


def test_spending_counts_bonuses_already_paid(database, order_server, order_request, seed_balance):
    seed_balance(500)
    order_server.body.update(status="PENDING_PAYMENT", bonusPaid=200)
    with system_client(database, order_server) as client:
        first = client.post("/bonuses/spend", json=order_request("spend-1", amount=60))
        assert first.status_code == 200
        second = client.post("/bonuses/spend", json=order_request("spend-2", amount=50))
        assert second.status_code == 400
        assert second.json() == {"detail": "order_limit"}
        assert client.get("/users/user-1/balance").json() == {"balance": 440}


def test_refund_reverses_the_saved_credit_once(database, order_server, seed_balance, order_request):
    seed_balance(100)
    with system_client(database, order_server) as client:
        earned = client.post("/bonuses/earn", json=order_request("earn-1"))
        assert earned.status_code == 200
        assert earned.json() == {"balance": 150}
        order_server.body["status"] = "REFUNDED"
        for operation_id in ("refund-1", "refund-1"):
            response = client.post("/bonuses/refund", json=order_request(operation_id))
            assert response.status_code == 200
            assert client.get("/users/user-1/balance").json() == {"balance": 100}
        duplicate = client.post("/bonuses/refund", json=order_request("refund-2"))
        assert duplicate.status_code == 400
        assert duplicate.json() == {"detail": "already_refunded"}
    assert saved_operations(database) == [("earn-1", "earn", 50), ("refund-1", "refund", -50)]


def test_refund_reverses_the_full_credit_after_it_has_been_spent(
    database, order_server, order_request
):
    with system_client(database, order_server) as client:
        assert client.post("/bonuses/earn", json=order_request("earn-1")).status_code == 200
        order_server.body.update(orderId="order-2", status="PENDING_PAYMENT")
        spend = client.post(
            "/bonuses/spend", json=order_request("spend-1", orderId="order-2", amount=30)
        )
        assert spend.status_code == 200
        assert spend.json() == {"balance": 20}
        order_server.body.update(orderId="order-1", status="REFUNDED")
        refund = client.post("/bonuses/refund", json=order_request("refund-1"))
        assert refund.status_code == 200
        assert refund.json() == {"balance": -30}
