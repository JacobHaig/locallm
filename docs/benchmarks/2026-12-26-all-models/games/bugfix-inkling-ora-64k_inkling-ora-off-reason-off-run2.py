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
        for item in self.items:
            if item["sku"] == sku:
                self.items.remove(item)
                break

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
        with open(path) as f:
            return cls(json.load(f))


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_mutable_default_is_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("a", 1)
        self.assertEqual(c2.items, [])

    def test_constructor_copies_items(self):
        source = [{"sku": "a", "price": 1, "qty": 1}]
        cart = Cart(source)
        source[0]["qty"] = 99
        self.assertEqual(cart.items[0]["qty"], 1)

    def test_add_increments_existing_qty(self):
        cart = Cart()
        cart.add("a", 2, 1)
        cart.add("a", 2, 3)
        self.assertEqual(cart.items, [{"sku": "a", "price": 2, "qty": 4}])

    def test_remove_stops_after_first_match(self):
        cart = Cart([
            {"sku": "a", "price": 1, "qty": 1},
            {"sku": "b", "price": 2, "qty": 1},
            {"sku": "a", "price": 1, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual([item["sku"] for item in cart.items], ["b", "a"])

    def test_total_uses_qty_discount_and_tax(self):
        cart = Cart([
            {"sku": "a", "price": 10, "qty": 2},
            {"sku": "b", "price": 5, "qty": 1},
        ])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 27.0)

    def test_cheapest_returns_n_lowest_prices(self):
        cart = Cart([
            {"sku": "a", "price": 5, "qty": 1},
            {"sku": "b", "price": 1, "qty": 1},
            {"sku": "c", "price": 3, "qty": 1},
        ])
        self.assertEqual([item["sku"] for item in cart.cheapest(2)], ["b", "c"])

    def test_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart = Cart([{"sku": "a", "price": 2, "qty": 3}])
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_load_does_not_swallow_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_path = os.path.join(tmp, "bad.json")
            with open(bad_path, "w") as f:
                f.write("{")
            with self.assertRaises(json.JSONDecodeError):
                Cart.load(bad_path)
            with self.assertRaises(FileNotFoundError):
                Cart.load(os.path.join(tmp, "missing.json"))

    def test_merge_does_not_mutate_inputs_and_combines_qty(self):
        a = Cart([{"sku": "a", "price": 2, "qty": 1}])
        b = Cart([
            {"sku": "a", "price": 2, "qty": 3},
            {"sku": "b", "price": 5, "qty": 1},
        ])
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "a", "price": 2, "qty": 1}])
        self.assertEqual(b.items, [
            {"sku": "a", "price": 2, "qty": 3},
            {"sku": "b", "price": 5, "qty": 1},
        ])
        self.assertEqual(merged.items, [
            {"sku": "a", "price": 2, "qty": 4},
            {"sku": "b", "price": 5, "qty": 1},
        ])


if __name__ == "__main__":
    unittest.main()
