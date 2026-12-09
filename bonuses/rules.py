from decimal import Decimal
from math import floor


class BonusError(ValueError):
    pass


def earned_bonuses(total_amount: Decimal, bonus_paid: Decimal) -> int:
    return floor((total_amount - bonus_paid) * Decimal("0.05"))


def check_spending(amount: int, balance: int, limit: Decimal) -> None:
    if amount <= 0:
        raise BonusError("invalid_amount")
    if amount > limit:
        raise BonusError("order_limit")
    if amount > balance:
        raise BonusError("insufficient_balance")
