import json
import os
import copy
import unittest
import tempfile


class Cart:
    def __init__(self, items=None):
        if items is None:
            self.items = []
        elif isinstance(items, list):
            self.items = [dict(item) for item in items]
        else:
            raise TypeError("items must be a list of dicts")

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] = item["qty"] + qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for index, item in enumerate(self.items):
            if item["sku"] == sku:
                del self.items[index]
                return

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(item["price"] * item["qty"] for item in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        if n <= 0:
            return []
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.items, f)

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("Loaded cart must be a list")
        return cls(data)


def merge(a, b):
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_init_does_not_share_default_items(self):
        a = Cart()
        b = Cart()
        a.add("x", 1, 2)
        self.assertEqual(a.items, [{"sku": "x", "price": 1, "qty": 2}])
        self.assertEqual(b.items, [])

    def test_init_copies_provided_items(self):
        original = [{"sku": "x", "price": 1, "qty": 2}]
        cart = Cart(original)
        cart.items[0]["qty"] = 99
        self.assertEqual(original[0]["qty"], 2)

    def test_add_increments_existing_quantity(self):
        cart = Cart()
        cart.add("x", 10, 2)
        cart.add("x", 12, 3)
        self.assertEqual(cart.items, [{"sku": "x", "price": 10, "qty": 5}])

    def test_remove_removes_first_match_only_and_does_not_continue_after_removal(self):
        cart = Cart([
            {"sku": "a", "price": 1, "qty": 1},
            {"sku": "b", "price": 2, "qty": 1},
            {"sku": "a", "price": 1, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual([item["sku"] for item in cart.items], ["b", "a"])

    def test_total_uses_qty_percentage_discount_and_tax(self):
        cart = Cart([
            {"sku": "x", "price": 10, "qty": 2},
            {"sku": "y", "price": 5, "qty": 1},
        ])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 27.0)

    def test_cheapest_returns_lowest_prices(self):
        cart = Cart([
            {"sku": "a", "price": 5, "qty": 1},
            {"sku": "b", "price": 1, "qty": 3},
            {"sku": "c", "price": 3, "qty": 1},
            {"sku": "d", "price": 2, "qty": 2},
        ])
        self.assertEqual(
            cart.cheapest(2),
            [
                {"sku": "b", "price": 1, "qty": 3},
                {"sku": "d", "price": 2, "qty": 2},
            ],
        )
        self.assertEqual(cart.cheapest(0), [])

    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "cart.json")
            cart = Cart([{"sku": "x", "price": 2, "qty": 3}])
            cart.save(path)
            self.assertEqual(
                Cart.load(path).items,
                [{"sku": "x", "price": 2, "qty": 3}],
            )

    def test_load_raises_for_missing_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "missing.json")
            with self.assertRaises(OSError):
                Cart.load(path)

    def test_load_raises_for_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "bad.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write("{not json")
            with self.assertRaises(json.JSONDecodeError):
                Cart.load(path)

    def test_merge_returns_new_cart_and_does_not_mutate_inputs(self):
        a = Cart([
            {"sku": "x", "price": 1, "qty": 1},
            {"sku": "y", "price": 2, "qty": 2},
        ])
        b = Cart([
            {"sku": "x", "price": 1, "qty": 3},
            {"sku": "z", "price": 4, "qty": 1},
        ])
        a_before = copy.deepcopy(a.items)
        b_before = copy.deepcopy(b.items)

        merged = merge(a, b)

        self.assertIsNot(merged, a)
        self.assertEqual(a.items, a_before)
        self.assertEqual(b.items, b_before)
        self.assertEqual(
            merged.items,
            [
                {"sku": "x", "price": 1, "qty": 4},
                {"sku": "y", "price": 2, "qty": 2},
                {"sku": "z", "price": 4, "qty": 1},
            ],
        )


if __name__ == "__main__":
    unittest.main()
