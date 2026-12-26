import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    """A shopping cart holding a list of {"sku", "price", "qty"} line items."""

    def __init__(self, items=None):
        # BUGFIX 1: no mutable default argument, and never alias the caller's
        # list -- each Cart must own its own items.
        self.items = [] if items is None else [dict(item) for item in items]

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] = qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # BUGFIX 2: build a fresh list instead of mutating while iterating.
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        # BUGFIX 3: weight every line by its quantity.
        subtotal = sum(item["price"] * item["qty"] for item in self.items)
        # BUGFIX 4: the discount is a percentage *of* the subtotal.
        discounted = subtotal * (1 - discount_percent / 100.0)
        # BUGFIX 5: return the tax-inclusive total, not just the tax.
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        # BUGFIX 6: ascending order, and keep the first n items (not n - 1).
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        # BUGFIX 7: use a context manager so the file is always closed.
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        # BUGFIX 8: only catch errors that really mean "no cart here", and
        # close the file on both the success and failure paths.
        try:
            with open(path, encoding="utf-8") as f:
                return cls(json.load(f))
        except (OSError, ValueError):
            return cls()


def merge(a, b):
    # BUGFIX 9: work on a copy; merge() must not mutate cart `a`.
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# --------------------------------------------------------------------------- #
# Tests
# --------------------------------------------------------------------------- #

class _FakeFile:
    """File stand-in that records whether it was closed and what was written."""

    def __init__(self, content=""):
        self.content = content
        self.closed = False
        self.chunks = []

    def read(self):
        return self.content

    def write(self, data):
        self.chunks.append(data)

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


