import json
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from types import SimpleNamespace

import pytest

from bonuses.storage import Database


@pytest.fixture
def database(tmp_path):
    database = Database(tmp_path / "bonuses.sqlite3")
    database.initialize()
    return database


@pytest.fixture
def seed_balance(database):
    def seed(amount):
        with closing(sqlite3.connect(database.path)) as connection, connection:
            connection.execute(
                "INSERT INTO balances (user_id, balance) VALUES (?, ?)",
                ("user-1", amount),
            )

    return seed


@pytest.fixture
def order_request():
    def request(operation_id="op-1", **fields):
        return {
            "userId": "user-1",
            "orderId": "order-1",
            "operationId": operation_id,
            **fields,
        }

    return request


@pytest.fixture
def order_server():
    stub = SimpleNamespace(
        body={
            "orderId": "order-1",
            "userId": "user-1",
            "totalAmount": 1000,
            "bonusPaid": 0,
            "status": "PAID",
        },
        requests=[],
    )

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            stub.requests.append((self.command, self.path))
            body = json.dumps(stub.body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        stub.url = f"http://127.0.0.1:{server.server_port}"
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield stub
        finally:
            server.shutdown()
            thread.join()
