import json
import os
import tempfile
import unittest


class Cart:
    def __init__(self, items=None):
        self.items = [dict(item) for item in items] if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(item["price"] * item["qty"] for item in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            json.dump(self.items, f)

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r") as f:
                data = json.load(f)
            return cls(data)
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return cls()


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_default_items_are_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("a", 10)
        self.assertEqual(c2.items, [])

    def test_add_existing_sku_increments_qty(self):
        cart = Cart()
        cart.add("a", 10, 2)
        cart.add("a", 10, 3)
        self.assertEqual(cart.items, [{"sku": "a", "price": 10, "qty": 5}])

    def test_remove_removes_all_matching_skus(self):
        cart = Cart([
            {"sku": "a", "price": 1, "qty": 1},
            {"sku": "a", "price": 1, "qty": 1},
            {"sku": "b", "price": 2, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual([item["sku"] for item in cart.items], ["b"])

    def test_total_uses_qty_percentage_discount_and_tax(self):
        cart = Cart([{"sku": "a", "price": 10, "qty": 2}])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 21.6)

    def test_cheapest_returns_n_lowest_priced_items(self):
        cart = Cart([
            {"sku": "a", "price": 5, "qty": 1},
            {"sku": "b", "price": 1, "qty": 1},
            {"sku": "c", "price": 3, "qty": 1},
            {"sku": "d", "price": 2, "qty": 1},
        ])
        self.assertEqual([item["sku"] for item in cart.cheapest(2)], ["b", "d"])

    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "cart.json")
            cart = Cart([{"sku": "a", "price": 10, "qty": 2}])
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_load_missing_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "missing.json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_invalid_json_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "bad.json")
            with open(path, "w") as f:
                f.write("not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_merge_does_not_mutate_first_cart_and_combines_quantities(self):
        a = Cart([{"sku": "a", "price": 10, "qty": 1}])
        b = Cart([
            {"sku": "a", "price": 10, "qty": 2},
            {"sku": "b", "price": 5, "qty": 1},
        ])
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "a", "price": 10, "qty": 1}])
        self.assertEqual(merged.items, [
            {"sku": "a", "price": 10, "qty": 3},
            {"sku": "b", "price": 5, "qty": 1},
        ])


if __name__ == "__main__":
    unittest.main()
