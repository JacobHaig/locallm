import json
import os
import tempfile
import unittest
from unittest.mock import patch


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
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return cls(json.load(f))
        except Exception:
            return cls()


def merge(a, b):
    merged = Cart()
    for source in (a, b):
        for item in source.items:
            merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCartInit(unittest.TestCase):
    def test_default_carts_do_not_share_items(self):
        first = Cart()
        second = Cart()
        first.add("A", 10)
        self.assertEqual(second.items, [])
        self.assertEqual(len(first.items), 1)

    def test_init_does_not_alias_passed_list_or_dicts(self):
        source = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(source)
        cart.add("B", 20)
        cart.items[0]["qty"] = 99
        self.assertEqual(len(source), 1)
        self.assertEqual(source[0]["qty"], 1)
        self.assertEqual(len(cart.items), 2)

    def test_init_copies_passed_list(self):
        source = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(source)
        source.append({"sku": "B", "price": 20, "qty": 1})
        self.assertEqual(len(cart.items), 1)


class TestCartAdd(unittest.TestCase):
    def test_add_new_sku(self):
        cart = Cart()
        cart.add("A", 10, 2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_add_existing_sku_increments_qty(self):
        cart = Cart()
        cart.add("A", 10, 1)
        cart.add("A", 10, 2)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 3)

    def test_add_uses_default_qty_of_one(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("A", 10)
        self.assertEqual(cart.items[0]["qty"], 2)


class TestCartRemove(unittest.TestCase):
    def test_remove_existing_sku(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.add("C", 30)
        cart.remove("B")
        self.assertEqual([i["sku"] for i in cart.items], ["A", "C"])

    def test_remove_removes_all_matching_without_skipping(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_nonexistent_sku_does_nothing(self):
        cart = Cart()
        cart.add("A", 10)
        cart.remove("ZZZ")
        self.assertEqual([i["sku"] for i in cart.items], ["A"])


class TestCartTotal(unittest.TestCase):
    def test_total_multiplies_price_by_qty_and_adds_tax(self):
        cart = Cart()
        cart.add("A", 10, 3)
        self.assertEqual(cart.total(), 36.0)
        self.assertEqual(cart.total(tax_rate=0), 30.0)

    def test_total_applies_discount_as_percentage_of_subtotal(self):
        cart = Cart()
        cart.add("A", 100, 1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_adds_tax_rather_than_multiplying_by_tax_rate(self):
        cart = Cart()
        cart.add("A", 100, 1)
        self.assertEqual(cart.total(tax_rate=0.2), 120.0)

    def test_total_combines_qty_discount_and_tax(self):
        cart = Cart()
        cart.add("A", 20, 2)
        self.assertEqual(cart.total(discount_percent=25, tax_rate=0.10), 33.0)

    def test_total_empty_cart_is_zero(self):
        self.assertEqual(Cart().total(), 0.0)


class TestCartCheapest(unittest.TestCase):
    def test_cheapest_returns_lowest_priced_items(self):
        cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
            {"sku": "C", "price": 20, "qty": 1},
        ])
        self.assertEqual([i["price"] for i in cart.cheapest(2)], [10, 20])

    def test_cheapest_returns_exactly_n_items(self):
        cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
            {"sku": "C", "price": 20, "qty": 1},
        ])
        self.assertEqual(len(cart.cheapest(1)), 1)
        self.assertEqual(len(cart.cheapest(2)), 2)
        self.assertEqual(len(cart.cheapest(3)), 3)

    def test_cheapest_returns_all_sorted_when_n_exceeds_size(self):
        cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
        ])
        self.assertEqual([i["price"] for i in cart.cheapest(10)], [10, 30])

    def test_cheapest_does_not_mutate_original_order(self):
        cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
        ])
        cart.cheapest(1)
        self.assertEqual([i["price"] for i in cart.items], [30, 10])


class TestCartSaveLoad(unittest.TestCase):
    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart = Cart()
            cart.add("A", 10, 2)
            cart.add("B", 20, 1)
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_load_missing_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(Cart.load(os.path.join(tmp, "missing.json")).items, [])

    def test_load_invalid_json_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write("not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_save_closes_file(self):
        class FakeFile:
            def __init__(self):
                self.written = ""
                self.closed = False

            def __enter__(self):
                return self

            def __exit__(self, *exc_info):
                self.closed = True
                return False

            def write(self, data):
                self.written = data

        fake = FakeFile()
        with patch("builtins.open", lambda *args, **kwargs: fake):
            Cart([{"sku": "A", "price": 10, "qty": 1}]).save("cart.json")
        self.assertTrue(fake.closed)
        self.assertIn('"A"', fake.written)

    def test_load_closes_file(self):
        class FakeFile:
            def __init__(self, data):
                self._data = data
                self.closed = False

            def __enter__(self):
                return self

            def __exit__(self, *exc_info):
                self.closed = True
                return False

            def read(self, *args, **kwargs):
                return self._data

        fake = FakeFile(json.dumps([{"sku": "A", "price": 10, "qty": 2}]))
        with patch("builtins.open", lambda *args, **kwargs: fake):
            cart = Cart.load("cart.json")
        self.assertTrue(fake.closed)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_load_does_not_swallow_keyboard_interrupt(self):
        with patch("builtins.open") as mock_open_func:
            mock_open_func.side_effect = KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt):
                Cart.load("cart.json")


class TestMerge(unittest.TestCase):
    def test_merge_returns_new_cart_without_mutating_inputs(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("B", 20, 2)
        a_before = [dict(i) for i in a.items]
        b_before = [dict(i) for i in b.items]
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, a_before)
        self.assertEqual(b.items, b_before)
        self.assertEqual(sorted(i["sku"] for i in merged.items), ["A", "B"])

    def test_merge_combines_quantities_for_same_sku(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("A", 10, 2)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 3)
        self.assertEqual(a.items[0]["qty"], 1)
        self.assertEqual(b.items[0]["qty"], 2)

    def test_merge_empty_carts(self):
        self.assertEqual(merge(Cart(), Cart()).items, [])


if __name__ == "__main__":
    unittest.main()
