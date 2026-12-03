from bonuses.orders import OrderClient
from bonuses.storage import Database


class BonusService:
    def __init__(self, database: Database, orders: OrderClient):
        self.database = database
        self.orders = orders

    def balance(self, user_id: str) -> int:
        raise NotImplementedError

    def earn(self, user_id: str, order_id: str, operation_id: str) -> int:
        raise NotImplementedError

    def spend(self, user_id: str, order_id: str, operation_id: str, amount: int) -> int:
        raise NotImplementedError

    def refund(self, user_id: str, order_id: str, operation_id: str) -> int:
        raise NotImplementedError
