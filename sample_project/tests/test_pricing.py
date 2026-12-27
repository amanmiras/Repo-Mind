from pricing import calculate_discount


def test_ten_percent_discount():
    assert calculate_discount(100, 10) == 90


def test_fifty_percent_discount():
    assert calculate_discount(50, 50) == 25


def test_zero_discount():
    assert calculate_discount(100, 0) == 100
