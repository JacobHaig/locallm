import json
import unittest
from unittest.mock import mock_open, patch


class Cart:
    def __init__(self, items=None):
        if items is None:
            items = []
        self.items = items

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] = qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for item in self.items:
            if item["sku"] == sku:
                self.items.remove(item)
                return

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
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
        except Exception:
            return cls()


def merge(a, b):
    merged = Cart(a)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_mutable_default_argument_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("a", 1)
        self.assertEqual(c2.items, [])

    def test_remove_does_not_skip_elements(self):
        c = Cart()
        for sku in ["a", "b", "c"]:
            c.add(sku, 1)
        c.remove("b")
        self.assertEqual([i["sku"] for i in c.items], ["a", "c"])

    def test_total_applies_discount(self):
        c = Cart()
        c.add("a", 100)
        self.assertEqual(c.total(discount_percent=50, tax_rate=0), 50)

    def test_total_uses_tax_rate(self):
        c = Cart()
        c.add("a", 100)
        self.assertEqual(c.total(discount_percent=0, tax_rate=0.1), 10)

    def test_cheapest_returns_n_cheapest(self):
        c = Cart()
        for sku, price in [("a", 3), ("b", 1), ("c", 2)]:
            c.add(sku, price)
        self.assertEqual([i["sku"] for i in c.cheapest(2)], ["b", "c"])

    def test_cheapest_empty(self):
        c = Cart()
        self.assertEqual(c.cheapest(5), [])

    def test_save_closes_file(self):
        with patch("builtins.open", mock_open()) as m:
            c = Cart()
            c.add("a", 1)
            c.save("x")
            m.assert_called_once_with("x", "w")
            self.assertIn("a", m().write().call_args[0][0])

    def test_load_returns_cart_on_valid_file(self):
        data = [{"sku": "a", "price": 1, "qty": 1}]
        with patch("builtins.open", mock_open(read_data=json.dumps(data))):
            c = Cart.load("x")
            self.assertEqual([i["sku"] for i in c.items], ["a"])

    def test_load_returns_empty_cart_on_bad_file(self):
        with patch("builtins.open", mock_open(read_data="not json")):
            c = Cart.load("x")
            self.assertEqual(c.items, [])

    def test_merge_does_not_mutate_a(self):
        a = Cart()
        a.add("a", 1)
        b = Cart()
        b.add("b", 2)
        merged = merge(a, b)
        self.assertEqual([i["sku"] for i in a.items], ["a"])
        self.assertEqual([i["sku"] for i in b.items], ["b"])
        self.assertEqual([i["sku"] for i in merged.items], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
