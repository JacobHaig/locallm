import json
import os
import tempfile
import unittest
from unittest import mock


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
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r") as f:
                return cls(json.load(f))
        except (OSError, ValueError, TypeError):
            return cls()


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# ------------------------- Tests -------------------------

class _TrackingFile:
    """File-like object that records whether it was closed via context manager."""

    def __init__(self, content=""):
        self._content = content
        self.written = ""
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.closed = True
        return False

    def write(self, data):
        self.written += data
        self._content = self.written
        return len(data)

    def read(self, *args, **kwargs):
        return self._content

    def close(self):
        self.closed = True


class TestCartInit(unittest.TestCase):
    def test_instances_do_not_share_default_items(self):
        c1 = Cart()
        c1.add("A", 10)
        c2 = Cart()
        self.assertEqual(c2.items, [])

    def test_init_copies_passed_items(self):
        initial = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(initial)
        cart.add("B", 20)
        cart.add("A", 10, qty=5)
        self.assertEqual(len(initial), 1)
        self.assertEqual(initial[0]["qty"], 1)
        self.assertEqual(cart.items[0]["qty"], 6)


class TestCartAddRemove(unittest.TestCase):
    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_add_existing_increments_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=1)
        cart.add("A", 10, qty=2)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 3)

    def test_remove_single_item(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_removes_all_matching_adjacent_items(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_nonexistent_is_noop(self):
        cart = Cart()
        cart.add("A", 10)
        cart.remove("ZZZ")
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])


class TestCartTotal(unittest.TestCase):
    def test_total_uses_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=3)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 30.0)

    def test_total_discount_is_percentage_of_subtotal(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_adds_tax(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_total_combined(self):
        cart = Cart()
        cart.add("A", 50, qty=2)  # subtotal 100
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 108.0)

    def test_total_empty_cart(self):
        self.assertEqual(Cart().total(), 0.0)


class TestCartCheapest(unittest.TestCase):
    def _cart(self):
        cart = Cart()
        cart.add("A", 30)
        cart.add("B", 10)
        cart.add("C", 20)
        return cart

    def test_cheapest_returns_cheapest_first(self):
        result = self._cart().cheapest(2)
        self.assertEqual([i["price"] for i in result], [10, 20])

    def test_cheapest_returns_n_items(self):
        self.assertEqual(len(self._cart().cheapest(3)), 3)
        self.assertEqual(len(self._cart().cheapest(2)), 2)
        self.assertEqual(len(self._cart().cheapest(1)), 1)
        self.assertEqual(self._cart().cheapest(1)[0]["sku"], "B")


class TestCartSaveLoad(unittest.TestCase):
    def test_save_load_roundtrip(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("B", 20, qty=1)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)

    def test_save_closes_file(self):
        files = []

        def fake_open(path, mode="w", *args, **kwargs):
            f = _TrackingFile()
            files.append(f)
            return f

        with mock.patch("builtins.open", fake_open):
            Cart([{"sku": "A", "price": 10, "qty": 1}]).save("cart.json")
        self.assertEqual(len(files), 1)
        self.assertTrue(files[0].closed)
        self.assertEqual(json.loads(files[0].written),
                         [{"sku": "A", "price": 10, "qty": 1}])

    def test_load_closes_file(self):
        files = []

        def fake_open(path, mode="r", *args, **kwargs):
            f = _TrackingFile('[{"sku": "A", "price": 10, "qty": 2}]')
            files.append(f)
            return f

        with mock.patch("builtins.open", fake_open):
            cart = Cart.load("cart.json")
        self.assertEqual(len(files), 1)
        self.assertTrue(files[0].closed)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(Cart.load(os.path.join(tmp, "nope.json")).items, [])

    def test_load_invalid_json_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("not json {")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_keyboard_interrupt(self):
        def raising_open(*args, **kwargs):
            raise KeyboardInterrupt

        with mock.patch("builtins.open", raising_open):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load("cart.json")


class TestMerge(unittest.TestCase):
    def test_merge_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("B", 20, qty=2)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "B", "price": 20, "qty": 2}])
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 20, "qty": 2},
        ])

    def test_merge_sums_duplicate_sku_qty(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        merged = merge(a, b)
        self.assertEqual(merged.items, [{"sku": "A", "price": 10, "qty": 3}])
        self.assertEqual(a.items[0]["qty"], 1)
        self.assertEqual(b.items[0]["qty"], 2)


if __name__ == "__main__":
    unittest.main()
