import json
import os
import tempfile
import unittest
from unittest.mock import patch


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
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        if n <= 0:
            return []
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r") as f:
                data = json.load(f)
            if not isinstance(data, list):
                return cls()
            return cls(data)
        except (OSError, ValueError, TypeError):
            return cls()


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class _TrackingFile:
    """File stand-in that records whether __exit__/close() was called."""

    def __init__(self, path, mode="r", initial_data=""):
        self.path = path
        self.mode = mode
        self._data = initial_data
        self.closed = False

    def write(self, data):
        self._data = data
        return len(data)

    def read(self, *args, **kwargs):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.closed = True
        return False

    def close(self):
        self.closed = True


class TestCart(unittest.TestCase):
    def test_init_default_is_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10, 1)
        self.assertEqual(c2.items, [])
        self.assertEqual(len(c1.items), 1)

    def test_init_copies_passed_items(self):
        source = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(source)
        cart.add("A", 10, 2)
        cart.add("B", 5, 1)
        self.assertEqual(source, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(cart.items[0]["qty"], 3)
        self.assertEqual(len(cart.items), 2)

    def test_add_increments_existing_qty(self):
        cart = Cart()
        cart.add("A", 10, 2)
        cart.add("A", 10, 3)
        cart.add("B", 20)
        self.assertEqual(cart.items[0], {"sku": "A", "price": 10, "qty": 5})
        self.assertEqual(cart.items[1], {"sku": "B", "price": 20, "qty": 1})

    def test_remove_removes_all_matching_without_skipping(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 20, "qty": 1},
            {"sku": "A", "price": 10, "qty": 3},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])
        cart.remove("missing")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_total_includes_qty(self):
        cart = Cart()
        cart.add("A", 10, 3)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 30.0)

    def test_total_discount_is_percent_of_subtotal(self):
        cart = Cart()
        cart.add("A", 100, 1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)
        self.assertEqual(cart.total(discount_percent=25, tax_rate=0), 75.0)

    def test_total_applies_tax_on_top(self):
        cart = Cart()
        cart.add("A", 100, 1)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.1), 110.0)

    def test_total_combined_qty_discount_tax(self):
        cart = Cart()
        cart.add("A", 50, 2)
        cart.add("B", 20, 1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.1), 118.8)

    def test_cheapest_returns_lowest_first(self):
        cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
            {"sku": "C", "price": 20, "qty": 1},
        ])
        self.assertEqual([i["price"] for i in cart.cheapest(3)], [10, 20, 30])

    def test_cheapest_returns_exactly_n(self):
        cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
            {"sku": "C", "price": 20, "qty": 1},
        ])
        self.assertEqual(len(cart.cheapest(1)), 1)
        self.assertEqual([i["price"] for i in cart.cheapest(2)], [10, 20])
        self.assertEqual(cart.cheapest(0), [])
        self.assertEqual(len(cart.cheapest(10)), 3)

    def test_save_closes_file(self):
        created = []

        def fake_open(path, mode="r", *args, **kwargs):
            f = _TrackingFile(path, mode)
            created.append(f)
            return f

        with patch("builtins.open", fake_open):
            cart = Cart()
            cart.add("A", 10, 2)
            cart.save("dummy.json")

        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].closed)
        self.assertEqual(json.loads(created[0]._data),
                         [{"sku": "A", "price": 10, "qty": 2}])

    def test_load_closes_file(self):
        created = []
        payload = [{"sku": "A", "price": 10, "qty": 2}]

        def fake_open(path, mode="r", *args, **kwargs):
            f = _TrackingFile(path, mode, initial_data=json.dumps(payload))
            created.append(f)
            return f

        with patch("builtins.open", fake_open):
            cart = Cart.load("dummy.json")

        self.assertEqual(cart.items, payload)
        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].closed)

    def test_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart = Cart()
            cart.add("A", 10, 2)
            cart.add("B", 20, 1)
            cart.save(path)
            self.assertEqual(Cart.load(path).items, cart.items)

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(Cart.load(os.path.join(tmp, "nope.json")).items, [])

    def test_load_corrupt_json_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("not json {")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_keyboard_interrupt(self):
        def raising_open(*args, **kwargs):
            raise KeyboardInterrupt

        with patch("builtins.open", raising_open):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load("dummy.json")

    def test_load_does_not_swallow_unexpected_exceptions(self):
        def raising_open(*args, **kwargs):
            raise RuntimeError("boom")

        with patch("builtins.open", raising_open):
            with self.assertRaises(RuntimeError):
                Cart.load("dummy.json")


class TestMerge(unittest.TestCase):
    def test_merge_returns_new_cart_and_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("B", 20, 2)
        a_before = [dict(i) for i in a.items]
        b_before = [dict(i) for i in b.items]

        merged = merge(a, b)

        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, a_before)
        self.assertEqual(b.items, b_before)
        by_sku = {i["sku"]: i for i in merged.items}
        self.assertEqual(by_sku["A"], {"sku": "A", "price": 10, "qty": 1})
        self.assertEqual(by_sku["B"], {"sku": "B", "price": 20, "qty": 2})

        merged.add("A", 10, 5)
        self.assertEqual(a.items, a_before)

    def test_merge_sums_qty_for_duplicate_skus(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("A", 10, 2)
        merged = merge(a, b)
        self.assertEqual(merged.items, [{"sku": "A", "price": 10, "qty": 3}])
        self.assertEqual(a.items[0]["qty"], 1)
        self.assertEqual(b.items[0]["qty"], 2)


if __name__ == "__main__":
    unittest.main()
