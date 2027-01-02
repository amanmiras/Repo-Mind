from pricing import calculate_discount
from tax import add_tax


def checkout_total(price, discount_percent, tax_percent):
    discounted = calculate_discount(price, discount_percent)
    return add_tax(price, tax_percent)