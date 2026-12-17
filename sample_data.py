"""Generate realistic *fake* expenses for demos and screenshots.

None of this is real financial data. A fixed random seed makes the output
repeatable, which keeps screenshots consistent.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from typing import Any

# (category, description choices, min amount, max amount, payment methods, weight)
_TEMPLATES: list[tuple[str, list[str], float, float, list[str], int]] = [
    (
        "Food",
        ["Groceries", "Lunch at cafe", "Dinner out", "Coffee", "Snacks", "Food delivery", "Bakery"],
        40,
        1200,
        ["UPI", "Cash", "Debit Card"],
        30,
    ),
    (
        "Transportation",
        ["Metro card top-up", "Auto rickshaw", "Fuel", "Cab ride", "Bus ticket"],
        20,
        1500,
        ["UPI", "Cash", "Credit Card"],
        16,
    ),
    (
        "Shopping",
        ["Clothes", "Shoes", "Electronics accessory", "Home supplies", "Books"],
        200,
        4500,
        ["Credit Card", "UPI", "Debit Card"],
        10,
    ),
    (
        "Entertainment",
        ["Movie tickets", "Streaming subscription", "Concert", "Gaming"],
        150,
        2500,
        ["Credit Card", "UPI"],
        8,
    ),
    (
        "Healthcare",
        ["Pharmacy", "Doctor consultation", "Lab test"],
        100,
        3000,
        ["UPI", "Cash", "Debit Card"],
        5,
    ),
    (
        "Education",
        ["Online course", "Stationery", "Workshop fee", "Textbook"],
        100,
        5000,
        ["Net Banking", "UPI", "Credit Card"],
        4,
    ),
    (
        "Bills",
        ["Electricity bill", "Mobile recharge", "Internet bill", "Water bill"],
        200,
        3500,
        ["Net Banking", "UPI"],
        7,
    ),
    (
        "Others",
        ["Gift", "Donation", "Haircut", "Laundry"],
        50,
        1500,
        ["Cash", "UPI", "Digital Wallet"],
        5,
    ),
]


def generate_sample_expenses(
    days: int = 180, per_day: float = 1.6, seed: int = 42, end: date | None = None
) -> list[dict[str, Any]]:
    """Return roughly ``days * per_day`` fake expense dicts ending at ``end``."""
    rng = random.Random(seed)
    end = end or date.today()
    weights = [template[-1] for template in _TEMPLATES]
    expenses: list[dict[str, Any]] = []

    for offset in range(days):
        day = end - timedelta(days=offset)
        count = max(0, round(rng.gauss(per_day, 1.0)))
        for _ in range(count):
            category, descriptions, low, high, methods, _w = rng.choices(
                _TEMPLATES, weights=weights
            )[0]
            # Skew towards smaller amounts, like real spending.
            amount = round(low + (high - low) * rng.random() ** 2.2, 2)
            expenses.append(
                {
                    "amount": max(amount, 1.0),
                    "category": category,
                    "description": rng.choice(descriptions),
                    "expense_date": day,
                    "payment_method": rng.choice(methods),
                    "notes": "Sample data" if rng.random() < 0.15 else "",
                }
            )
    return expenses
