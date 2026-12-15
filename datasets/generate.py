"""Generate the ShopFlow raw dataset (deterministic: same seed → same CSVs).

ShopFlow is a fictional online shop for outdoor gear. These CSVs play the role of
what an EL tool (Fivetran, Airbyte, dlt, ...) would land in a warehouse's `raw`
schema: source-system column names, cents instead of dollars, inconsistent casing,
untrimmed strings. Exactly the mess staging models exist to clean up.

    python datasets/generate.py        # rewrites datasets/raw/*.csv

It also writes datasets/bad/: the same data plus a few rows of the kind of trouble
real pipelines meet (a re-synced duplicate, an orphaned order, a brand-new status).
Lesson 3.6 grades against it: `mise run lab:load --dataset bad`.

The CSVs are committed, so learners never need to run this.
"""

from __future__ import annotations

import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 20260101
OUT = Path(__file__).parent / "raw"
BAD = Path(__file__).parent / "bad"

FIRST = [
    "Ava",
    "Noah",
    "Mia",
    "Liam",
    "Zoe",
    "Omar",
    "Priya",
    "Kenji",
    "Sofia",
    "Lucas",
    "Amara",
    "Finn",
    "Chloe",
    "Mateo",
    "Ines",
    "Ravi",
    "Hana",
    "Leo",
    "Nia",
    "Elias",
    "Maya",
    "Jonas",
    "Aisha",
    "Theo",
]
LAST = [
    "Smith",
    "Garcia",
    "Chen",
    "Okafor",
    "Müller",
    "Rossi",
    "Nguyen",
    "Kowalski",
    "Silva",
    "Haddad",
    "Johansson",
    "Tanaka",
    "Dubois",
    "Patel",
    "O'Brien",
    "Novak",
    "Moreau",
    "Kaur",
    "Fischer",
    "Lopez",
]
DOMAINS = ["example.com", "mail.test", "inbox.test", "shopper.test"]
COUNTRIES = ["GB", "US", "DE", "FR", "NL", "ES", "IE", "SE"]

PRODUCTS = [
    # sku, name, category, price_cents
    ("TNT-001", "Ridgeline 2P Tent", "tents", 24900),
    ("TNT-002", "Summit 1P Ultralight Tent", "tents", 32900),
    ("TNT-003", "Basecamp 4P Family Tent", "tents", 41900),
    ("SLP-001", "Alpine -10C Sleeping Bag", "sleeping", 18900),
    ("SLP-002", "Featherlite Quilt", "sleeping", 21900),
    ("SLP-003", "Air Mattress Pro", "sleeping", 8900),
    ("PCK-001", "Trailhead 35L Backpack", "packs", 12900),
    ("PCK-002", "Expedition 65L Backpack", "packs", 23900),
    ("PCK-003", "Day Hiker 20L", "packs", 6900),
    ("CKG-001", "Titanium Pot Set", "cooking", 7900),
    ("CKG-002", "Pocket Gas Stove", "cooking", 4900),
    ("CKG-003", "Collapsible Mug", "cooking", 1500),
    ("NAV-001", "Baseplate Compass", "navigation", 2900),
    ("NAV-002", "GPS Handheld X2", "navigation", 27900),
    ("APP-001", "Storm Shell Jacket", "apparel", 19900),
    ("APP-002", "Merino Base Layer", "apparel", 7900),
    ("APP-003", "Trail Socks (3 pack)", "apparel", 2400),
    ("LGT-001", "Headlamp 400", "lighting", 3900),
    ("LGT-002", "Camp Lantern", "lighting", 4500),
    ("WTR-001", "Water Filter Straw", "water", 2900),
]

# Raw order statuses arrive in whatever case the source app felt like that day.
STATUS_WEIGHTS = [("completed", 60), ("shipped", 15), ("placed", 10), ("returned", 8), ("cancelled", 7)]
CASE_STYLES = [str.lower, str.upper, str.capitalize]
PAYMENT_METHODS = [("card", 70), ("paypal", 15), ("gift_card", 8), ("bank_transfer", 7)]


def weighted(rng: random.Random, pairs):
    values, weights = zip(*pairs, strict=True)
    return rng.choices(values, weights=weights, k=1)[0]


def messy_email(rng: random.Random, first: str, last: str, n: int) -> str:
    local = f"{first}.{last}{n}".lower().replace("'", "").replace("ü", "u")
    email = f"{local}@{rng.choice(DOMAINS)}"
    # ~35% of emails were typed with shift held or stray spaces: real-world mess.
    roll = rng.random()
    if roll < 0.15:
        email = email.title()
    elif roll < 0.25:
        email = email.upper()
    elif roll < 0.35:
        email = f"  {email} "
    return email


def write(name: str, header: list[str], rows: list[list], out: Path = OUT) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with (out / f"{name}.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  {out.name}/{name:<12} {len(rows):>5} rows")


