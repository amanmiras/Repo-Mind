from pricing import calculate_discount


def calculate_final_price(price, discount_percent):
    return calculate_discount(price, discount_percent)


if __name__ == "__main__":
    print(calculate_final_price(100, 10))
