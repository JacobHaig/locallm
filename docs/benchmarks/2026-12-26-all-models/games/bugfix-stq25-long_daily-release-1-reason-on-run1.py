import json


class Cart:
    def __init__(self, items=None):
        # Bug 1: no shared mutable default, and copy the caller's items.
        self.items = [dict(i) for i in items] if items else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                # Bug 2: accumulate the quantity instead of overwriting it.
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Bug 3: rebuild the list instead of mutating it mid-iteration.
        self.items = [i for i in self.items if i["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        # Bug 4: account for quantities.
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        # Bug 5: discount is a percentage *of the subtotal*.
        discounted = subtotal - subtotal * discount_percent / 100
        # Bug 6: return price + tax, not just the tax.
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        # Bug 7: ascending order, and keep n items (not n - 1).
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        # Bug 8: use a context manager so the file is flushed and closed.
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        # Bug 9: close the file and only catch the expected failures.
        try:
            with open(path) as f:
                return cls(json.load(f))
        except (OSError, ValueError):
            return cls()


def merge(a, b):
    # Bug 10: build a new cart instead of mutating/returning `a`.
    merged = Cart([dict(i) for i in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


import os
import tempfile
import unittest
from unittest import mock


class TestCartConstruction(unittest.TestCase):
    def test_default_items_are_not_shared_between_instances(self):
        a, b, c = Cart(), Cart(), Cart()
        a.add("A", 1.0)
        a.add("B", 2.0)
        self.assertEqual(b.items, [])
        self.assertEqual(c.items, [])

    def test_constructor_copies_given_items(self):
        items = [{"sku": "A", "price": 1.0, "qty": 1}]
        cart = Cart(items)
        cart.add("A", 1.0, 5)
        self.assertEqual(cart.items[0]["qty"], 6)
        self.assertEqual(items[0]["qty"], 1)


class TestAdd(unittest.TestCase):
    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 5.0, 2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 5.0, "qty": 2}])

    def test_add_existing_sku_accumulates_quantity(self):
        cart = Cart()
        cart.add("A", 5.0, 2)
        cart.add("A", 5.0, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_add_defaults_to_qty_one(self):
        cart = Cart()
        cart.add("A", 1.0)
        cart.add("A", 1.0)
        self.assertEqual(cart.items[0]["qty"], 2)


class TestRemove(unittest.TestCase):
    def test_remove_removes_every_match_without_skipping(self):
        cart = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "A", "price": 2.0, "qty": 1},
            {"sku": "B", "price": 3.0, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B"])

    def test_remove_middle_item(self):
        cart = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "B", "price": 2.0, "qty": 1},
            {"sku": "C", "price": 3.0, "qty": 1},
        ])
        cart.remove("B")
        self.assertEqual([i["sku"] for i in cart.items], ["A", "C"])

    def test_remove_missing_sku_is_a_noop(self):
        cart = Cart([{"sku": "A", "price": 1.0, "qty": 1}])
        cart.remove("Z")
        self.assertEqual(len(cart.items), 1)


class TestTotal(unittest.TestCase):
    def test_empty_cart_total(self):
        self.assertEqual(Cart().total(), 0.0)

    def test_total_uses_quantities(self):
        cart = Cart()
        cart.add("A", 10.0, 2)
        cart.add("B", 5.0, 1)
        self.assertEqual(cart.total(0, 0), 25.0)

    def test_total_applies_discount_as_percentage_of_subtotal(self):
        cart = Cart()
        cart.add("A", 100.0, 1)
        self.assertEqual(cart.total(10, 0), 90.0)

    def test_total_adds_tax_on_top_of_the_price(self):
        cart = Cart()
        cart.add("A", 100.0, 1)
        self.assertEqual(cart.total(0, 0.2), 120.0)

    def test_total_with_discount_and_tax(self):
        cart = Cart()
        cart.add("A", 100.0, 2)
        self.assertEqual(cart.total(10, 0.1), 198.0)

    def test_total_is_rounded_to_two_decimals(self):
        cart = Cart()
        cart.add("A", 10.0, 1)
        self.assertEqual(cart.total(33.333, 0), 6.67)


class TestCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart([
            {"sku": "A", "price": 30.0, "qty": 1},
            {"sku": "B", "price": 10.0, "qty": 1},
            {"sku": "C", "price": 20.0, "qty": 1},
        ])

    def test_cheapest_returns_n_cheapest_items(self):
        self.assertEqual([i["sku"] for i in self.cart.cheapest(2)], ["B", "C"])

    def test_cheapest_returns_all_when_n_equals_len(self):
        self.assertEqual(
            [i["sku"] for i in self.cart.cheapest(3)], ["B", "C", "A"]
        )

    def test_cheapest_returns_empty_list_for_zero(self):
        self.assertEqual(self.cart.cheapest(0), [])


class TestSaveLoad(unittest.TestCase):
    def test_save_writes_serialisable_json(self):
        cart = Cart()
        cart.add("A", 1.5, 2)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            cart.save(path)
            with open(path) as f:
                data = json.load(f)
        self.assertEqual(data, [{"sku": "A", "price": 1.5, "qty": 2}])

    def test_save_closes_the_file_handle(self):
        cart = Cart()
        cart.add("A", 1.25, 2)
        opened = []

        class FakeFile:
            def __init__(self, path, mode):
                self.path = path
                self.mode = mode
                self.closed = False
                self.written = []
                opened.append(self)

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                self.close()
                return False

            def write(self, data):
                self.written.append(data)

            def close(self):
                self.closed = True

        with mock.patch("builtins.open", FakeFile):
            cart.save("cart.json")

        self.assertEqual(len(opened), 1)
        self.assertTrue(opened[0].closed)
        self.assertEqual("".join(opened[0].written), json.dumps(cart.items))

    def test_load_round_trips_a_saved_cart(self):
        cart = Cart()
        cart.add("A", 1.5, 2)
        cart.add("B", 7.25, 1)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)
        self.assertEqual(loaded.total(0, 0), cart.total(0, 0))

    def test_load_returns_empty_cart_for_missing_file(self):
        self.assertEqual(Cart.load("/no/such/dir/cart.json").items, [])

    def test_load_returns_empty_cart_for_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            with open(path, "w") as f:
                f.write("this is not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_unexpected_errors(self):
        with mock.patch("builtins.open", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load("cart.json")


class TestMerge(unittest.TestCase):
    def setUp(self):
        self.a = Cart()
        self.a.add("A", 1.0, 1)
        self.b = Cart()
        self.b.add("B", 2.0, 1)

    def test_merge_does_not_mutate_or_return_either_input(self):
        merged = merge(self.a, self.b)
        self.assertIsNot(merged, self.a)
        self.assertIsNot(merged, self.b)
        self.assertEqual([i["sku"] for i in self.a.items], ["A"])
        self.assertEqual([i["sku"] for i in self.b.items], ["B"])

    def test_merge_contains_items_from_both_carts(self):
        merged = merge(self.a, self.b)
        self.assertEqual(
            sorted(i["sku"] for i in merged.items), ["A", "B"]
        )

    def test_merge_accumulates_quantity_for_shared_sku(self):
        b = Cart()
        b.add("A", 1.0, 4)
        merged = merge(self.a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 5)

    def test_merge_result_is_independent_of_inputs(self):
        merged = merge(self.a, Cart())
        merged.add("A", 1.0, 10)
        self.assertEqual(self.a.items[0]["qty"], 1)
        self.assertEqual(merged.total(0, 0), 11.0)


if __name__ == "__main__":
    unittest.main()
