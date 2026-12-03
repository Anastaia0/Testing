import json
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import urlopen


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
        url = f"{self.base_url}/orders/{quote(order_id, safe='')}"
        try:
            with urlopen(url, timeout=5) as response:
                data = json.load(response, parse_float=Decimal, parse_constant=Decimal)
            order = Order(
                order_id=read_text(data["orderId"]),
                user_id=read_text(data["userId"]),
                total_amount=read_amount(data["totalAmount"]),
                bonus_paid=read_amount(data["bonusPaid"]),
                status=read_text(data["status"]),
            )
        except (URLError, OSError) as error:
            raise OrderServiceError("order_service_unavailable") from error
        except (KeyError, TypeError, ValueError) as error:
            raise OrderServiceError("invalid_order_data") from error

        if order.order_id != order_id or order.bonus_paid > order.total_amount:
            raise OrderServiceError("invalid_order_data")
        return order


def read_text(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError
    return value


def read_amount(value: object) -> Decimal:
    if type(value) not in (int, Decimal):
        raise ValueError
    amount = Decimal(value)
    if not amount.is_finite() or amount < 0:
        raise ValueError
    return amount
