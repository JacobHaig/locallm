import json
import copy
import unittest
from unittest.mock import patch, mock_open


class Cart:
    def __init__(self, items=None):
        self.items = items if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] = qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
        discounted = subtotal - subtotal * discount_percent / 100
        return round(discounted * tax_rate, 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path) as f:
                return cls(json.load(f))
        except (json.JSONDecodeError, OSError):
            return cls()


def merge(a, b):
    merged = Cart(items=[dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_mutable_default_argument(self):
        c1 = Cart()
        c1.add("A", 1)
        c2 = Cart()
        self.assertEqual(c2.items, [])

    def test_save_closes_file(self):
        with patch("builtins.open", mock_open()) as mock_file:
            Cart().save("path")
            mock_file.assert_called()
            mock_file().write.assert_called()
            mock_file().close.assert_called()

    def test_total_discount(self):
        c = Cart()
        c.add("A", 100)
        self.assertEqual(c.total(discount_percent=10), 180)

    def test_cheapest(self):
        c = Cart()
        c.add("A", 10)
        c.add("B", 20)
        c.add("C", 30)
        self.assertEqual(
            [i["sku"] for i in c.cheapest(2)],
            ["C", "B"]
        )

    def test_remove_all_matching(self):
        c = Cart()
        c.items.append({"sku": "A", "price": 1, "qty": 1})
        c.items.append({"sku": "A", "price": 2, "qty": 1})
        c.remove("A")
        self.assertEqual(c.items, [])

    def test_merge_does_not_mutate_input(self):
        a = Cart()
        a.add("A", 1, 1)
        b = Cart()
        b.add("B", 2, 1)
        merge(a, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 1, "qty": 1}])


if __name__ == "__main__":
    unittest.main()
