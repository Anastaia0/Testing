from decimal import Decimal

from bonuses.orders import Order, OrderClient
from bonuses.rules import BonusError, check_spending, earned_bonuses
from bonuses.storage import Database, Operation


ORDER_STATUSES = {"earn": "PAID", "spend": "PENDING_PAYMENT", "refund": "REFUNDED"}


class BonusService:
    def __init__(self, database: Database, orders: OrderClient):
        self.database = database
        self.orders = orders

    def balance(self, user_id: str) -> int:
        with self.database.connect() as connection:
            return self.database.get_balance(connection, user_id)

    def earn(self, user_id: str, order_id: str, operation_id: str) -> int:
        return self._apply("earn", user_id, order_id, operation_id)

    def spend(self, user_id: str, order_id: str, operation_id: str, amount: int) -> int:
        return self._apply("spend", user_id, order_id, operation_id, amount)

    def refund(self, user_id: str, order_id: str, operation_id: str) -> int:
        return self._apply("refund", user_id, order_id, operation_id)

    def _apply(
        self, kind: str, user_id: str, order_id: str, operation_id: str, amount: int = 0
    ) -> int:
        with self.database.connect() as connection:
            previous = self.database.find_operation(connection, operation_id)
        if previous is not None:
            return replay(previous, kind, user_id, order_id, amount)

        order = self.orders.get_order(order_id)
        if order.order_id != order_id or order.user_id != user_id:
            raise BonusError("order_mismatch")

        with self.database.connect(write=True) as connection:
            previous = self.database.find_operation(connection, operation_id)
            if previous is not None:
                return replay(previous, kind, user_id, order_id, amount)
            if order.status != ORDER_STATUSES[kind]:
                raise BonusError("wrong_order_status")

            balance = self.database.get_balance(connection, user_id)
            changes = self.database.order_changes(connection, user_id, order_id)
            if kind == "spend":
                saved_spending = self.database.order_spending(connection, order_id)
                total_spent = max(order.bonus_paid, saved_spending, -changes.get("spend", 0))
                limit = order.total_amount * Decimal("0.30") - total_spent
                check_spending(amount, balance, limit)
                self.database.save_order_spending(connection, order_id, total_spent + amount)
                delta = -amount
            else:
                delta = purchase_change(kind, order, changes)
            new_balance = balance + delta
            operation = Operation(operation_id, user_id, order_id, kind, delta, new_balance)
            self.database.save(connection, operation)
            return new_balance


def replay(operation: Operation, kind: str, user_id: str, order_id: str, amount: int) -> int:
    if (operation.kind, operation.user_id, operation.order_id) != (kind, user_id, order_id):
        raise BonusError("operation_conflict")
    if kind == "spend" and amount != -operation.delta:
        raise BonusError("operation_conflict")
    return operation.balance


def purchase_change(kind: str, order: Order, changes: dict[str, int]) -> int:
    if kind == "earn":
        if "earn" in changes:
            raise BonusError("already_earned")
        return earned_bonuses(order.total_amount, order.bonus_paid)
    if "refund" in changes:
        raise BonusError("already_refunded")
    return -changes.get("earn", 0)
