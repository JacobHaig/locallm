import builtins
import json
import os
import tempfile
import unittest
from copy import deepcopy
from unittest import mock


class Cart:
    def __init__(self, items=None):
        # Bug 1 fix: no shared mutable default; copy caller-supplied items.
        self.items = deepcopy(items) if items else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                # Bug 2 fix: accumulate the quantity instead of overwriting it.
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Bug 3 fix: rebuild the list instead of mutating it during iteration,
        # so every matching entry is removed.
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        # Bug 4 fix: account for quantity.
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        # Bug 5 fix: real percentage discount.
        discounted = subtotal * (100 - discount_percent) / 100
        # Bug 6 fix: charge the discounted amount *plus* tax, not just tax.
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        # Bug 7 fix: sort ascending (cheapest first).
        # Bug 8 fix: return n items, and nothing for n <= 0.
        if n <= 0:
            return []
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        # Bug 9 fix: use a context manager so the file is flushed and closed.
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        # Bug 10 fix: catch only expected errors, and close the file.
        try:
            with open(path, "r", encoding="utf-8") as f:
                items = json.load(f)
        except (OSError, ValueError):  # json.JSONDecodeError is a ValueError
            return cls()
        # Bug 11 fix: reject anything that is not a list of items.
        if not isinstance(items, list):
            return cls()
        return cls(items)


def merge(a, b):
    # Bug 12 fix: build a fresh cart with deep-copied items so neither input
    # is mutated and no item dicts are shared.
    merged = Cart(deepcopy(a.items))
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestCartConstruction(unittest.TestCase):
    def test_default_items_are_not_shared_between_instances(self):
        a, b = Cart(), Cart()
        a.add("A", 1.0)
        self.assertEqual(b.items, [])
        self.assertIsNot(a.items, b.items)

    def test_constructor_copies_supplied_items(self):
        src = [{"sku": "A", "price": 1.0, "qty": 1}]
        cart = Cart(src)
        src.append({"sku": "B", "price": 0.0, "qty": 0})
        cart.items[0]["qty"] = 5
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(src[0]["qty"], 1)


class TestAdd(unittest.TestCase):
    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10.0, 2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10.0, "qty": 2}])

    def test_add_default_qty_is_one(self):
        cart = Cart()
        cart.add("A", 10.0)
        self.assertEqual(cart.items[0]["qty"], 1)

    def test_add_existing_sku_increments_quantity(self):
        cart = Cart()
        cart.add("A", 10.0, 1)
        cart.add("A", 10.0, 4)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_add_different_skus_are_separate(self):
        cart = Cart()
        cart.add("A", 1.0, 1)
        cart.add("B", 2.0, 1)
        self.assertEqual([i["sku"] for i in cart.items], ["A", "B"])


class TestRemove(unittest.TestCase):
    def test_remove_single_item(self):
        cart = Cart()
        cart.add("A", 1.0)
        cart.add("B", 2.0)
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B"])

    def test_remove_removes_every_matching_item(self):
        cart = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "B", "price": 2.0, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B"])

    def test_remove_unknown_sku_is_a_noop(self):
        cart = Cart()
        cart.add("A", 1.0)
        cart.remove("ZZZ")
        self.assertEqual([i["sku"] for i in cart.items], ["A"])


