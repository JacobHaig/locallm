"""Shopping-cart module with all bugs fixed (public interface unchanged)."""

import json


class Cart:
    def __init__(self, items=None):
        # Bug 1: never share a mutable default list between instances.
        self.items = [] if items is None else items

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                # Bug 2: accumulate the quantity instead of overwriting it.
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Bug 3: rebuild the list (no mutation while iterating).
        self.items[:] = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        # Bug 4: multiply price by qty.
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        # Bug 5: the discount is a percentage *of the subtotal*.
        discounted = subtotal - subtotal * discount_percent / 100
        # Bug 6: tax is added on top of the discounted subtotal.
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        # Bug 7: sort ascending. Bug 8: take n items, not n - 1.
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        # Bug 9: use a context manager so the file is always closed.
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        # Bug 10: catch only the expected errors, not everything.
        # Bug 11: close the handle and validate the payload.
        try:
            with open(path, "r", encoding="utf-8") as f:
                items = json.load(f)
        except (OSError, ValueError):  # JSONDecodeError is a ValueError
            return cls()
        if not isinstance(items, list):
            return cls()
        return cls(items)


def merge(a, b):
    # Bug 12: build a brand-new cart with deep-enough copies of the items.
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# ----------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------

import builtins
import os
import shutil
import tempfile
import unittest
import unittest.mock


class CartItemTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmpdir, True)

    def path(self, name):
        return os.path.join(self.tmpdir, name)

    def open_tracker(self):
        """Return (tracker_open, opened) where tracker_open records handles."""
        real_open = builtins.open
        opened = []

        def tracking_open(file, mode="r", *args, **kwargs):
            handle = real_open(file, mode, *args, **kwargs)
            opened.append(handle)
            return handle

        return tracking_open, opened

    # --- Bug 1: shared mutable default -------------------------------
    def test_carts_created_without_items_do_not_share_the_list(self):
        first = Cart()
        first.add("a", 1.0)
        second = Cart()
        self.assertEqual([], second.items, "a new Cart must start empty")
        first.add("b", 2.0)
        second.add("c", 3.0)
        self.assertEqual(["a", "b"], [i["sku"] for i in first.items])
        self.assertEqual(["c"], [i["sku"] for i in second.items])

    def test_explicit_items_are_accepted(self):
        cart = Cart([{"sku": "x", "price": 1.0, "qty": 2}])
        self.assertEqual([{"sku": "x", "price": 1.0, "qty": 2}], cart.items)

    # --- Bug 2: add() overwrote quantity ------------------------------
    def test_adding_same_sku_accumulates_quantity(self):
        cart = Cart()
        cart.add("sku", 5.0, 1)
        cart.add("sku", 5.0, 2)
        self.assertEqual(1, len(cart.items))
        self.assertEqual(3, cart.items[0]["qty"])

    def test_add_new_sku_appends_item(self):
        cart = Cart()
        cart.add("a", 1.5, 2)
        self.assertEqual([{"sku": "a", "price": 1.5, "qty": 2}], cart.items)

    # --- Bug 3: remove() while iterating ------------------------------
    def test_remove_deletes_every_matching_item(self):
        cart = Cart()
        cart.items.extend([
            {"sku": "a", "price": 1.0, "qty": 1},
            {"sku": "a", "price": 1.0, "qty": 2},
            {"sku": "b", "price": 2.0, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual(["b"], [i["sku"] for i in cart.items])

    def test_remove_unknown_sku_is_a_no_op(self):
        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        cart.remove("zzz")
        self.assertEqual(["a"], [i["sku"] for i in cart.items])

    # --- Bugs 4, 5, 6: total() ---------------------------------------
    def test_total_accounts_for_quantity(self):
        cart = Cart([{"sku": "a", "price": 10.0, "qty": 2}])
        self.assertEqual(20.0, cart.total(0, 0))

    def test_total_applies_discount_as_percentage_of_subtotal(self):
        cart = Cart([{"sku": "a", "price": 10.0, "qty": 2}])
        self.assertEqual(20.0, cart.total(0, 0))     # no discount
        self.assertEqual(10.0, cart.total(50, 0))    # 10% off of 20.0

    def test_total_adds_tax_on_top_of_the_subtotal(self):
        cart = Cart([{"sku": "a", "price": 10.0, "qty": 2}])
        self.assertEqual(24.0, cart.total(0, 0.2))   # 20.0 + 20% tax
        self.assertEqual(12.0, cart.total())        # default tax_rate=0.2

    def test_total_combines_discount_and_tax_and_rounds(self):
        cart = Cart([{"sku": "a", "price": 3.0, "qty": 3}])
        # 9.0 - 7.5% = 8.325 ; +15% tax = 9.57375 -> 9.57
        self.assertEqual(9.57, cart.total(7.5, 0.15))

    def test_total_of_empty_cart_is_zero(self):
        self.assertEqual(0, Cart().total())

    # --- Bugs 7, 8: cheapest() ---------------------------------------
    def test_cheapest_returns_the_n_cheapest_items_ascending(self):
        cart = Cart([
            {"sku": "big", "price": 30.0, "qty": 1},
            {"sku": "mid", "price": 20.0, "qty": 1},
            {"sku": "cheap", "price": 10.0, "qty": 1},
        ])
        self.assertEqual(["cheap", "mid"], [i["sku"] for i in cart.cheapest(2)])

    def test_cheapest_handles_all_and_none(self):
        cart = Cart([
            {"sku": "b", "price": 2.0, "qty": 1},
            {"sku": "a", "price": 1.0, "qty": 1},
        ])
        self.assertEqual(["a", "b"], [i["sku"] for i in cart.cheapest(2)])
        self.assertEqual([], cart.cheapest(0))

    # --- Bug 9: save() ------------------------------------------------
    def test_save_writes_json_and_closes_the_file(self):
        cart = Cart()
        cart.add("a", 1.5, 2)
        path = self.path("cart.json")

        tracking_open, opened = self.open_tracker()
        with unittest.mock.patch("builtins.open", side_effect=tracking_open):
            cart.save(path)

        self.assertTrue(opened, "save() should open the destination file")
        for handle in opened:
            self.assertTrue(handle.closed, "save() must close its file handle")

        with builtins.open(path, "r", encoding="utf-8") as f:
            self.assertEqual(cart.items, json.load(f))

    # --- Bugs 10, 11: load() ------------------------------------------
    def test_load_reads_back_a_saved_cart(self):
        cart = Cart()
        cart.add("a", 1.5, 2)
        path = self.path("cart.json")
        cart.save(path)

        loaded = Cart.load(path)
        self.assertIsInstance(loaded, Cart)
        self.assertEqual(cart.items, loaded.items)

    def test_load_missing_file_returns_empty_cart(self):
        self.assertEqual([], Cart.load(self.path("nope.json")).items)

    def test_load_invalid_json_returns_empty_cart(self):
        path = self.path("bad.json")
        with builtins.open(path, "w", encoding="utf-8") as f:
            f.write("this is not json")
        self.assertEqual([], Cart.load(path).items)

    def test_load_non_list_payload_returns_empty_cart(self):
        path = self.path("object.json")
        with builtins.open(path, "w", encoding="utf-8") as f:
            f.write('{"sku": "a"}')
        self.assertEqual([], Cart.load(path).items)

    def test_load_closes_its_file_handle(self):
        path = self.path("cart.json")
        with builtins.open(path, "w", encoding="utf-8") as f:
            json.dump([{"sku": "a", "price": 1.0, "qty": 1}], f)

        tracking_open, opened = self.open_tracker()
        with unittest.mock.patch("builtins.open", side_effect=tracking_open):
            loaded = Cart.load(path)

        self.assertEqual(1, len(loaded.items))
        for handle in opened:
            self.assertTrue(handle.closed, "load() must close its file handle")

    def test_load_does_not_swallow_keyboard_interrupt(self):
        path = self.path("cart.json")
        with builtins.open(path, "w", encoding="utf-8") as f:
            f.write("[]")
        with unittest.mock.patch("json.load", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load(path)

    # --- Bug 12: merge() ------------------------------------------------
    def test_merge_does_not_mutate_or_return_an_input_cart(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        b = Cart([{"sku": "b", "price": 2.0, "qty": 2}])

        merged = merge(a, b)

        self.assertIsInstance(merged, Cart)
        self.assertIsNot(a, merged)
        self.assertIsNot(a.items, merged.items)
        self.assertEqual(["a"], [i["sku"] for i in a.items])
        self.assertEqual(["b"], [i["sku"] for i in b.items])
        self.assertEqual({"a", "b"}, {i["sku"] for i in merged.items})

    def test_merge_sums_quantities_for_shared_skus(self):
        a = Cart([{"sku": "x", "price": 5.0, "qty": 1}])
        b = Cart([{"sku": "x", "price": 5.0, "qty": 2}])

        merged = merge(a, b)

        self.assertEqual(1, len(merged.items))
        self.assertEqual(3, merged.items[0]["qty"])
        self.assertEqual(1, a.items[0]["qty"], "input cart must be untouched")

    def test_merge_does_not_alias_item_dicts(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        b = Cart()

        merged = merge(a, b)
        merged.items[0]["qty"] = 99

        self.assertEqual(1, a.items[0]["qty"])
        self.assertEqual(1, b.items.__len__())

    def test_merge_with_empty_cart_is_a_copy(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 3}])
        merged = merge(a, Cart())
        self.assertEqual(a.items, merged.items)
        self.assertEqual(3.0, merged.total(0, 0))


if __name__ == "__main__":
    unittest.main()
