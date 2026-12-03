from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class Order:
    order_id: str
    user_id: str
    total_amount: Decimal
    bonus_paid: Decimal
    status: str


class OrderServiceError(Exception):
    pass


class OrderClient(Protocol):
    def get_order(self, order_id: str) -> Order: ...


class HttpOrderClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def get_order(self, order_id: str) -> Order:
        raise NotImplementedError
