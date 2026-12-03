from decimal import Decimal


class BonusError(ValueError):
    pass


def earned_bonuses(total_amount: Decimal, bonus_paid: Decimal) -> int:
    raise NotImplementedError


def check_spending(amount: int, balance: int, limit: Decimal) -> None:
    raise NotImplementedError
