import pytest

from checkout import checkout_total
from tax import add_tax


def test_tax():
    assert add_tax(200, 5) == pytest.approx(210)


def test_checkout_total():
    assert checkout_total(100, 10, 10) == pytest.approx(99)