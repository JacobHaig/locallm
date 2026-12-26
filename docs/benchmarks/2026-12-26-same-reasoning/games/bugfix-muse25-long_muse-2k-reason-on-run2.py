import copy
import json
import unittest
import os
import tempfile


class Cart:
    def __init__(self, items=None):
        # Copy so the caller's list/dicts are not aliased or shared.
        if items is None:
            self.items = []
        else:
            self.items = [dict(item) for item in items]

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Filter instead of mutating the list during iteration.
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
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
        return cls(data)


def merge(a, b):
    # Build a new cart (deep-enough copy of a's items); do not mutate a.
    merged = Cart([dict(item) for item in a.items])
    for item in list(b.items):
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCartInit(unittest.TestCase):
    def test_default_carts_are_independent(self):
        a = Cart()
        b = Cart()
        a.add("X", 10, 1)
        self.assertEqual(b.items, [])
        self.assertEqual(len(a.items), 1)

    def test_init_copies_supplied_list(self):
        source = [{"sku": "X", "price": 10, "qty": 1}]
        cart = Cart(source)
        cart.add("Y", 5, 1)
        self.assertEqual(len(source), 1)
        source.append({"sku": "Z", "price": 1, "qty": 1})
        self.assertEqual(len(cart.items), 2)
        # Mutating a dict in the source must not affect the cart.
        source[0]["qty"] = 99
        self.assertEqual(cart.items[0]["qty"], 1)


class TestCartAdd(unittest.TestCase):
    def test_add_existing_sku_increments_qty(self):
        cart = Cart()
        cart.add("X", 10, 2)
        cart.add("X", 10, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_add_existing_sku_default_qty_increments_by_one(self):
        cart = Cart()
        cart.add("X", 10)
        cart.add("X", 10)
        self.assertEqual(cart.items[0]["qty"], 2)

    def test_add_new_sku_appends(self):
        cart = Cart()
        cart.add("X", 10, 2)
        cart.add("Y", 5, 1)
        self.assertEqual([i["sku"] for i in cart.items], ["X", "Y"])


class TestCartRemove(unittest.TestCase):
    def test_remove_removes_all_duplicates(self):
        # Constructed directly, bypassing add's de-duplication.
        cart = Cart([
            {"sku": "X", "price": 10, "qty": 1},
            {"sku": "X", "price": 10, "qty": 2},
            {"sku": "Y", "price": 5, "qty": 1},
        ])
        cart.remove("X")
        self.assertEqual([i["sku"] for i in cart.items], ["Y"])

    def test_remove_does_not_skip_following_item(self):
        cart = Cart()
        cart.add("X", 10, 1)
        cart.add("Y", 5, 1)
        cart.add("Z", 1, 1)
        cart.remove("X")
        self.assertEqual([i["sku"] for i in cart.items], ["Y", "Z"])

    def test_remove_missing_sku_is_noop(self):
        cart = Cart()
        cart.add("X", 10, 1)
        cart.remove("NOPE")
        self.assertEqual(len(cart.items), 1)


class TestCartTotal(unittest.TestCase):
    def test_total_accounts_for_qty(self):
        cart = Cart()
        cart.add("X", 10, 3)
        # 30 subtotal, no discount, +20% tax = 36.0
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 36.0)

    def test_total_applies_discount_as_percentage_of_subtotal(self):
        cart = Cart()
        cart.add("X", 100, 1)
        # 100 - 10% = 90, no tax
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_adds_tax_instead_of_returning_only_tax(self):
        cart = Cart()
        cart.add("X", 100, 1)
        # 100 + 20% tax = 120.0, not 20.0
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_total_combined_qty_discount_tax(self):
        cart = Cart()
        cart.add("X", 50, 2)   # 100
        cart.add("Y", 20, 1)   # 20 -> subtotal 120
        # -50% = 60, +10% tax = 66.0
        self.assertEqual(cart.total(discount_percent=50, tax_rate=0.1), 66.0)


class TestCartCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart()
        self.cart.add("EXP", 30, 1)
        self.cart.add("CHEAP", 5, 1)
        self.cart.add("MID", 15, 1)

    def test_cheapest_returns_lowest_first(self):
        result = self.cart.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["CHEAP", "MID"])

    def test_cheapest_returns_exactly_n_items(self):
        self.assertEqual(len(self.cart.cheapest(2)), 2)
        self.assertEqual(len(self.cart.cheapest(1)), 1)
        self.assertEqual(len(self.cart.cheapest(3)), 3)

    def test_cheapest_does_not_mutate_original_order(self):
        self.cart.cheapest(2)
        self.assertEqual([i["sku"] for i in self.cart.items],
                         ["EXP", "CHEAP", "MID"])


class TestCartSaveLoad(unittest.TestCase):
    def test_save_and_load_roundtrip(self):
        cart = Cart()
        cart.add("X", 10, 2)
        cart.add("Y", 5, 1)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_save_closes_file_handle(self):
        # If the handle were left open, the file would not be readable /
        # fully written on some platforms and the content check would fail
        # in this test's round-trip; also verify data is flushed.
        cart = Cart()
        cart.add("X", 10, 1)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            cart.save(path)
            with open(path) as f:
                self.assertEqual(json.load(f), cart.items)

    def test_load_missing_file_returns_empty_cart(self):
        loaded = Cart.load("/nonexistent/path/cart.json")
        self.assertEqual(loaded.items, [])

    def test_load_corrupt_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.json")
            with open(path, "w") as f:
                f.write("not json {")
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, [])

    def test_load_closes_file_handle(self):
        cart = Cart()
        cart.add("X", 10, 1)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)
            # File can be overwritten/deleted immediately after load.
            loaded.save(path)
            self.assertEqual(Cart.load(path).items, cart.items)


class TestMerge(unittest.TestCase):
    def test_merge_does_not_mutate_first_argument(self):
        a = Cart()
        a.add("X", 10, 1)
        b = Cart()
        b.add("Y", 5, 2)
        before = [dict(i) for i in a.items]
        merge(a, b)
        self.assertEqual(a.items, before)

    def test_merge_returns_new_cart_with_combined_items(self):
        a = Cart()
        a.add("X", 10, 1)
        b = Cart()
        b.add("Y", 5, 2)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual({i["sku"]: i["qty"] for i in merged.items},
                         {"X": 1, "Y": 2})

    def test_merge_combines_quantities_for_same_sku(self):
        a = Cart()
        a.add("X", 10, 1)
        b = Cart()
        b.add("X", 10, 3)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 4)

    def test_merge_does_not_mutate_second_argument(self):
        a = Cart()
        a.add("X", 10, 1)
        b = Cart()
        b.add("X", 10, 3)
        before = [dict(i) for i in b.items]
        merge(a, b)
        self.assertEqual(b.items, before)

    def test_merged_cart_is_independent_of_inputs(self):
        a = Cart()
        a.add("X", 10, 1)
        b = Cart()
        b.add("Y", 5, 1)
        merged = merge(a, b)
        merged.add("X", 10, 10)
        self.assertEqual(a.items[0]["qty"], 1)


if __name__ == "__main__":
    unittest.main()