def main() -> None:
    rng = random.Random(SEED)
    start = date(2025, 1, 1)

    customers = []
    for cid in range(1, 121):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        signup = start + timedelta(days=rng.randint(0, 300))
        customers.append(
            [cid, first, last, messy_email(rng, first, last, cid), signup.isoformat(), rng.choice(COUNTRIES)]
        )
    write("customers", ["id", "first_name", "last_name", "email", "signup_date", "country_code"], customers)

    products = [
        [pid, sku, name, cat, price, "true" if pid != 13 else "false"]
        for pid, (sku, name, cat, price) in enumerate(PRODUCTS, start=1)
    ]
    write("products", ["id", "sku", "name", "category", "price_cents", "is_active"], products)

    orders, items, payments = [], [], []
    item_id = payment_id = 0
    for oid in range(1, 401):
        cust = rng.choice(customers)
        signup = date.fromisoformat(cust[4])
        ordered = signup + timedelta(days=rng.randint(0, 120))
        status = weighted(rng, STATUS_WEIGHTS)
        placed_at = datetime.combine(ordered, datetime.min.time()) + timedelta(minutes=rng.randint(360, 1380))
        updated_at = placed_at + timedelta(hours=rng.randint(1, 96))
        orders.append(
            [oid, cust[0], ordered.isoformat(), rng.choice(CASE_STYLES)(status), updated_at.isoformat(sep=" ")]
        )

        total = 0
        for prod in rng.sample(products, k=rng.choices([1, 2, 3, 4], weights=[45, 30, 17, 8])[0]):
            item_id += 1
            qty = rng.choices([1, 2, 3], weights=[75, 20, 5])[0]
            total += qty * prod[4]
            items.append([item_id, oid, prod[0], qty, prod[4]])

        if status == "placed":
            continue  # not paid yet
        # Mostly one payment; sometimes split across a gift card and a card.
        if rng.random() < 0.1 and total > 3000:
            gift = rng.choice([1000, 2000, 2500])
            splits = [("gift_card", gift), ("card", total - gift)]
        else:
            splits = [(weighted(rng, PAYMENT_METHODS), total)]
        for method, amount in splits:
            payment_id += 1
            pay_status = "success" if rng.random() > 0.04 else "failed"
            paid_at = placed_at + timedelta(minutes=rng.randint(1, 30))
            payments.append([payment_id, oid, method, pay_status, amount, paid_at.isoformat(sep=" ")])
            if pay_status == "failed":  # customer retried and it went through
                payment_id += 1
                payments.append(
                    [payment_id, oid, method, "success", amount, (paid_at + timedelta(minutes=5)).isoformat(sep=" ")]
                )

    write("orders", ["id", "user_id", "order_date", "status", "_etl_loaded_at"], orders)
    write("order_items", ["id", "order_id", "product_id", "quantity", "unit_price_cents"], items)
    write("payments", ["id", "order_id", "payment_method", "status", "amount_cents", "created_at"], payments)

    write_bad(customers, products, orders, items, payments)


def write_bad(customers, products, orders, items, payments) -> None:
    """The raw data plus three realistic problems (lesson 3.6's bad-data drill):

    1. The EL tool re-synced customer 42: the same customer twice, email in different case.
    2. Order 401 belongs to customer 999, who doesn't exist (deleted upstream; the order wasn't).
    3. Order 402 has the status "Refunded": the app started emitting a new status.

    Orders 401 and 402 are otherwise consistent (one item, paid in full), so each problem
    trips exactly one kind of test.
    """
    c42 = next(c for c in customers if c[0] == 42)
    bad_customers = [*customers, [c42[0], c42[1], c42[2], c42[3].strip().upper(), c42[4], c42[5]]]

    bad_orders, bad_items, bad_payments = list(orders), list(items), list(payments)
    item_id, payment_id = len(items), len(payments)
    for oid, cust, status, prod in [(401, 999, "completed", products[6]), (402, 5, "Refunded", products[9])]:
        bad_orders.append([oid, cust, "2025-12-01", status, "2025-12-02 09:15:00"])
        item_id += 1
        bad_items.append([item_id, oid, prod[0], 1, prod[4]])
        payment_id += 1
        bad_payments.append([payment_id, oid, "card", "success", prod[4], "2025-12-01 10:02:00"])

    write("customers", ["id", "first_name", "last_name", "email", "signup_date", "country_code"], bad_customers, BAD)
    write("products", ["id", "sku", "name", "category", "price_cents", "is_active"], products, BAD)
    write("orders", ["id", "user_id", "order_date", "status", "_etl_loaded_at"], bad_orders, BAD)
    write("order_items", ["id", "order_id", "product_id", "quantity", "unit_price_cents"], bad_items, BAD)
    write("payments", ["id", "order_id", "payment_method", "status", "amount_cents", "created_at"], bad_payments, BAD)


if __name__ == "__main__":
    main()
