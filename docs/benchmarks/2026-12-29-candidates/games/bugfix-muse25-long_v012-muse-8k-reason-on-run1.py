import copy
import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    def __init__(self, items=None):
        if items is None:
            self.items = []
        else:
            self.items = copy.deepcopy(items)

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for item in list(self.items):
            if item["sku"] == sku:
                self.items.remove(item)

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
            with open(path) as f:
                return cls(json.load(f))
        except Exception:
            return cls()


def merge(a, b):
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCartInit(unittest.TestCase):
    def test_default_carts_do_not_share_items(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])

    def test_init_copies_input_list_and_dicts(self):
        source = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(source)
        source.append({"sku": "B", "price": 20, "qty": 1})
        source[0]["qty"] = 99
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])
        cart.add("C", 30)
        self.assertEqual([i["sku"] for i in source], ["A", "B"])


class TestCartAddRemove(unittest.TestCase):
    def test_add_increments_qty_for_existing_sku(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("B", 20)
        cart.add("A", 10, qty=3)
        self.assertEqual(
            cart.items,
            [
                {"sku": "A", "price": 10, "qty": 5},
                {"sku": "B", "price": 20, "qty": 1},
            ],
        )

    def test_remove_single(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_removes_consecutive_duplicates(self):
        cart = Cart(
            [
                {"sku": "A", "price": 10, "qty": 1},
                {"sku": "A", "price": 10, "qty": 2},
                {"sku": "B", "price": 20, "qty": 1},
            ]
        )
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])


class TestCartTotal(unittest.TestCase):
    def test_total_includes_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=3)
        self.assertEqual(cart.total(tax_rate=0), 30)

    def test_total_discount_is_percentage_of_subtotal(self):
        cart = Cart()
        cart.add("A", 100)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90)

    def test_total_adds_tax(self):
        cart = Cart()
        cart.add("A", 100)
        self.assertEqual(cart.total(tax_rate=0.2), 120)

    def test_total_combined_qty_discount_and_tax(self):
        cart = Cart()
        cart.add("A", 50, qty=2)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.1), 99)


class TestCartCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart()
        self.cart.add("A", 30)
        self.cart.add("B", 10)
        self.cart.add("C", 20)

    def test_cheapest_returns_cheapest_first(self):
        self.assertEqual(
            [i["price"] for i in self.cart.cheapest(3)], [10, 20, 30]
        )

    def test_cheapest_returns_exactly_n_items(self):
        self.assertEqual(len(self.cart.cheapest(1)), 1)
        self.assertEqual(len(self.cart.cheapest(2)), 2)
        self.assertEqual(len(self.cart.cheapest(3)), 3)
        self.assertEqual(self.cart.cheapest(0), [])


class TestCartSaveLoad(unittest.TestCase):
    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            cart = Cart()
            cart.add("A", 10, qty=2)
            cart.add("B", 20)
            cart.save(path)
            self.assertEqual(Cart.load(path).items, cart.items)

    def test_save_closes_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            handles = []
            real_open = open

            def tracking_open(*args, **kwargs):
                handle = real_open(*args, **kwargs)
                handles.append(handle)
                return handle

            cart = Cart()
            cart.add("A", 10)
            with mock.patch("builtins.open", tracking_open):
                cart.save(path)
            self.assertTrue(handles)
            self.assertTrue(all(h.closed for h in handles))

    def test_load_closes_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            with open(path, "w") as f:
                f.write(json.dumps([{"sku": "A", "price": 10, "qty": 1}]))
            handles = []
            real_open = open

            def tracking_open(*args, **kwargs):
                handle = real_open(*args, **kwargs)
                handles.append(handle)
                return handle

            with mock.patch("builtins.open", tracking_open):
                loaded = Cart.load(path)
            self.assertEqual(loaded.items, [{"sku": "A", "price": 10, "qty": 1}])
            self.assertTrue(handles)
            self.assertTrue(all(h.closed for h in handles))

    def test_load_returns_empty_on_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(Cart.load(os.path.join(d, "missing.json")).items, [])

    def test_load_returns_empty_on_corrupt_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.json")
            with open(path, "w") as f:
                f.write("{not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_base_exceptions(self):
        with mock.patch("builtins.open", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load("whatever.json")


class TestMerge(unittest.TestCase):
    def test_merge_combines_and_returns_new_cart(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        b.add("B", 20, qty=1)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(
            merged.items,
            [
                {"sku": "A", "price": 10, "qty": 3},
                {"sku": "B", "price": 20, "qty": 1},
            ],
        )

    def test_merge_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        b.add("B", 20, qty=1)
        a_before = copy.deepcopy(a.items)
        b_before = copy.deepcopy(b.items)
        merge(a, b)
        self.assertEqual(a.items, a_before)
        self.assertEqual(b.items, b_before)


if __name__ == "__main__":
    unittest.main()
