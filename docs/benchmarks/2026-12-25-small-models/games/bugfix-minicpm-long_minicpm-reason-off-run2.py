import json
import unittest
from unittest.mock import mock_open, patch


class Cart:
    def __init__(self, items=None):
        if items is None:
            items = []
        self.items = list(items)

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
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_mutable_default_items(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("a", 1)
        self.assertEqual(c2.items, [], "mutable default shared state")

    def test_remove_no_iteration_mutation(self):
        c = Cart()
        c.add("a", 1, 1)
        c.add("b", 2, 1)
        c.add("c", 3, 1)
        c.remove("b")
        self.assertEqual([i["sku"] for i in c.items], ["a", "c"])

    def test_total_discount(self):
        c = Cart()
        c.add("a", 10)
        c.add("b", 20)
        self.assertEqual(c.total(discount_percent=50, tax_rate=0.2), 6.0)

    def test_total_no_discount(self):
        c = Cart()
        c.add("a", 10)
        self.assertEqual(c.total(tax_rate=0.2), 2.0)

    def test_cheapest(self):
        c = Cart()
        c.add("a", 5)
        c.add("b", 1)
        c.add("c", 3)
        self.assertEqual([i["sku"] for i in c.cheapest(2)], ["b", "c"])

    def test_cheapest_empty(self):
        c = Cart()
        self.assertEqual(c.cheapest(3), [])

    def test_save_and_load(self):
        c = Cart()
        c.add("a", 1, 2)
        with patch("builtins.open", mock_open()) as m:
            c.save("x.json")
            m.assert_called_once_with("x.json", "w")
        loaded = Cart.load("x.json")
        self.assertEqual(loaded.items, [{"sku": "a", "price": 1, "qty": 2}])

    def test_load_missing_file(self):
        with patch("builtins.open", mock_open()):
            c = Cart.load("missing.json")
            self.assertEqual(c.items, [])

    def test_merge_does_not_alias(self):
        a = Cart()
        a.add("a", 1)
        b = Cart()
        b.add("b", 2)
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "a", "price": 1, "qty": 1}])
        self.assertEqual(merged.items, [{"sku": "a", "price": 1, "qty": 1}, {"sku": "b", "price": 2, "qty": 1}])


if __name__ == "__main__":
    unittest.main()
