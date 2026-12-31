import json


class Cart:
    def __init__(self, items=None):
        if items is None:
            self.items = []
        else:
            # Copy the list and each dict so external mutation
            # (or later add/remove on this cart) cannot leak out.
            self.items = [dict(item) for item in items]

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Build a new list instead of mutating while iterating.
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
    # Cart(a.items) copies a's list/dicts via __init__, so neither
    # argument is mutated and a fresh cart is returned.
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
import os
import tempfile
import unittest
from unittest.mock import patch


class _TrackingFile:
    """File wrapper that records whether close() was called."""

    def __init__(self, real_file):
        self._real_file = real_file
        self.is_closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def write(self, data):
        return self._real_file.write(data)

    def read(self, *args, **kwargs):
        return self._real_file.read(*args, **kwargs)

    def close(self):
        self._real_file.close()
        self.is_closed = True

    def __getattr__(self, name):
        return getattr(self._real_file, name)


def _make_tracked_open(tracked):
    real_open = open

    def fake_open(path, mode="r", *args, **kwargs):
        handle = _TrackingFile(real_open(path, mode, *args, **kwargs))
        tracked.append(handle)
        return handle

    return fake_open


class TestCartInit(unittest.TestCase):
    def test_default_carts_do_not_share_items(self):
        a = Cart()
        b = Cart()
        a.add("A", 10)
        self.assertEqual(b.items, [])

    def test_init_copies_input_list_and_dicts(self):
        items = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(items)
        items.append({"sku": "B", "price": 20, "qty": 1})
        items[0]["qty"] = 99
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])
        # Mutating the cart must not mutate the caller's dicts either.
        cart.add("A", 10, qty=2)
        self.assertEqual(items[0]["qty"], 99)


class TestCartAddRemove(unittest.TestCase):
    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_add_existing_sku_increments_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=1)
        cart.add("A", 10, qty=3)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 4}])

    def test_add_existing_sku_default_qty_increments_by_one(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("A", 10)
        self.assertEqual(cart.items[0]["qty"], 2)

    def test_remove_single_item(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_all_duplicates(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_missing_sku_does_nothing(self):
        cart = Cart()
        cart.add("A", 10)
        cart.remove("ZZZ")
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])


class TestCartTotal(unittest.TestCase):
    def test_total_includes_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=3)
        cart.add("B", 5, qty=2)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 40.0)

    def test_total_applies_discount_as_percentage_of_subtotal(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)
        self.assertEqual(cart.total(discount_percent=25, tax_rate=0), 75.0)

    def test_total_adds_tax(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.1), 110.0)

    def test_total_combines_qty_discount_and_tax(self):
        cart = Cart()
        cart.add("A", 10, qty=2)  # subtotal 20
        # 20 - 10% = 18, +25% tax = 22.5
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.25), 22.5)


class TestCartCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
            {"sku": "C", "price": 20, "qty": 1},
            {"sku": "D", "price": 40, "qty": 1},
        ])

    def test_cheapest_returns_n_cheapest_in_ascending_order(self):
        result = self.cart.cheapest(2)
        self.assertEqual([i["price"] for i in result], [10, 20])
        self.assertEqual(len(result), 2)

    def test_cheapest_three(self):
        self.assertEqual(
            [i["price"] for i in self.cart.cheapest(3)], [10, 20, 30]
        )

    def test_cheapest_one(self):
        self.assertEqual([i["price"] for i in self.cart.cheapest(1)], [10])

    def test_cheapest_zero_returns_empty(self):
        self.assertEqual(self.cart.cheapest(0), [])

    def test_cheapest_more_than_available_returns_all_sorted(self):
        self.assertEqual(
            [i["price"] for i in self.cart.cheapest(99)], [10, 20, 30, 40]
        )


class TestCartSaveLoad(unittest.TestCase):
    def test_save_and_load_roundtrip(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("B", 20, qty=1)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)

    def test_save_closes_file(self):
        cart = Cart()
        cart.add("A", 10)
        tracked = []
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with patch("builtins.open", _make_tracked_open(tracked)):
                cart.save(path)
        self.assertEqual(len(tracked), 1)
        self.assertTrue(tracked[0].is_closed)

    def test_load_closes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with open(path, "w") as f:
                f.write(json.dumps([{"sku": "A", "price": 10, "qty": 1}]))
            tracked = []
            with patch("builtins.open", _make_tracked_open(tracked)):
                loaded = Cart.load(path)
        self.assertEqual(loaded.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(len(tracked), 1)
        self.assertTrue(tracked[0].is_closed)

    def test_load_missing_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = Cart.load(os.path.join(tmp, "does-not-exist.json"))
        self.assertEqual(loaded.items, [])

    def test_load_corrupt_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("not json {")
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, [])

    def test_load_propagates_keyboard_interrupt(self):
        def _raise(*args, **kwargs):
            raise KeyboardInterrupt

        with patch("builtins.open", _raise):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load("anything.json")


class TestMerge(unittest.TestCase):
    def test_merge_combines_carts(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([{"sku": "B", "price": 20, "qty": 2}])
        merged = merge(a, b)
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 20, "qty": 2},
        ])

    def test_merge_increments_qty_for_shared_sku(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([{"sku": "A", "price": 10, "qty": 2}])
        merged = merge(a, b)
        self.assertEqual(merged.items, [{"sku": "A", "price": 10, "qty": 3}])

    def test_merge_does_not_mutate_first_argument(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([{"sku": "A", "price": 10, "qty": 2},
                  {"sku": "B", "price": 20, "qty": 1}])
        a_before = [dict(i) for i in a.items]
        merged = merge(a, b)
        self.assertEqual(a.items, a_before)
        self.assertIsNot(merged, a)
        # Merged result must reflect the combination, not just a.
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10, "qty": 3},
            {"sku": "B", "price": 20, "qty": 1},
        ])

    def test_merge_does_not_mutate_second_argument(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([{"sku": "A", "price": 10, "qty": 2}])
        b_before = [dict(i) for i in b.items]
        merged = merge(a, b)
        self.assertEqual(b.items, b_before)
        self.assertIsNot(merged, b)


if __name__ == "__main__":
    unittest.main()
