import builtins
import json
import os
import tempfile
import unittest
from unittest.mock import patch


class Cart:
    def __init__(self, items=None):
        if items is None:
            self.items = []
        else:
            # Copy the list and each item dict so external mutation
            # cannot affect the cart and vice versa.
            self.items = [dict(item) for item in items]

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Build a new filtered list instead of mutating during iteration.
        self.items[:] = [item for item in self.items if item["sku"] != sku]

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
        except (OSError, ValueError):
            return cls()
        if not isinstance(data, list):
            return cls()
        return cls(data)


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class _TrackingFile:
    """Wrap a real file and record whether it was used as a context manager."""

    def __init__(self, wrapped):
        self._wrapped = wrapped
        self.used_context_manager = False
        self.exited = False

    def __enter__(self):
        self.used_context_manager = True
        return self

    def __exit__(self, exc_type, exc, tb):
        self.exited = True
        return self._wrapped.__exit__(exc_type, exc, tb)

    def __getattr__(self, name):
        return getattr(self._wrapped, name)

    @property
    def closed(self):
        return self._wrapped.closed


def _make_tracking_open(created):
    real_open = builtins.open

    def tracking_open(path, mode="r", *args, **kwargs):
        wrapped = _TrackingFile(real_open(path, mode, *args, **kwargs))
        created.append(wrapped)
        return wrapped

    return tracking_open


class TestInit(unittest.TestCase):
    def test_default_carts_do_not_share_items(self):
        a = Cart()
        b = Cart()
        a.add("A", 10)
        self.assertEqual(b.items, [])
        self.assertEqual(len(a.items), 1)

    def test_init_copies_input_list(self):
        source = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(source)
        source.append({"sku": "B", "price": 5, "qty": 1})
        self.assertEqual(len(cart.items), 1)
        cart.add("C", 1)
        self.assertEqual(len(source), 2)  # cart mutation did not affect source

    def test_init_copies_input_item_dicts(self):
        source = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(source)
        source[0]["qty"] = 99
        self.assertEqual(cart.items[0]["qty"], 1)
        cart.items[0]["qty"] = 42
        self.assertEqual(source[0]["qty"], 99)

    def test_init_preserves_given_items(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 2}])
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])


class TestAdd(unittest.TestCase):
    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])

    def test_add_existing_accumulates_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=1)
        cart.add("A", 10, qty=2)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 3)

    def test_add_existing_multiple_times(self):
        cart = Cart()
        cart.add("A", 10, qty=1)
        cart.add("A", 10, qty=1)
        cart.add("A", 10, qty=5)
        self.assertEqual(cart.items[0]["qty"], 7)

    def test_add_distinct_skus(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20, qty=2)
        self.assertEqual(len(cart.items), 2)


class TestRemove(unittest.TestCase):
    def test_remove_existing(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B"])

    def test_remove_missing_is_noop(self):
        cart = Cart()
        cart.add("A", 10)
        cart.remove("ZZZ")
        self.assertEqual(len(cart.items), 1)

    def test_remove_all_duplicate_skus(self):
        # Iterating while removing skips the second consecutive duplicate.
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B"])

    def test_remove_first_item_keeps_rest(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.add("C", 30)
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B", "C"])


class TestTotal(unittest.TestCase):
    def test_total_uses_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=3)
        self.assertEqual(cart.total(tax_rate=0), 30.0)

    def test_total_no_discount_no_tax(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("B", 5, qty=1)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 25.0)

    def test_total_discount_is_percent_of_subtotal(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_tax_is_added(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_total_combined_qty_discount_and_tax(self):
        cart = Cart()
        cart.add("A", 10, qty=2)  # 20
        cart.add("B", 5, qty=1)   # 5 -> subtotal 25
        # 20% discount -> 20, 10% tax -> 22.0
        self.assertEqual(cart.total(discount_percent=20, tax_rate=0.1), 22.0)

    def test_total_empty_cart(self):
        self.assertEqual(Cart().total(), 0.0)


class TestCheapest(unittest.TestCase):
    def _cart(self):
        cart = Cart()
        cart.add("EXP", 30)
        cart.add("CHEAP", 10)
        cart.add("MID", 20)
        return cart

    def test_cheapest_returns_lowest_first(self):
        result = self._cart().cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["CHEAP", "MID"])

    def test_cheapest_returns_exactly_n(self):
        self.assertEqual(len(self._cart().cheapest(1)), 1)
        self.assertEqual(len(self._cart().cheapest(2)), 2)
        self.assertEqual(len(self._cart().cheapest(3)), 3)

    def test_cheapest_all_sorted_ascending(self):
        result = self._cart().cheapest(3)
        self.assertEqual([i["price"] for i in result], [10, 20, 30])

    def test_cheapest_zero_returns_empty(self):
        self.assertEqual(self._cart().cheapest(0), [])

    def test_cheapest_n_larger_than_cart_returns_all(self):
        self.assertEqual(len(self._cart().cheapest(10)), 3)


class TestSaveLoad(unittest.TestCase):
    def test_save_load_roundtrip(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("B", 20, qty=1)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = Cart.load(os.path.join(tmp, "does-not-exist.json"))
        self.assertEqual(loaded.items, [])

    def test_load_corrupt_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("not json {")
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, [])

    def test_load_non_list_json_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "dict.json")
            with open(path, "w") as f:
                json.dump({"sku": "A"}, f)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, [])

    def test_save_closes_file(self):
        cart = Cart()
        cart.add("A", 10)
        created = []
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with patch("builtins.open", _make_tracking_open(created)):
                cart.save(path)
        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].used_context_manager)
        self.assertTrue(created[0].exited)
        self.assertTrue(created[0].closed)

    def test_load_closes_file(self):
        cart = Cart()
        cart.add("A", 10)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            created = []
            with patch("builtins.open", _make_tracking_open(created)):
                loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)
        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].used_context_manager)
        self.assertTrue(created[0].exited)
        self.assertTrue(created[0].closed)

    def test_load_does_not_swallow_unexpected_exceptions(self):
        # A bare `except:` would return an empty cart for e.g. TypeError.
        with patch("builtins.open", side_effect=TypeError("boom")):
            with self.assertRaises(TypeError):
                Cart.load("whatever.json")


class TestMerge(unittest.TestCase):
    def test_merge_combines_items(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("B", 20, qty=2)
        merged = merge(a, b)
        self.assertEqual(
            {i["sku"]: i["qty"] for i in merged.items},
            {"A": 1, "B": 2},
        )

    def test_merge_accumulates_same_sku(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 3)

    def test_merge_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        b.add("B", 20, qty=1)
        a_before = [dict(i) for i in a.items]
        b_before = [dict(i) for i in b.items]
        merged = merge(a, b)
        self.assertEqual(a.items, a_before)
        self.assertEqual(b.items, b_before)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)

    def test_merge_result_is_independent(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("B", 20, qty=1)
        merged = merge(a, b)
        merged.add("A", 10, qty=10)
        merged.add("C", 5)
        self.assertEqual(a.items[0]["qty"], 1)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(b.items), 1)

    def test_merge_with_empty_carts(self):
        self.assertEqual(merge(Cart(), Cart()).items, [])
        a = Cart()
        a.add("A", 10)
        self.assertEqual(merge(a, Cart()).items, a.items)


if __name__ == "__main__":
    unittest.main()
