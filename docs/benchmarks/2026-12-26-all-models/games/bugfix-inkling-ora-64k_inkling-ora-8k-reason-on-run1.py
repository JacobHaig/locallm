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
        return sorted(self.items, key=lambda item: item["price"])[:max(0, n)]

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.items, f)

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding="utf-8") as f:
            return cls(json.load(f))


def merge(a, b):
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_default_items_are_not_shared_between_instances(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("a", 1, 1)
        self.assertEqual(c2.items, [])

    def test_add_increments_quantity_for_existing_sku(self):
        cart = Cart()
        cart.add("a", 10, 2)
        cart.add("a", 10, 3)
        self.assertEqual(cart.items, [{"sku": "a", "price": 10, "qty": 5}])

    def test_remove_removes_all_matching_items(self):
        cart = Cart([
            {"sku": "a", "price": 1, "qty": 1},
            {"sku": "a", "price": 2, "qty": 2},
            {"sku": "b", "price": 3, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual([item["sku"] for item in cart.items], ["b"])

    def test_total_uses_quantity_discount_and_tax(self):
        cart = Cart([
            {"sku": "a", "price": 10, "qty": 2},
            {"sku": "b", "price": 5, "qty": 1},
        ])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 27.0)

    def test_cheapest_returns_n_lowest_priced_items(self):
        cart = Cart([
            {"sku": "a", "price": 5, "qty": 1},
            {"sku": "b", "price": 1, "qty": 2},
            {"sku": "c", "price": 3, "qty": 1},
        ])
        self.assertEqual([item["sku"] for item in cart.cheapest(2)], ["b", "c"])

    def test_save_and_load_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            original = Cart([{"sku": "a", "price": 2, "qty": 3}])
            original.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, original.items)

    def test_load_errors_propagate(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "missing.json")
            with self.assertRaises(FileNotFoundError):
                Cart.load(missing)

            bad = os.path.join(tmp, "bad.json")
            with open(bad, "w", encoding="utf-8") as f:
                f.write("{not-json")
            with self.assertRaises(json.JSONDecodeError):
                Cart.load(bad)

    def test_merge_does_not_mutate_first_cart_and_combines_quantities(self):
        a = Cart([{"sku": "a", "price": 1, "qty": 1}])
        b = Cart([
            {"sku": "a", "price": 1, "qty": 2},
            {"sku": "b", "price": 2, "qty": 3},
        ])

        merged = merge(a, b)

        self.assertEqual(a.items, [{"sku": "a", "price": 1, "qty": 1}])
        self.assertEqual(merged.items, [
            {"sku": "a", "price": 1, "qty": 3},
            {"sku": "b", "price": 2, "qty": 3},
        ])


if __name__ == "__main__":
    unittest.main()
