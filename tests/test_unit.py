from decimal import Decimal

import pytest

from bonuses.rules import BonusError, check_spending, earned_bonuses


@pytest.mark.parametrize(
    ("total", "paid", "expected"), [("1000", "0", 50), ("1000", "300", 35), ("1019", "0", 50)]
)
def test_earned_bonuses_use_the_cash_amount(total, paid, expected):
    assert earned_bonuses(Decimal(total), Decimal(paid)) == expected


@pytest.mark.parametrize("amount", [299, 300])
def test_spending_up_to_the_limit_is_allowed(amount):
    check_spending(amount, 1000, Decimal("300"))


def test_spending_above_the_limit_is_rejected():
    with pytest.raises(BonusError, match="order_limit"):
        check_spending(301, 1000, Decimal("300"))


def test_negative_spending_is_rejected():
    with pytest.raises(BonusError, match="invalid_amount"):
        check_spending(-1, 100, Decimal("300"))


def test_zero_spending_is_rejected():
    with pytest.raises(BonusError, match="invalid_amount"):
        check_spending(0, 100, Decimal("300"))
