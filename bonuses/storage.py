import sqlite3
from contextlib import closing, contextmanager
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True)
class Operation:
    operation_id: str
    user_id: str
    order_id: str
    kind: str
    delta: int
    balance: int


class Database:
    def __init__(self, path: str | Path):
        self.path = path

    @contextmanager
    def connect(self, write: bool = False):
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.row_factory = sqlite3.Row
            if write:
                connection.execute("BEGIN IMMEDIATE")
            yield connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS balances (
                    user_id TEXT PRIMARY KEY,
                    balance INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS operations (
                    operation_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    order_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    delta INTEGER NOT NULL,
                    balance INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS operations_by_order
                    ON operations (user_id, order_id, kind);
                CREATE TABLE IF NOT EXISTS order_spending (
                    order_id TEXT PRIMARY KEY,
                    amount TEXT NOT NULL
                );
                """
            )

    def get_balance(self, connection, user_id: str) -> int:
        row = connection.execute(
            "SELECT balance FROM balances WHERE user_id = ?", (user_id,)
        ).fetchone()
        return row["balance"] if row else 0

    def find_operation(self, connection, operation_id: str) -> Operation | None:
        row = connection.execute(
            "SELECT * FROM operations WHERE operation_id = ?", (operation_id,)
        ).fetchone()
        return Operation(**row) if row else None

    def order_changes(self, connection, user_id: str, order_id: str) -> dict[str, int]:
        rows = connection.execute(
            """
            SELECT kind, SUM(delta) AS total FROM operations
            WHERE user_id = ? AND order_id = ? GROUP BY kind
            """,
            (user_id, order_id),
        )
        return {row["kind"]: row["total"] for row in rows}

    def order_spending(self, connection, order_id: str) -> Decimal:
        row = connection.execute(
            "SELECT amount FROM order_spending WHERE order_id = ?", (order_id,)
        ).fetchone()
        return Decimal(row["amount"]) if row else Decimal(0)

    def save_order_spending(self, connection, order_id: str, amount: Decimal) -> None:
        connection.execute(
            """
            INSERT INTO order_spending (order_id, amount) VALUES (?, ?)
            ON CONFLICT (order_id) DO UPDATE SET amount = excluded.amount
            """,
            (order_id, str(amount)),
        )

    def save(self, connection, operation: Operation) -> None:
        connection.execute(
            """
            INSERT INTO balances (user_id, balance) VALUES (?, ?)
            ON CONFLICT (user_id) DO UPDATE SET balance = excluded.balance
            """,
            (operation.user_id, operation.balance),
        )
        connection.execute(
            """
            INSERT INTO operations (operation_id, user_id, order_id, kind, delta, balance)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                operation.operation_id,
                operation.user_id,
                operation.order_id,
                operation.kind,
                operation.delta,
                operation.balance,
            ),
        )
