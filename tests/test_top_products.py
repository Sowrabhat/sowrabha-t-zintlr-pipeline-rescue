from decimal import Decimal

from report.build import top_products


def test_top_products_in_one_pass():

    records = iter([
        {
            "sku": "B",
            "order_id": "O1",
            "qty": 1,
            "amount_inr": Decimal("30.00"),
        },
        {
            "sku": "A",
            "order_id": "O2",
            "qty": 2,
            "amount_inr": Decimal("20.00"),
        },
        {
            "sku": "A",
            "order_id": "O2",
            "qty": 1,
            "amount_inr": Decimal("10.00"),
        },
    ])

    assert top_products(records) == [
        [1, "A", 1, 3, "30.00"],
        [2, "B", 1, 1, "30.00"],
    ]