import json
import os
import shutil
import tempfile
import unittest
from unittest import mock


class Cart:
    def __init__(self, items=None):
        # Bug 1/2 fix: no shared mutable default, and copy the caller's list.
        self.items = [dict(item) for item in items] if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                # Bug 3 fix: increase the quantity instead of overwriting it.
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Bug 4 fix: build a new list instead of mutating while iterating.
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        # Bug 5 fix: account for quantities.
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        # Bug 6 fix: discount is a percentage of the subtotal.
        discounted = subtotal * (1 - discount_percent / 100)
        # Bug 7 fix: return the discounted total plus tax, not just the tax.
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        # Bug 8 fix: ascending order and take exactly n items.
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        # Bug 9 fix: close the file (context manager flushes deterministically).
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        # Bug 10 fix: close the handle and only catch expected failures.
        try:
            with open(path) as f:
                return cls(json.load(f))
        except (OSError, ValueError):
            return cls()


def merge(a, b):
    # Bug 11 fix: work on a copy so neither input cart is mutated or returned.
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmpdir)

    def path(self, name):
        return os.path.join(self.tmpdir, name)

    # --- Bug 1: mutable default argument -----------------------------------
    def test_default_items_are_not_shared_between_carts(self):
        a = Cart()
        b = Cart()
        a.add("sku-1", 5.0)
        self.assertEqual(b.items, [])
        c = Cart()
        c.add("sku-2", 7.0)
        self.assertEqual(a.items, [{"sku": "sku-1", "price": 5.0, "qty": 1}])

    # --- Bug 2: constructor keeps caller's list ---------------------------
    def test_initial_items_are_copied_not_aliased(self):
        source = [{"sku": "a", "price": 1.0, "qty": 1}]
        cart = Cart(source)
        cart.add("b", 2.0)
        cart.items[0]["qty"] = 99
        self.assertEqual(source, [{"sku": "a", "price": 1.0, "qty": 1}])

    # --- Bug 3: add() overwrote qty ---------------------------------------
    def test_add_existing_sku_increases_quantity(self):
        cart = Cart()
        cart.add("a", 2.0, 1)
        cart.add("a", 2.0, 3)
        self.assertEqual(cart.items, [{"sku": "a", "price": 2.0, "qty": 4}])

    def test_add_new_sku_appends(self):
        cart = Cart()
        cart.add("a", 2.0)
        cart.add("b", 3.0, 2)
        self.assertEqual(
            cart.items,
            [{"sku": "a", "price": 2.0, "qty": 1},
             {"sku": "b", "price": 3.0, "qty": 2}],
        )

    # --- Bug 4: remove() while iterating ----------------------------------
    def test_remove_removes_every_matching_item(self):
        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1},
                     {"sku": "a", "price": 1.0, "qty": 2},
                     {"sku": "b", "price": 3.0, "qty": 1}])
        cart.remove("a")
        self.assertEqual(cart.items, [{"sku": "b", "price": 3.0, "qty": 1}])

    def test_remove_missing_sku_is_a_noop(self):
        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        cart.remove("nope")
        self.assertEqual(cart.items, [{"sku": "a", "price": 1.0, "qty": 1}])

    # --- Bugs 5/6/7: total() ----------------------------------------------
    def test_total_uses_quantity_discount_and_tax(self):
        cart = Cart([{"sku": "a", "price": 10.0, "qty": 2},
                     {"sku": "b", "price": 5.0, "qty": 2}])
        # subtotal 30.00 -> 10% off = 27.00 -> +20% tax = 32.40
        self.assertEqual(cart.total(10, 0.2), 32.4)

    def test_total_with_no_discount_and_no_tax_is_subtotal(self):
        cart = Cart([{"sku": "a", "price": 10.0, "qty": 3}])
        self.assertEqual(cart.total(0, 0), 30.0)

    def test_total_uses_default_tax_rate(self):
        cart = Cart([{"sku": "a", "price": 100.0, "qty": 1}])
        self.assertEqual(cart.total(), 120.0)

    def test_total_empty_cart(self):
        self.assertEqual(Cart().total(), 0)

    # --- Bug 8: cheapest() ------------------------------------------------
    def test_cheapest_returns_n_items_ascending(self):
        cart = Cart([{"sku": "b", "price": 5.0, "qty": 1},
                     {"sku": "a", "price": 1.0, "qty": 1},
                     {"sku": "c", "price": 9.0, "qty": 1}])
        result = cart.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["a", "b"])

    def test_cheapest_all_items(self):
        cart = Cart([{"sku": "c", "price": 9.0, "qty": 1},
                     {"sku": "a", "price": 1.0, "qty": 1}])
        self.assertEqual([i["sku"] for i in cart.cheapest(2)], ["a", "c"])

    def test_cheapest_n_larger_than_cart(self):
        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        self.assertEqual(len(cart.cheapest(5)), 1)

    def test_cheapest_does_not_reorder_cart(self):
        cart = Cart([{"sku": "c", "price": 9.0, "qty": 1},
                     {"sku": "a", "price": 1.0, "qty": 1}])
        cart.cheapest(1)
        self.assertEqual([i["sku"] for i in cart.items], ["c", "a"])

    # --- Bugs 9/10: save()/load() -----------------------------------------
    def test_save_and_load_round_trip(self):
        cart = Cart()
        cart.add("a", 2.5, 2)
        cart.save(self.path("cart.json"))
        loaded = Cart.load(self.path("cart.json"))
        self.assertEqual(loaded.items, cart.items)
        self.assertIsNot(loaded.items, cart.items)

    def test_save_closes_the_file_it_opens(self):
        opened = []
        real_open = open

        def tracking_open(*args, **kwargs):
            f = real_open(*args, **kwargs)
            opened.append(f)
            return f

        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        with mock.patch("builtins.open", tracking_open):
            cart.save(self.path("c.json"))
            Cart.load(self.path("c.json"))

        self.assertTrue(opened)
        for f in opened:
            self.assertTrue(f.closed)

    def test_load_returns_empty_cart_for_missing_file(self):
        cart = Cart.load(self.path("does-not-exist.json"))
        self.assertEqual(cart.items, [])

    def test_load_returns_empty_cart_for_invalid_json(self):
        p = self.path("bad.json")
        with open(p, "w") as f:
            f.write("{not json")
        self.assertEqual(Cart.load(p).items, [])

    def test_load_does_not_swallow_control_flow_exceptions(self):
        p = self.path("ok.json")
        with open(p, "w") as f:
            json.dump([], f)
        with mock.patch("json.load", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load(p)

    # --- Bug 11: merge() --------------------------------------------------
    def test_merge_does_not_mutate_or_return_either_input(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        b = Cart([{"sku": "b", "price": 2.0, "qty": 1}])
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, [{"sku": "a", "price": 1.0, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "b", "price": 2.0, "qty": 1}])
        self.assertEqual(sorted(i["sku"] for i in merged.items), ["a", "b"])

    def test_merge_sums_quantity_for_shared_sku(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 2}])
        b = Cart([{"sku": "a", "price": 1.0, "qty": 3}])
        merged = merge(a, b)
        self.assertEqual(merged.items, [{"sku": "a", "price": 1.0, "qty": 5}])

    def test_merge_with_empty_carts(self):
        a = Cart()
        b = Cart([{"sku": "b", "price": 2.0, "qty": 1}])
        self.assertEqual(merge(a, b).items, b.items)
        self.assertEqual(a.items, [])
        self.assertEqual(b.items, [{"sku": "b", "price": 2.0, "qty": 1}])

    def test_merged_items_are_deep_copies(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        merged = merge(a, Cart())
        merged.items[0]["qty"] = 99
        self.assertEqual(a.items[0]["qty"], 1)


if __name__ == "__main__":
    unittest.main()
