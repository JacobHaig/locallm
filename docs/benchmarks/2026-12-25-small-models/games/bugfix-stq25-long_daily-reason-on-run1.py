import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    """A shopping cart: a list of {"sku", "price", "qty"} item dicts."""

    def __init__(self, items=None):
        # Fix 1: no shared mutable default, and never alias the caller's list.
        self.items = [] if items is None else list(items)

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty  # Fix 2: increment, don't overwrite.
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Fix 3: build a new list instead of mutating while iterating.
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        # Fix 4: weight by qty, discount as a percentage, add tax on top.
        subtotal = sum(item["price"] * item["qty"] for item in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        # Fix 5: ascending price, take exactly n items.
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:  # Fix 6: close the file.
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path) as f:  # Fix 7: close the file...
                data = json.load(f)
        except (OSError, ValueError):  # ...and never swallow Ctrl-C.
            return cls()
        if not isinstance(data, list):
            return cls()
        return cls(data)


def merge(a, b):
    # Fix 8: return a brand new cart that shares nothing with a or b.
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# --------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------


class RecordingFile:
    """File stand-in that records writes and whether it was closed."""

    def __init__(self, content=""):
        self.content = content
        self.written = []
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    def write(self, data):
        self.written.append(data)

    def read(self):
        return self.content

    def close(self):
        self.closed = True


def _open_returning(fake):
    return mock.patch("builtins.open", side_effect=lambda *a, **k: fake)


class TestCartConstruction(unittest.TestCase):
    # Bug 1
    def test_default_items_are_not_shared_between_carts(self):
        a = Cart()
        b = Cart()
        a.add("sku-a", 1.0)
        self.assertEqual(a.items, [{"sku": "sku-a", "price": 1.0, "qty": 1}])
        self.assertEqual(b.items, [])

    def test_init_does_not_alias_the_callers_list(self):
        source = [{"sku": "a", "price": 1.0, "qty": 1}]
        cart = Cart(source)
        source.append({"sku": "b", "price": 2.0, "qty": 1})
        self.assertEqual([i["sku"] for i in cart.items], ["a"])


