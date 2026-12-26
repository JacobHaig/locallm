"""Shopping cart module (bug-fixed) plus unit tests that catch each bug."""

import json


class Cart:
    def __init__(self, items=None):
        # Bug 1: never share a mutable default between instances.
        self.items = list(items) if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                # Bug 2: accumulate the quantity instead of overwriting it.
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Bug 3 (originally bug 3 in list): do not mutate the list while
        # iterating over it -- that skips elements after a removal.
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        # Bug 5: quantity must be taken into account.
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        # Bug 3: percentage discount, not a raw subtraction.
        discounted = subtotal * (1 - discount_percent / 100)
        # Bug 4: the total is the discounted subtotal plus tax.
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        # Bug 6: ascending order and a full slice of n items.
        if n <= 0:
            return []
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        # Bug 7: use a context manager so the file is always closed.
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            # Bug 9: the handle is closed via `with`.
            with open(path, "r", encoding="utf-8") as f:
                items = json.load(f)
        # Bug 8: only catch the errors that really mean "no cart here".
        except (OSError, ValueError):
            return cls()
        # Bug 10: `items` must be a list of dicts, otherwise reject the file.
        if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
            return cls()
        return cls(items)


def merge(a, b):
    # Bug 11: work on an independent copy of `a` so neither input is mutated.
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# --------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------

import builtins
import os
import tempfile
import unittest
from unittest import mock


class _FakeFile:
    """Minimal file stand-in used to assert that handles are closed."""

    def __init__(self, contents=""):
        self.contents = contents
        self.written = []
        self.closed = False

    def read(self, *args):
        return self.contents

    def write(self, data):
        self.written.append(data)

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.close()
        return False


class CartTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def _path(self, name="cart.json"):
        return os.path.join(self._tmp.name, name)

    # Bug 1: shared mutable default / aliasing of the caller's list
    def test_default_item_list_is_not_shared_between_instances(self):
        a, b = Cart(), Cart()
        a.add("sku-1", 10.0)
        self.assertEqual(a.items, [{"sku": "sku-1", "price": 10.0, "qty": 1}])
        self.assertEqual(b.items, [])
        self.assertIsNot(a.items, b.items)

    def test_items_argument_is_copied_not_aliased(self):
        source = [{"sku": "a", "price": 1.0, "qty": 1}]
        cart = Cart(source)
        cart.add("a", 1.0, 2)
        self.assertEqual(source, [{"sku": "a", "price": 1.0, "qty": 1}])

    # Bug 2: add() must accumulate quantity
    def test_add_increments_quantity_of_existing_sku(self):
        cart = Cart()
        cart.add("a", 5.0, 1)
        cart.add("a", 5.0, 3)
        self.assertEqual(cart.items, [{"sku": "a", "price": 5.0, "qty": 4}])

    def test_add_new_sku_appends(self):
        cart = Cart()
        cart.add("a", 5.0)
        cart.add("b", 7.0, 2)
        self.assertEqual(cart.items, [
            {"sku": "a", "price": 5.0, "qty": 1},
            {"sku": "b", "price": 7.0, "qty": 2},
        ])

    # Bug 3: remove() while iterating skips elements
    def test_remove_removes_every_matching_item(self):
        cart = Cart([
            {"sku": "a", "price": 1.0, "qty": 1},
            {"sku": "b", "price": 2.0, "qty": 1},
            {"sku": "a", "price": 3.0, "qty": 1},
            {"sku": "a", "price": 4.0, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual([i["sku"] for i in cart.items], ["b"])

    def test_remove_missing_sku_is_a_no_op(self):
        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        cart.remove("nope")
        self.assertEqual(cart.items, [{"sku": "a", "price": 1.0, "qty": 1}])

    # Bugs 3, 4 and 5: total()
    def test_total_applies_discount_percentage(self):
        cart = Cart([{"sku": "a", "price": 100.0, "qty": 1}])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.0), 90.0)

    def test_total_includes_subtotal_not_only_tax(self):
        cart = Cart([{"sku": "a", "price": 100.0, "qty": 1}])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 108.0)

    def test_total_accounts_for_quantity(self):
        cart = Cart()
        cart.add("a", 10.0, 3)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.0), 30.0)

    def test_total_defaults(self):
        cart = Cart([{"sku": "a", "price": 50.0, "qty": 2}])
        self.assertEqual(cart.total(), 120.0)  # 100 + 20% tax

    def test_total_of_empty_cart(self):
        self.assertEqual(Cart().total(), 0.0)

    # Bug 6: cheapest()
    def test_cheapest_returns_n_cheapest_items(self):
        cart = Cart([
            {"sku": "a", "price": 5.0, "qty": 1},
            {"sku": "b", "price": 1.0, "qty": 1},
            {"sku": "c", "price": 3.0, "qty": 1},
        ])
        self.assertEqual([i["sku"] for i in cart.cheapest(2)], ["b", "c"])

    def test_cheapest_can_return_all_items(self):
        cart = Cart([
            {"sku": "a", "price": 5.0, "qty": 1},
            {"sku": "b", "price": 1.0, "qty": 1},
        ])
        self.assertEqual(len(cart.cheapest(2)), 2)

    def test_cheapest_with_non_positive_n(self):
        cart = Cart([{"sku": "a", "price": 5.0, "qty": 1}])
        self.assertEqual(cart.cheapest(0), [])
        self.assertEqual(cart.cheapest(-1), [])

    # Bug 7: save() must close its file and write valid JSON
    def test_save_writes_readable_json(self):
        path = self._path()
        cart = Cart()
        cart.add("a", 1.5, 2)
        cart.save(path)
        with open(path, "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f), [{"sku": "a", "price": 1.5, "qty": 2}])

    def test_save_closes_the_file_handle(self):
        fake = _FakeFile()
        with mock.patch("builtins.open", return_value=fake):
            Cart([{"sku": "a", "price": 1.0, "qty": 1}]).save(self._path())
        self.assertTrue(fake.closed)
        self.assertEqual(
            "".join(fake.written), json.dumps([{"sku": "a", "price": 1.0, "qty": 1}]
        ))

    # Bugs 8, 9, 10: load()
    def test_load_round_trips_a_saved_cart(self):
        path = self._path()
        cart = Cart()
        cart.add("a", 2.0, 2)
        cart.save(path)
        loaded = Cart.load(path)
        self.assertIsInstance(loaded, Cart)
        self.assertEqual(loaded.items, cart.items)

    def test_load_returns_empty_cart_for_invalid_json(self):
        path = self._path()
        with open(path, "w", encoding="utf-8") as f:
            f.write("{not json")
        self.assertEqual(Cart.load(path).items, [])

    def test_load_returns_empty_cart_for_missing_file(self):
        self.assertEqual(Cart.load(self._path("missing.json")).items, [])

    def test_load_rejects_non_list_payload(self):
        path = self._path()
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"sku": "a", "price": 1.0, "qty": 1}, f)
        self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_control_flow_exceptions(self):
        with mock.patch("builtins.open", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load(self._path())

    def test_load_closes_the_file_handle(self):
        fake = _FakeFile(json.dumps([{"sku": "a", "price": 1.0, "qty": 2}]))
        with mock.patch("builtins.open", return_value=fake):
            cart = Cart.load(self._path())
        self.assertTrue(fake.closed)
        self.assertEqual(cart.items, [{"sku": "a", "price": 1.0, "qty": 2}])

    # Bug 11: merge() aliasing
    def test_merge_leaves_both_inputs_untouched(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        b = Cart([{"sku": "b", "price": 2.0, "qty": 2}])
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertEqual([i["sku"] for i in merged.items], ["a", "b"])
        self.assertEqual(a.items, [{"sku": "a", "price": 1.0, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "b", "price": 2.0, "qty": 2}])

    def test_merge_combines_quantities_for_shared_sku(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        b = Cart([{"sku": "a", "price": 9.0, "qty": 3}])
        self.assertEqual(merge(a, b).items, [{"sku": "a", "price": 1.0, "qty": 4}])

    def test_mutating_merged_cart_does_not_touch_source(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        merged = merge(a, Cart())
        merged.add("a", 1.0, 5)
        self.assertEqual(a.items, [{"sku": "a", "price": 1.0, "qty": 1}])


if __name__ == "__main__":
    unittest.main()
