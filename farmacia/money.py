"""Centavo arithmetic matching the authoritative checkout quote."""

import re
from typing import Any


def price_to_cents(value: Any) -> int:
    """Accept finite, nonnegative prices with at most two decimal places."""
    text = str(value).strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", text):
        raise ValueError("Informe um preço válido, não negativo, com até duas casas decimais.")
    whole, _, fraction = text.partition(".")
    # Bound parsing before int() to avoid oversized form input and unsafe JSON numbers.
    if len(whole.lstrip("0")) > 14:
        raise ValueError("O preço informado excede o limite permitido.")
    cents = int(whole) * 100 + int(fraction.ljust(2, "0"))
    if cents > 9_007_199_254_740_991:
        raise ValueError("O preço informado excede o limite permitido.")
    return cents


def cart_amounts(cart: list[dict[str, Any]], registered: bool) -> tuple[int, int, int]:
    """Return subtotal, discount and total in cents; ties round upwards."""
    subtotal = sum(price_to_cents(item["preco"]) * int(item["quantidade"]) for item in cart)
    discount = (subtotal * 14 + 50) // 100 if registered else 0
    return subtotal, discount, subtotal - discount