class TestAdd(unittest.TestCase):
    # Bug 2
    def test_add_existing_sku_increments_quantity(self):
        cart = Cart()
        cart.add("x", 2.50, 2)
        cart.add("x", 2.50, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_add_uses_default_qty_of_one(self):
        cart = Cart()
        cart.add("x", 1.0)
        cart.add("x", 99.0)
        self.assertEqual(cart.items[0]["qty"], 2)
        self.assertEqual(cart.items[0]["price"], 1.0, "price of a known sku is kept")

    def test_add_new_sku_appends(self):
        cart = Cart()
        cart.add("a", 1.0, 1)
        cart.add("b", 2.0, 4)
        self.assertEqual([i["sku"] for i in cart.items], ["a", "b"])
        self.assertEqual(cart.items[1]["qty"], 4)


class TestRemove(unittest.TestCase):
    # Bug 3
    def test_remove_removes_every_matching_item(self):
        cart = Cart([
            {"sku": "a", "price": 1.0, "qty": 1},
            {"sku": "b", "price": 2.0, "qty": 1},
            {"sku": "a", "price": 1.0, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual([i["sku"] for i in cart.items], ["b"])

    def test_remove_first_of_two_matches_removes_both(self):
        cart = Cart([
            {"sku": "a", "price": 1.0, "qty": 1},
            {"sku": "a", "price": 1.0, "qty": 1},
            {"sku": "c", "price": 3.0, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual([i["sku"] for i in cart.items], ["c"])

    def test_remove_unknown_sku_is_a_noop(self):
        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        cart.remove("zzz")
        self.assertEqual([i["sku"] for i in cart.items], ["a"])


class TestTotal(unittest.TestCase):
    def setUp(self):
        self.cart = Cart([
            {"sku": "a", "price": 10.0, "qty": 2},
            {"sku": "b", "price": 5.0, "qty": 1},
        ])

    # Bug 4
    def test_subtotal_weights_prices_by_quantity(self):
        self.assertEqual(self.cart.total(discount_percent=0, tax_rate=0), 25.0)

    def test_discount_is_a_percentage_of_the_subtotal(self):
        self.assertEqual(self.cart.total(discount_percent=10, tax_rate=0), 22.5)

    def test_tax_is_applied_to_the_discounted_subtotal(self):
        self.assertEqual(self.cart.total(discount_percent=10, tax_rate=0.2), 27.0)

    def test_default_tax_rate_is_twenty_percent(self):
        self.assertEqual(self.cart.total(), 30.0)

    def test_no_discount_no_tax_returns_the_subtotal(self):
        cart = Cart([{"sku": "a", "price": 7.5, "qty": 2}])
        self.assertEqual(cart.total(0, 0), 15.0)

    def test_total_is_rounded_to_two_decimals(self):
        cart = Cart([{"sku": "a", "price": 3.33, "qty": 3}])
        self.assertEqual(cart.total(0, 0.2), 11.99)

    def test_empty_cart_totals_zero(self):
        self.assertEqual(Cart().total(50, 0.5), 0)


class TestCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart([
            {"sku": "a", "price": 5.0, "qty": 1},
            {"sku": "b", "price": 1.0, "qty": 1},
            {"sku": "c", "price": 3.0, "qty": 1},
        ])

    # Bug 5
    def test_cheapest_returns_n_cheapest_items_ascending(self):
        got = self.cart.cheapest(2)
        self.assertEqual([i["sku"] for i in got], ["b", "c"])

    def test_cheapest_returns_exactly_n_items(self):
        self.assertEqual(len(self.cart.cheapest(3)), 3)
        self.assertEqual([i["sku"] for i in self.cart.cheapest(3)], ["b", "c", "a"])

    def test_cheapest_caps_at_cart_size(self):
        self.assertEqual(len(self.cart.cheapest(10)), 3)

    def test_cheapest_zero_returns_empty(self):
        self.assertEqual(self.cart.cheapest(0), [])

    def test_cheapest_does_not_reorder_the_cart(self):
        self.cart.cheapest(3)
        self.assertEqual([i["sku"] for i in self.cart.items], ["a", "b", "c"])


class TestSaveLoad(unittest.TestCase):
    # Bug 6
    def test_save_closes_the_file_and_writes_json(self):
        fake = RecordingFile()
        items = [{"sku": "a", "price": 1.0, "qty": 2}]
        with _open_returning(fake):
            Cart(items).save("out.json")
        self.assertTrue(fake.closed, "save() must close the file it opens")
        self.assertEqual(json.loads("".join(fake.written)), items)

    # Bug 6 / 7
    def test_save_then_load_round_trip(self):
        cart = Cart([{"sku": "a", "price": 1.25, "qty": 2},
                     {"sku": "b", "price": 3.0, "qty": 1}])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)
        self.assertEqual(loaded.total(0, 0), 5.5)

    # Bug 7
    def test_load_closes_the_file(self):
        fake = RecordingFile("[]")
        with _open_returning(fake):
            cart = Cart.load("in.json")
        self.assertTrue(fake.closed, "load() must close the file it opens")
        self.assertEqual(cart.items, [])

    def test_load_missing_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            cart = Cart.load(os.path.join(tmp, "nope.json"))
        self.assertEqual(cart.items, [])

    def test_load_invalid_json_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("{ not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_non_list_json_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "obj.json")
            with open(path, "w") as f:
                f.write('{"items": []}')
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_keyboard_interrupt(self):
        fake = RecordingFile("[]")
        with _open_returning(fake):
            with mock.patch("json.load", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    Cart.load("in.json")

    def test_load_does_not_swallow_system_exit(self):
        fake = RecordingFile("[]")
        with _open_returning(fake):
            with mock.patch("json.load", side_effect=SystemExit):
                with self.assertRaises(SystemExit):
                    Cart.load("in.json")


class TestMerge(unittest.TestCase):
    # Bug 8
    def test_merge_returns_a_new_cart_and_leaves_operators_untouched(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        b = Cart([{"sku": "b", "price": 2.0, "qty": 2}])
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual([i["sku"] for i in a.items], ["a"])
        self.assertEqual([i["sku"] for i in b.items], ["b"])
        self.assertEqual({i["sku"]: i["qty"] for i in merged.items}, {"a": 1, "b": 2})

    def test_merge_does_not_share_item_dicts_or_list_with_a(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        merged = merge(a, Cart())
        merged.items.append({"sku": "z", "price": 0.0, "qty": 1})
        merged.items[0]["qty"] = 99
        self.assertEqual(len(a.items), 1)
        self.assertEqual(a.items[0]["qty"], 1)

    def test_merge_sums_quantities_for_a_shared_sku(self):
        a = Cart([{"sku": "a", "price": 1.5, "qty": 2}])
        b = Cart([{"sku": "a", "price": 99.0, "qty": 3}])
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 5)
        self.assertEqual(merged.items[0]["price"], 1.5, "existing price is kept")

    def test_merge_with_empty_cart_is_an_empty_copy(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        merged = merge(a, Cart())
        self.assertEqual(merged.items, a.items)
        self.assertIsNot(merged, a)


if __name__ == "__main__":
    unittest.main()
