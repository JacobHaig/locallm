import json


class Cart:
    def __init__(self, items=None):
        # Bug 1 fix: never share a default list, never alias the caller's list.
        self.items = [dict(item) for item in items] if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                # Bug 2 fix: accumulate the quantity instead of overwriting it.
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Bug 3 fix: don't mutate the list while iterating it; stop at the match.
        for index, item in enumerate(self.items):
            if item["sku"] == sku:
                del self.items[index]
                return

    def total(self, discount_percent=0, tax_rate=0.2):
        # Bug 4 fix: quantity must be taken into account.
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        # Bug 5 fix: a percentage of the subtotal, not a flat subtraction.
        discounted = subtotal * (1 - discount_percent / 100)
        # Bug 6 fix: return the grand total, not just the tax.
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        # Bug 7 fix: ascending order (cheapest first).
        # Bug 8 fix: return exactly n items.
        if n <= 0:
            return []
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        # Bug 9 fix: close the file handle.
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        # Bug 10 fix: close the handle, and only swallow the errors that mean
        # "no usable cart here" instead of a bare except:.
        try:
            with open(path) as f:
                return cls(json.load(f))
        except (OSError, ValueError, TypeError):
            return cls()


def merge(a, b):
    # Bug 11 fix: build a new cart instead of mutating/returning `a`.
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


import os
import tempfile
import unittest
from unittest import mock


class TestConstruction(unittest.TestCase):
    def test_default_items_are_not_shared_between_carts(self):
        # Bug 1: the mutable default was shared by every Cart().
        a = Cart()
        b = Cart()
        a.add("a", 1.0, 1)
        self.assertEqual(a.items, [{"sku": "a", "price": 1.0, "qty": 1}])
        self.assertEqual(b.items, [])

    def test_constructor_argument_is_copied_not_aliased(self):
        # Bug 1: the caller's list (and its dicts) must not be aliased.
        items = [{"sku": "a", "price": 1.0, "qty": 1}]
        cart = Cart(items)
        cart.add("b", 2.0, 1)
        cart.items[0]["qty"] = 99
        self.assertEqual(items, [{"sku": "a", "price": 1.0, "qty": 1}])


class TestAdd(unittest.TestCase):
    def test_new_sku_is_appended(self):
        cart = Cart()
        cart.add("a", 5.0, 2)
        self.assertEqual(cart.items, [{"sku": "a", "price": 5.0, "qty": 2}])

    def test_existing_sku_increases_quantity(self):
        # Bug 2: quantity was overwritten rather than accumulated.
        cart = Cart()
        cart.add("a", 5.0, 1)
        cart.add("a", 5.0, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 4)


