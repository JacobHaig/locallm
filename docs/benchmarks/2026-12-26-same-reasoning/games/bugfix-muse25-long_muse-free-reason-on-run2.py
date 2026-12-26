import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    def __init__(self, items=None):
        if items is None:
            self.items = []
        else:
            self.items = [dict(item) for item in items]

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
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return cls()
        return cls(data)


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCartInit(unittest.TestCase):
    def test_default_instances_do_not_share_items(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10.0)
        self.assertEqual(c2.items, [])
        self.assertEqual(len(c1.items), 1)

    def test_init_copies_passed_in_items(self):
        initial = [{"sku": "A", "price": 10.0, "qty": 1}]
        cart = Cart(initial)
        cart.add("B", 20.0)
        self.assertEqual(len(initial), 1)
        initial.append({"sku": "C", "price": 5.0, "qty": 1})
        self.assertEqual([item["sku"] for item in cart.items], ["A", "B"])
        initial[0]["qty"] = 99
        self.assertEqual(cart.items[0]["qty"], 1)


class TestCartAdd(unittest.TestCase):
    def test_add_existing_sku_increments_qty(self):
        cart = Cart()
        cart.add("A", 10.0, qty=1)
        cart.add("A", 10.0, qty=2)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 3)

    def test_add_distinct_skus(self):
        cart = Cart()
        cart.add("A", 10.0)
        cart.add("B", 20.0, qty=2)
        self.assertEqual(
            cart.items,
            [
                {"sku": "A", "price": 10.0, "qty": 1},
                {"sku": "B", "price": 20.0, "qty": 2},
            ],
        )


class TestCartRemove(unittest.TestCase):
    def test_remove_all_duplicate_skus(self):
        cart = Cart(
            [
                {"sku": "A", "price": 10.0, "qty": 1},
                {"sku": "A", "price": 10.0, "qty": 1},
                {"sku": "B", "price": 20.0, "qty": 1},
                {"sku": "A", "price": 10.0, "qty": 1},
            ]
        )
        cart.remove("A")
        self.assertEqual([item["sku"] for item in cart.items], ["B"])

    def test_remove_single_and_missing(self):
        cart = Cart()
        cart.add("A", 10.0)
        cart.add("B", 20.0)
        cart.add("C", 30.0)
        cart.remove("B")
        self.assertEqual([item["sku"] for item in cart.items], ["A", "C"])
        cart.remove("MISSING")
        self.assertEqual([item["sku"] for item in cart.items], ["A", "C"])


class TestCartTotal(unittest.TestCase):
    def test_total_includes_qty(self):
        cart = Cart()
        cart.add("A", 10.0, qty=2)
        cart.add("B", 5.0, qty=3)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 35.0)

    def test_total_discount_is_percentage(self):
        cart = Cart()
        cart.add("A", 100.0, qty=1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_adds_tax(self):
        cart = Cart()
        cart.add("A", 100.0, qty=1)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_total_combined(self):
        cart = Cart()
        cart.add("A", 20.0, qty=2)
        self.assertEqual(cart.total(discount_percent=25, tax_rate=0.1), 33.0)


class TestCartCheapest(unittest.TestCase):
    def test_cheapest_returns_cheapest_first(self):
        cart = Cart()
        cart.add("A", 30.0)
        cart.add("B", 10.0)
        cart.add("C", 20.0)
        self.assertEqual([item["price"] for item in cart.cheapest(2)], [10.0, 20.0])

    def test_cheapest_returns_n_items(self):
        cart = Cart()
        cart.add("A", 30.0)
        cart.add("B", 10.0)
        cart.add("C", 20.0)
        self.assertEqual(len(cart.cheapest(2)), 2)
        self.assertEqual(len(cart.cheapest(3)), 3)


class TestCartSaveLoad(unittest.TestCase):
    def test_save_then_load_roundtrip(self):
        cart = Cart()
        cart.add("A", 10.0, qty=2)
        cart.add("B", 5.0, qty=1)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "does-not-exist.json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_corrupt_json_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write("not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_propagates_unexpected_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[]")
            with mock.patch("json.load", side_effect=RuntimeError("boom")):
                with self.assertRaises(RuntimeError):
                    Cart.load(path)

    def test_save_closes_file(self):
        opened = []

        class FakeFile:
            def __init__(self, *args, **kwargs):
                self.written = ""
                self.close_called = False

            def write(self, data):
                self.written = data

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                self.close()
                return False

            def close(self):
                self.close_called = True

        def fake_open(*args, **kwargs):
            f = FakeFile()
            opened.append(f)
            return f

        cart = Cart()
        cart.add("SKU1", 10.0)
        with mock.patch("builtins.open", fake_open):
            cart.save("dummy.json")
        self.assertEqual(len(opened), 1)
        self.assertTrue(opened[0].close_called)
        self.assertIn("SKU1", opened[0].written)

    def test_load_closes_file(self):
        opened = []

        class FakeFile:
            def __init__(self, *args, **kwargs):
                self.close_called = False

            def read(self):
                return '[{"sku": "SKU1", "price": 10.0, "qty": 2}]'

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                self.close()
                return False

            def close(self):
                self.close_called = True

        def fake_open(*args, **kwargs):
            f = FakeFile()
            opened.append(f)
            return f

        with mock.patch("builtins.open", fake_open):
            cart = Cart.load("dummy.json")
        self.assertEqual(len(opened), 1)
        self.assertTrue(opened[0].close_called)
        self.assertEqual(cart.items, [{"sku": "SKU1", "price": 10.0, "qty": 2}])


class TestMerge(unittest.TestCase):
    def test_merge_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 10.0, qty=1)
        b = Cart()
        b.add("B", 20.0, qty=1)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10.0, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "B", "price": 20.0, "qty": 1}])
        self.assertEqual([item["sku"] for item in merged.items], ["A", "B"])

    def test_merge_combines_quantities(self):
        a = Cart()
        a.add("A", 10.0, qty=2)
        b = Cart()
        b.add("A", 10.0, qty=3)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 5)


if __name__ == "__main__":
    unittest.main()