class TestTotal(unittest.TestCase):
    def test_total_without_discount_or_tax(self):
        cart = Cart()
        cart.add("A", 10.0, 3)
        self.assertEqual(cart.total(tax_rate=0), 30.0)

    def test_total_includes_quantity(self):
        cart = Cart()
        cart.add("A", 10.0, 2)
        self.assertEqual(cart.total(tax_rate=0), 20.0)

    def test_total_applies_default_tax(self):
        cart = Cart()
        cart.add("A", 10.0, 1)
        self.assertEqual(cart.total(), 12.0)

    def test_total_applies_percentage_discount(self):
        cart = Cart()
        cart.add("A", 100.0, 1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_applies_discount_and_tax(self):
        cart = Cart()
        cart.add("A", 10.0, 2)
        self.assertEqual(cart.total(discount_percent=10), 21.6)

    def test_total_rounds_to_two_decimals(self):
        cart = Cart()
        cart.add("A", 0.005, 1)
        self.assertEqual(cart.total(tax_rate=0.2), 0.01)

    def test_total_of_empty_cart_is_zero(self):
        self.assertEqual(Cart().total(), 0.0)


class TestCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart()
        self.cart.add("A", 30.0)
        self.cart.add("B", 10.0)
        self.cart.add("C", 20.0)

    def test_cheapest_returns_n_cheapest_ascending(self):
        self.assertEqual([i["sku"] for i in self.cart.cheapest(2)], ["B", "C"])

    def test_cheapest_returns_all_when_n_exceeds_size(self):
        self.assertEqual(len(self.cart.cheapest(10)), 3)

    def test_cheapest_zero_returns_empty_list(self):
        self.assertEqual(self.cart.cheapest(0), [])

    def test_cheapest_negative_returns_empty_list(self):
        self.assertEqual(self.cart.cheapest(-1), [])

    def test_cheapest_does_not_mutate_cart(self):
        self.cart.cheapest(2)
        self.assertEqual([i["sku"] for i in self.cart.items], ["A", "B", "C"])


class TestSaveLoad(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "cart.json")

    def test_save_writes_json(self):
        cart = Cart()
        cart.add("A", 1.5, 2)
        cart.save(self.path)
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(json.load(f), [{"sku": "A", "price": 1.5, "qty": 2}])

    def test_save_closes_the_file_handle(self):
        handles = []
        real_open = builtins.open

        def spy(*args, **kwargs):
            handle = real_open(*args, **kwargs)
            handles.append(handle)  # keeps a reference: no GC-driven close
            return handle

        with mock.patch.object(builtins, "open", spy):
            Cart().save(self.path)

        self.assertTrue(handles)
        for handle in handles:
            self.assertTrue(handle.closed)

    def test_save_load_roundtrip(self):
        cart = Cart()
        cart.add("A", 1.0, 2)
        cart.add("B", 2.5, 1)
        cart.save(self.path)
        loaded = Cart.load(self.path)
        self.assertIsInstance(loaded, Cart)
        self.assertEqual(loaded.items, cart.items)
        self.assertIsNot(loaded.items, cart.items)

    def test_load_missing_file_returns_empty_cart(self):
        cart = Cart.load(os.path.join(self.tmp.name, "does_not_exist.json"))
        self.assertEqual(cart.items, [])

    def test_load_invalid_json_returns_empty_cart(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("not json at all")
        self.assertEqual(Cart.load(self.path).items, [])

    def test_load_non_list_json_returns_empty_cart(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"sku": "A"}, f)
        self.assertEqual(Cart.load(self.path).items, [])

    def test_load_directory_returns_empty_cart(self):
        self.assertEqual(Cart.load(self.tmp.name).items, [])

    def test_load_does_not_swallow_keyboard_interrupt(self):
        Cart().save(self.path)
        with mock.patch("json.load", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load(self.path)

    def test_load_does_not_swallow_unrelated_errors(self):
        Cart().save(self.path)

        class BoomCart(Cart):
            def __init__(self, items=None):
                raise ValueError("boom")

        with self.assertRaises(ValueError):
            BoomCart.load(self.path)


class TestMerge(unittest.TestCase):
    def test_merge_returns_new_cart(self):
        a = Cart()
        b = Cart()
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)

    def test_merge_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 1.0, 1)
        b = Cart()
        b.add("B", 2.0, 2)
        merge(a, b)
        self.assertEqual([i["sku"] for i in a.items], ["A"])
        self.assertEqual([i["sku"] for i in b.items], ["B"])

    def test_merge_contains_items_from_both_carts(self):
        a = Cart()
        a.add("A", 1.0, 1)
        b = Cart()
        b.add("B", 2.0, 2)
        merged = merge(a, b)
        self.assertEqual([i["sku"] for i in merged.items], ["A", "B"])

    def test_merge_sums_shared_skus_without_touching_inputs(self):
        a = Cart()
        a.add("A", 5.0, 1)
        b = Cart()
        b.add("A", 5.0, 3)
        merged = merge(a, b)
        self.assertEqual(merged.items, [{"sku": "A", "price": 5.0, "qty": 4}])
        self.assertEqual(a.items[0]["qty"], 1)
        self.assertEqual(b.items[0]["qty"], 3)

    def test_merge_does_not_alias_item_dicts(self):
        a = Cart()
        a.add("A", 1.0, 1)
        merged = merge(a, Cart())
        merged.items[0]["qty"] = 99
        self.assertEqual(a.items[0]["qty"], 1)


if __name__ == "__main__":
    unittest.main()