class TestRemove(unittest.TestCase):
    def test_removes_matching_item(self):
        cart = Cart()
        cart.add("a", 1.0)
        cart.add("b", 2.0)
        cart.remove("a")
        self.assertEqual([i["sku"] for i in cart.items], ["b"])

    def test_removes_last_item(self):
        cart = Cart()
        cart.add("a", 1.0)
        cart.add("b", 2.0)
        cart.remove("b")
        self.assertEqual([i["sku"] for i in cart.items], ["a"])

    def test_removes_only_one_duplicate(self):
        # Bug 3: deleting during iteration skipped items / over-removed.
        cart = Cart([
            {"sku": "a", "price": 1.0, "qty": 1},
            {"sku": "a", "price": 1.0, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual(len(cart.items), 1)

    def test_missing_sku_is_a_no_op(self):
        cart = Cart()
        cart.add("a", 1.0)
        cart.remove("does-not-exist")
        self.assertEqual(len(cart.items), 1)


class TestTotal(unittest.TestCase):
    def test_quantity_is_taken_into_account(self):
        # Bug 4: price alone was summed.
        cart = Cart()
        cart.add("a", 10.0, 2)
        self.assertEqual(cart.total(tax_rate=0), 20.0)

    def test_total_includes_tax(self):
        # Bug 6: only the tax amount was returned.
        cart = Cart()
        cart.add("a", 100.0, 1)
        self.assertEqual(cart.total(), 120.0)

    def test_discount_is_a_percentage_of_subtotal(self):
        # Bug 5: the discount was subtracted as a flat amount.
        cart = Cart()
        cart.add("a", 100.0, 1)
        self.assertEqual(cart.total(discount_percent=10), 108.0)

    def test_no_discount_no_tax(self):
        cart = Cart()
        cart.add("a", 49.99, 3)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 149.97)

    def test_empty_cart_costs_nothing(self):
        self.assertEqual(Cart().total(), 0.0)


class TestCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart([
            {"sku": "mid", "price": 3.0, "qty": 1},
            {"sku": "cheap", "price": 1.0, "qty": 1},
            {"sku": "pricey", "price": 9.0, "qty": 1},
        ])

    def test_returns_the_cheapest_items(self):
        # Bug 7: reverse=True returned the most expensive items.
        self.assertEqual(
            [i["sku"] for i in self.cart.cheapest(2)], ["cheap", "mid"]
        )

    def test_returns_exactly_n_items(self):
        # Bug 8: the [:n - 1] slice dropped one item.
        self.assertEqual(len(self.cart.cheapest(3)), 3)

    def test_n_larger_than_cart_returns_everything(self):
        self.assertEqual(len(self.cart.cheapest(10)), 3)

    def test_non_positive_n_returns_empty_list(self):
        self.assertEqual(self.cart.cheapest(0), [])
        self.assertEqual(self.cart.cheapest(-1), [])

    def test_does_not_mutate_cart_order(self):
        self.cart.cheapest(3)
        self.assertEqual(
            [i["sku"] for i in self.cart.items], ["mid", "cheap", "pricey"]
        )


class TestPersistence(unittest.TestCase):
    def test_save_then_load_round_trip(self):
        cart = Cart()
        cart.add("a", 1.5, 2)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            cart.save(path)
            with open(path) as f:
                self.assertEqual(json.load(f), cart.items)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)
        self.assertIsNot(loaded.items, cart.items)

    def test_save_closes_the_file_handle(self):
        # Bug 9: the handle was left open.
        manager = mock.MagicMock()
        handle = manager.__enter__.return_value
        with mock.patch("builtins.open", return_value=manager):
            Cart().save("ignored-path.json")
        self.assertTrue(handle.close.called)
        self.assertTrue(handle.write.called)

    def test_load_missing_file_returns_empty_cart(self):
        self.assertEqual(Cart.load("/definitely/not/here.json").items, [])

    def test_load_invalid_json_returns_empty_cart(self):
        # Bug 10: bare except hid real problems; invalid JSON is still recoverable.
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.json")
            with open(path, "w") as f:
                f.write("{not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_non_list_json_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "obj.json")
            with open(path, "w") as f:
                json.dump({"a": 1}, f)
            self.assertEqual(Cart.load(path).items, [])

            with open(path, "w") as f:
                f.write("5")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_control_flow_exceptions(self):
        # Bug 10: a bare except: swallowed KeyboardInterrupt/SystemExit.
        with mock.patch("builtins.open", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load("whatever.json")


class TestMerge(unittest.TestCase):
    def test_merge_does_not_mutate_either_input(self):
        # Bug 11: merge mutated and returned `a`.
        a = Cart()
        a.add("a", 1.0, 1)
        b = Cart()
        b.add("b", 2.0, 2)
        merged = merge(a, b)
        self.assertEqual([i["sku"] for i in a.items], ["a"])
        self.assertEqual([i["sku"] for i in b.items], ["b"])
        self.assertEqual(sorted(i["sku"] for i in merged.items), ["a", "b"])

    def test_merge_returns_a_new_cart(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        merged = merge(a, Cart())
        self.assertIsNot(merged, a)
        self.assertIsNot(merged.items, a.items)

    def test_merge_adds_quantities_for_shared_sku(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        b = Cart([{"sku": "a", "price": 1.0, "qty": 4}])
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 5)

    def test_merge_of_empty_carts(self):
        self.assertEqual(merge(Cart(), Cart()).items, [])


if __name__ == "__main__":
    unittest.main()