class TestCartState(unittest.TestCase):
    def test_default_items_are_not_shared_between_instances(self):
        # Catches bug 1 (shared mutable default).
        a, b = Cart(), Cart()
        a.add("sku-1", 1.0)
        self.assertEqual(a.items, [{"sku": "sku-1", "price": 1.0, "qty": 1}])
        self.assertEqual(b.items, [])
        self.assertEqual(b.total(tax_rate=0), 0)

    def test_cart_does_not_alias_the_supplied_list(self):
        # Also bug 1: caller's list must not be mutated through the Cart.
        source = [{"sku": "sku-1", "price": 1.0, "qty": 1}]
        cart = Cart(source)
        cart.add("sku-2", 2.0)
        self.assertEqual([item["sku"] for item in source], ["sku-1"])

    def test_remove_removes_every_matching_item(self):
        # Catches bug 2 (removal while iterating skips later items).
        cart = Cart([
            {"sku": "a", "price": 1.0, "qty": 1},
            {"sku": "a", "price": 1.0, "qty": 2},   # duplicated sku
            {"sku": "b", "price": 2.0, "qty": 1},
            {"sku": "c", "price": 3.0, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual([item["sku"] for item in cart.items], ["b", "c"])

    def test_remove_missing_sku_is_a_no_op(self):
        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        cart.remove("zzz")
        self.assertEqual(len(cart.items), 1)


class TestCartTotal(unittest.TestCase):
    def test_total_multiplies_price_by_quantity(self):
        # Catches bug 3.
        cart = Cart([
            {"sku": "a", "price": 10.0, "qty": 3},
            {"sku": "b", "price": 5.0, "qty": 2},
        ])
        self.assertEqual(cart.total(tax_rate=0), 40.0)

    def test_total_applies_discount_as_percentage_of_subtotal(self):
        # Catches bug 4.
        cart = Cart([{"sku": "a", "price": 100.0, "qty": 1}])
        self.assertEqual(cart.total(discount_percent=25, tax_rate=0), 75.0)

    def test_total_includes_tax_in_the_returned_amount(self):
        # Catches bug 5.
        cart = Cart([{"sku": "a", "price": 100.0, "qty": 1}])
        self.assertEqual(cart.total(tax_rate=0.1), 110.0)

    def test_total_combines_discount_and_tax(self):
        cart = Cart([{"sku": "a", "price": 50.0, "qty": 2}])  # subtotal 100
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 108.0)

    def test_total_of_empty_cart_is_zero(self):
        self.assertEqual(Cart().total(), 0.0)


class TestCartCheapest(unittest.TestCase):
    def test_cheapest_returns_the_n_least_expensive_items(self):
        # Catches bug 6 (wrong order and off-by-one slice).
        cart = Cart([
            {"sku": "a", "price": 30.0, "qty": 1},
            {"sku": "b", "price": 10.0, "qty": 1},
            {"sku": "c", "price": 20.0, "qty": 1},
            {"sku": "d", "price": 5.0, "qty": 1},
        ])
        self.assertEqual([item["sku"] for item in cart.cheapest(2)], ["d", "b"])

    def test_cheapest_returns_all_items_when_n_is_too_large(self):
        cart = Cart([
            {"sku": "a", "price": 3.0, "qty": 1},
            {"sku": "b", "price": 1.0, "qty": 1},
        ])
        self.assertEqual([item["price"] for item in cart.cheapest(10)], [1.0, 3.0])

    def test_cheapest_zero_returns_empty_list(self):
        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        self.assertEqual(cart.cheapest(0), [])


class TestCartPersistence(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.path = os.path.join(self.tmpdir.name, "cart.json")

    def test_save_writes_json(self):
        cart = Cart([{"sku": "a", "price": 1.5, "qty": 2}])
        cart.save(self.path)
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(json.load(f), [{"sku": "a", "price": 1.5, "qty": 2}])

    def test_save_closes_the_file(self):
        # Catches bug 7.
        fake = _FakeFile()
        with mock.patch("builtins.open", return_value=fake) as opener:
            Cart([{"sku": "a", "price": 1.0, "qty": 1}]).save(self.path)
        opener.assert_called_once()
        self.assertTrue(fake.closed)
        self.assertEqual(
            json.loads("".join(fake.chunks)), [{"sku": "a", "price": 1.0, "qty": 1}]
        )

    def test_load_round_trips_a_saved_cart(self):
        cart = Cart([{"sku": "a", "price": 2.0, "qty": 3}])
        cart.save(self.path)
        loaded = Cart.load(self.path)
        self.assertIsInstance(loaded, Cart)
        self.assertEqual(loaded.items, cart.items)

    def test_load_returns_empty_cart_for_missing_file(self):
        missing = os.path.join(self.tmpdir.name, "does-not-exist.json")
        self.assertEqual(Cart.load(missing).items, [])

    def test_load_returns_empty_cart_for_corrupt_file(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("not json at all")
        self.assertEqual(Cart.load(self.path).items, [])

    def test_load_closes_the_file(self):
        # Catches bug 8 (leaked handle).
        fake = _FakeFile('[{"sku": "a", "price": 1.0, "qty": 1}]')
        with mock.patch("builtins.open", return_value=fake):
            loaded = Cart.load(self.path)
        self.assertTrue(fake.closed)
        self.assertEqual(loaded.items, [{"sku": "a", "price": 1.0, "qty": 1}])

    def test_load_propagates_control_flow_exceptions(self):
        # Catches bug 8 (bare `except:`).
        with mock.patch("builtins.open", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load(self.path)


class TestMerge(unittest.TestCase):
    def test_merge_does_not_modify_either_input(self):
        # Catches bug 9.
        a = Cart([{"sku": "a", "price": 10.0, "qty": 1}])
        b = Cart([{"sku": "b", "price": 5.0, "qty": 2}])
        merged = merge(a, b)
        self.assertEqual([item["sku"] for item in a.items], ["a"])
        self.assertEqual([item["sku"] for item in b.items], ["b"])
        self.assertEqual(sorted(item["sku"] for item in merged.items), ["a", "b"])

    def test_merge_returns_a_new_cart_of_copied_items(self):
        # Also bug 9: the result must not alias the inputs' item dicts.
        a = Cart([{"sku": "a", "price": 10.0, "qty": 1}])
        b = Cart([{"sku": "b", "price": 5.0, "qty": 1}])
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        index = [item["sku"] for item in merged.items].index("a")
        merged.items[index]["qty"] = 99
        self.assertEqual(a.items[0]["qty"], 1)

    def test_merge_combines_items_into_one_total(self):
        a = Cart([{"sku": "a", "price": 10.0, "qty": 1}])
        b = Cart([{"sku": "b", "price": 5.0, "qty": 2}])
        merged = merge(a, b)
        self.assertIsInstance(merged, Cart)
        self.assertEqual(merged.total(tax_rate=0), 20.0)

    def test_merge_with_empty_cart_returns_an_equal_copy(self):
        a = Cart([{"sku": "a", "price": 10.0, "qty": 1}])
        merged = merge(a, Cart())
        self.assertEqual(merged.items, a.items)
        self.assertIsNot(merged.items[0], a.items[0])

    def test_merge_of_two_empty_carts_is_empty(self):
        self.assertEqual(merge(Cart(), Cart()).items, [])


if __name__ == "__main__":
    unittest.main()
