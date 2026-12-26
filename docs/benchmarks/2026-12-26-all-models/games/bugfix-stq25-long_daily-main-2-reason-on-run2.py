import builtins
import copy
import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    """A simple shopping cart of line items keyed by SKU."""

    def __init__(self, items=None):
        # BUG 1: mutable default argument is shared by every instance.
        self.items = list(items) if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                # BUG 2: must accumulate quantity, not replace it.
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # BUG 3: iterate over a copy; mutating the list during iteration skips entries.
        for item in list(self.items):
            if item["sku"] == sku:
                self.items.remove(item)
                return

    def total(self, discount_percent=0, tax_rate=0.2):
        # BUG 4: quantity was ignored in the subtotal.
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        # BUG 5: discount is a percentage of the subtotal, not an absolute amount.
        discounted = subtotal * (1 - discount_percent / 100)
        # BUG 6: the total includes the tax instead of being just the tax.
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        # BUG 7: ascending order (cheapest first); BUG 8: return n items, not n-1.
        if n <= 0:
            return []
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        # BUG 9: use a context manager so the file is always flushed and closed.
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        # BUG 10: no bare except (that hides KeyboardInterrupt/SystemExit and bugs),
        # the file handle is closed, and non-list payloads are rejected.
        try:
            with open(path, "r", encoding="utf-8") as f:
                items = json.load(f)
        except (OSError, ValueError):
            return cls()
        if not isinstance(items, list):
            return cls()
        return cls(items)


def merge(a, b):
    # BUG 11: never alias the first cart; build a new one with copied items.
    merged = Cart(copy.deepcopy(a.items))
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# ---------------------------------------------------------------------------
# Tests -- each one fails against the buggy implementation above.
# ---------------------------------------------------------------------------


class _TrackingFile:
    """Proxy around a real file object that records whether it was closed."""

    def __init__(self, inner):
        self._inner = inner
        self.closed = False

    def write(self, data):
        return self._inner.write(data)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def close(self):
        self.closed = True
        return self._inner.close()


class CartTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.path = os.path.join(self.tmpdir.name, "cart.json")

    # --- bug 1: mutable default argument -----------------------------------
    def test_default_items_are_not_shared_between_instances(self):
        c1, c2 = Cart(), Cart()
        c1.add("sku-1", 10.0)
        self.assertEqual(c1.items, [{"sku": "sku-1", "price": 10.0, "qty": 1}])
        self.assertEqual(c2.items, [])
        self.assertEqual(c2.total(), 0.0)

    def test_supplied_items_list_is_copied(self):
        items = [{"sku": "a", "price": 1.0, "qty": 1}]
        cart = Cart(items)
        items.append({"sku": "b", "price": 2.0, "qty": 1})
        self.assertEqual([i["sku"] for i in cart.items], ["a"])

    # --- bug 2: add() must accumulate quantity ------------------------------
    def test_add_increments_quantity_of_existing_sku(self):
        cart = Cart()
        cart.add("sku-1", 10.0, 2)
        cart.add("sku-1", 10.0, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)
        self.assertEqual(cart.items[0]["price"], 10.0)

    def test_add_default_qty_is_one(self):
        cart = Cart()
        cart.add("a", 1.0)
        cart.add("a", 1.0)
        self.assertEqual(cart.items[0]["qty"], 2)

    # --- bug 3: remove() must not skip entries ------------------------------
    def test_remove_removes_only_the_first_match(self):
        items = [{"sku": "a", "price": 1.0, "qty": 1} for _ in range(3)]
        items.append({"sku": "b", "price": 2.0, "qty": 1})
        cart = Cart(items)
        cart.remove("a")
        self.assertEqual([i["sku"] for i in cart.items], ["a", "a", "b"])

    def test_remove_missing_sku_is_a_noop(self):
        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        cart.remove("zzz")
        self.assertEqual([i["sku"] for i in cart.items], ["a"])

    # --- bugs 4, 5, 6: total() ---------------------------------------------
    def test_total_uses_quantities(self):
        cart = Cart()
        cart.add("a", 100.0, 2)  # 200
        cart.add("b", 50.0, 1)   # 50 -> subtotal 250
        self.assertEqual(cart.total(0, 0), 250.0)

    def test_total_applies_discount_as_a_percentage(self):
        cart = Cart()
        cart.add("a", 100.0, 2)
        cart.add("b", 50.0, 1)   # subtotal 250
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 225.0)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 270.0)

    def test_total_includes_tax(self):
        cart = Cart()
        cart.add("a", 50.0, 2)   # subtotal 100
        self.assertEqual(cart.total(), 120.0)
        self.assertEqual(Cart().total(), 0.0)

    # --- bugs 7, 8: cheapest() ----------------------------------------------
    def test_cheapest_returns_n_cheapest_items_ascending(self):
        cart = Cart([
            {"sku": "mid", "price": 3.0, "qty": 1},
            {"sku": "low", "price": 1.0, "qty": 1},
            {"sku": "high", "price": 5.0, "qty": 1},
        ])
        self.assertEqual([i["sku"] for i in cart.cheapest(2)], ["low", "mid"])
        self.assertEqual([i["sku"] for i in cart.cheapest(3)], ["low", "mid", "high"])

    def test_cheapest_with_non_positive_n_returns_empty(self):
        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        self.assertEqual(cart.cheapest(0), [])
        self.assertEqual(cart.cheapest(-1), [])

    # --- bug 9: save() must close/flush its file ----------------------------
    def test_save_closes_the_file_handle(self):
        tracked = []
        real_open = builtins.open

        def fake_open(file, mode="r", *args, **kwargs):
            t = _TrackingFile(real_open(file, mode, *args, **kwargs))
            tracked.append(t)
            return t

        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        with mock.patch("builtins.open", fake_open):
            cart.save(self.path)

        self.assertEqual(len(tracked), 1)
        self.assertTrue(tracked[0].closed, "Cart.save() leaked an open file handle")
        with real_open(self.path, encoding="utf-8") as f:
            self.assertEqual(json.load(f), [{"sku": "a", "price": 1.0, "qty": 1}])

    # --- bug 10: load() -----------------------------------------------------
    def test_save_and_load_roundtrip(self):
        cart = Cart()
        cart.add("a", 1.5, 2)
        cart.add("b", 2.0, 1)
        cart.save(self.path)
        loaded = Cart.load(self.path)
        self.assertEqual(loaded.items, cart.items)
        self.assertEqual(loaded.total(0, 0), 5.0)

    def test_load_returns_empty_cart_for_missing_or_invalid_file(self):
        self.assertEqual(Cart.load(self.path).items, [])  # missing file -> OSError
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{not json")
        self.assertEqual(Cart.load(self.path).items, [])  # bad JSON -> ValueError

    def test_load_rejects_non_list_payloads(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"sku": "a"}, f)
        self.assertEqual(Cart.load(self.path).items, [])

    def test_load_does_not_swallow_unexpected_errors(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump([], f)
        with mock.patch.object(json, "load", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load(self.path)

    # --- bug 11: merge() ----------------------------------------------------
    def test_merge_does_not_mutate_its_arguments(self):
        a = Cart()
        a.add("x", 1.0, 1)
        b = Cart()
        b.add("y", 2.0, 1)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertEqual([i["sku"] for i in a.items], ["x"])
        self.assertEqual([i["sku"] for i in b.items], ["y"])
        self.assertEqual(sorted(i["sku"] for i in merged.items), ["x", "y"])

    def test_merge_copies_line_items(self):
        a = Cart([{"sku": "x", "price": 1.0, "qty": 1}])
        merged = merge(a, Cart())
        merged.items[0]["qty"] = 99
        self.assertEqual(a.items[0]["qty"], 1)

    def test_merge_combines_shared_skus(self):
        a = Cart()
        a.add("x", 1.0, 2)
        b = Cart()
        b.add("x", 1.0, 3)
        b.add("y", 4.0, 1)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 2)
        by_sku = {i["sku"]: i["qty"] for i in merged.items}
        self.assertEqual(by_sku, {"x": 5, "y": 1})
        self.assertEqual(merged.total(0, 0), 9.0)


if __name__ == "__main__":
    unittest.main()
