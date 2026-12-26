import builtins
import json
import tempfile
import unittest
from unittest import mock


class Cart:
    def __init__(self, items=None):
        self.items = [dict(item) for item in items] if items is not None else []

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
            with open(path, "r") as f:
                return cls(json.load(f))
        except (OSError, ValueError, TypeError):
            return cls()


def merge(a, b):
    merged = Cart()
    for source in (a, b):
        for item in source.items:
            merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCartInit(unittest.TestCase):
    def test_default_instances_do_not_share_items(self):
        c1 = Cart()
        c1.add("A", 10)
        c2 = Cart()
        self.assertEqual(c2.items, [])
        self.assertEqual(len(c1.items), 1)

    def test_init_copies_passed_list_and_dicts(self):
        items = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(items)
        cart.add("B", 5)
        self.assertEqual(len(items), 1)
        items.append({"sku": "C", "price": 1, "qty": 1})
        self.assertEqual(len(cart.items), 2)
        items[0]["qty"] = 99
        self.assertEqual(cart.items[0]["qty"], 1)


class TestAdd(unittest.TestCase):
    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_add_existing_sku_increments_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("A", 10, qty=3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_add_existing_sku_default_qty_increments_by_one(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("A", 10)
        self.assertEqual(cart.items[0]["qty"], 2)


class TestRemove(unittest.TestCase):
    def test_remove_single_item(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B"])

    def test_remove_all_duplicate_skus(self):
        cart = Cart([
            {"sku": "A", "price": 1, "qty": 1},
            {"sku": "A", "price": 1, "qty": 1},
            {"sku": "B", "price": 2, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B"])

    def test_remove_nonexistent_is_noop(self):
        cart = Cart()
        cart.add("A", 10)
        cart.remove("Z")
        self.assertEqual(len(cart.items), 1)


class TestTotal(unittest.TestCase):
    def test_total_includes_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=3)
        self.assertEqual(cart.total(tax_rate=0), 30.0)

    def test_total_applies_discount_as_percent_of_subtotal(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_adds_tax(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(tax_rate=0.2), 120.0)

    def test_total_combined_qty_discount_tax(self):
        cart = Cart()
        cart.add("A", 50, qty=2)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 108.0)


class TestCheapest(unittest.TestCase):
    def _cart(self):
        return Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
            {"sku": "C", "price": 20, "qty": 1},
        ])

    def test_cheapest_returns_lowest_first(self):
        result = self._cart().cheapest(2)
        self.assertEqual([i["price"] for i in result], [10, 20])

    def test_cheapest_returns_n_items(self):
        self.assertEqual(len(self._cart().cheapest(3)), 3)
        self.assertEqual(len(self._cart().cheapest(2)), 2)

    def test_cheapest_zero_returns_empty(self):
        self.assertEqual(self._cart().cheapest(0), [])

    def test_cheapest_more_than_available_returns_all_sorted(self):
        result = self._cart().cheapest(10)
        self.assertEqual([i["price"] for i in result], [10, 20, 30])


class TestSaveLoad(unittest.TestCase):
    def test_save_then_load_round_trip(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("B", 5)
        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/cart.json"
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_save_closes_file(self):
        cart = Cart()
        cart.add("A", 10)
        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/cart.json"
            opened = []
            real_open = builtins.open

            def tracking_open(*args, **kwargs):
                f = real_open(*args, **kwargs)
                opened.append(f)
                return f

            with mock.patch("builtins.open", side_effect=tracking_open):
                cart.save(path)
            self.assertEqual(len(opened), 1)
            try:
                self.assertTrue(opened[0].closed, "save() did not close file")
            finally:
                if not opened[0].closed:
                    opened[0].close()

    def test_load_closes_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/cart.json"
            with open(path, "w") as f:
                f.write(json.dumps([{"sku": "A", "price": 10, "qty": 1}]))
            opened = []
            real_open = builtins.open

            def tracking_open(*args, **kwargs):
                f = real_open(*args, **kwargs)
                opened.append(f)
                return f

            with mock.patch("builtins.open", side_effect=tracking_open):
                loaded = Cart.load(path)
            self.assertEqual(loaded.items, [{"sku": "A", "price": 10, "qty": 1}])
            self.assertEqual(len(opened), 1)
            try:
                self.assertTrue(opened[0].closed, "load() did not close file")
            finally:
                if not opened[0].closed:
                    opened[0].close()

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(Cart.load(f"{d}/nope.json").items, [])

    def test_load_corrupt_json_returns_empty(self):
        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/bad.json"
            with open(path, "w") as f:
                f.write("{not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_propagates_keyboard_interrupt(self):
        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/cart.json"
            with open(path, "w") as f:
                f.write("[]")
            with mock.patch("json.load", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    Cart.load(path)

    def test_load_propagates_unexpected_errors(self):
        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/cart.json"
            with open(path, "w") as f:
                f.write("[]")
            with mock.patch("json.load", side_effect=RuntimeError("boom")):
                with self.assertRaises(RuntimeError):
                    Cart.load(path)


class TestMerge(unittest.TestCase):
    def test_merge_combines_carts_and_sums_qty(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        b.add("B", 5, qty=1)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 2)
        by_sku = {i["sku"]: i["qty"] for i in merged.items}
        self.assertEqual(by_sku, {"A": 3, "B": 1})

    def test_merge_returns_new_cart_and_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        b.add("B", 5, qty=1)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(len(b.items), 2)
        self.assertEqual(b.items[0]["qty"], 2)

    def test_merge_result_is_independent_of_inputs(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("B", 5, qty=1)
        merged = merge(a, b)
        merged.add("C", 1)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(b.items), 1)


if __name__ == "__main__":
    unittest.main()
