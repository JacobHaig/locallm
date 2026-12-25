import json
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

# NOTE: the tests below live in the same block and reference Cart/merge directly.
# In a separate file you would instead do:  from cart import Cart, merge


class Cart:
    def __init__(self, items=None):
        self.items = items if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["price"] = price
                item["qty"] = qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for item in self.items:
            if item["sku"] == sku:
                self.items.remove(item)

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        with open(path) as f:
            return cls(json.load(f))


def merge(a, b):
    merged = a
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):

    # Bug 1: mutable default argument -> instances share state
    def test_no_shared_default_items(self):
        a = Cart()
        b = Cart()
        a.add("a", 10, 2)
        self.assertEqual(b.items, [])

    # Bug 4: add must update price, not just qty, for an existing sku
    def test_add_updates_existing_item_price(self):
        c = Cart()
        c.add("a", 10)
        c.add("a", 20)
        self.assertEqual(c.items, [{"sku": "a", "price": 20, "qty": 1}])

    # Bug 2: discount must be applied as a percentage of the subtotal
    def test_total_applies_discount(self):
        c = Cart()
        c.add("a", 100)
        self.assertEqual(c.total(discount_percent=10, tax_rate=0), 90.0)

    # Bug 3: tax must add to the (discounted) subtotal, not replace it
    def test_total_applies_tax(self):
        c = Cart()
        c.add("a", 100)
        self.assertEqual(c.total(discount_percent=0, tax_rate=0.2), 120.0)

    # Bug 5: cheapest() must sort ascending and return exactly n items
    def test_cheapest_returns_n_cheapest(self):
        c = Cart()
        c.add("a", 30)
        c.add("b", 10)
        c.add("c", 20)
        self.assertEqual([i["sku"] for i in c.cheapest(2)], ["b", "c"])

    # Bug 6: save must close the file (use a context manager)
    def test_save_closes_file(self):
        f = MagicMock()
        f.__exit__.return_value = None
        with patch("builtins.open", return_value=f):
            c = Cart()
            c.add("a", 10)
            c.save("cart.json")
        f.close.assert_called_once()

    # Sanity: saved cart can be reloaded
    def test_save_and_load_roundtrip(self):
        path = os.path.join(tempfile.gettempdir(), "cart_rt.json")
        try:
            c = Cart()
            c.add("a", 10)
            c.add("b", 20)
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(sorted(i["sku"] for i in loaded.items), ["a", "b"])
        finally:
            if os.path.exists(path):
                os.remove(path)

    def test_load_valid_file(self):
        path = os.path.join(tempfile.gettempdir(), "cart_ok.json")
        with open(path, "w") as fh:
            fh.write(json.dumps([{"sku": "x", "price": 3, "qty": 4}]))
        try:
            self.assertEqual(Cart.load(path).items, [{"sku": "x", "price": 3, "qty": 4}])
        finally:
            if os.path.exists(path):
                os.remove(path)

    # Bug 7: load must not swallow I/O/JSON errors; it must surface them
    def test_load_missing_file_raises(self):
        with self.assertRaises(OSError):
            Cart.load("does_not_exist.json")

    def test_merge(self):
        a = Cart()
        b = Cart()
        b.add("a", 10, 2)
        b.add("c", 5)
        self.assertEqual([i["sku"] for i in merge(a, b).items], ["a", "c"])


if __name__ == "__main__":
    unittest.main()
