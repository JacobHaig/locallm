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
            self.items = [dict(item) for item in items]

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.items, f)

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return cls(json.load(f))
        except (FileNotFoundError, json.JSONDecodeError):
            return cls()


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCartInit(unittest.TestCase):
    def test_default_carts_are_independent(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])
        self.assertEqual(len(c1.items), 1)

    def test_passed_list_is_not_aliased(self):
        items = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(items)
        items.append({"sku": "B", "price": 20, "qty": 1})
        items[0]["qty"] = 999
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])


class TestAdd(unittest.TestCase):
    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_add_existing_sku_accumulates_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=1)
        cart.add("A", 10, qty=2)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 3)

    def test_add_default_qty(self):
        cart = Cart()
        cart.add("A", 10)
        self.assertEqual(cart.items[0]["qty"], 1)


class TestRemove(unittest.TestCase):
    def test_remove_existing(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.add("C", 30)
        cart.remove("B")
        self.assertEqual([i["sku"] for i in cart.items], ["A", "C"])

    def test_remove_first_item(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B"])

    def test_remove_all_duplicates(self):
        # Catches mutation-during-iteration: removing the first entry
        # shifts the list, so the second duplicate would be skipped.
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_missing_sku(self):
        cart = Cart()
        cart.add("A", 10)
        cart.remove("Z")
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])


class TestTotal(unittest.TestCase):
    def test_total_includes_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=3)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 30.0)

    def test_discount_is_percentage_of_subtotal(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)

    def test_tax_is_added_not_multiplied(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_total_combined(self):
        cart = Cart()
        cart.add("A", 100, qty=2)  # subtotal 200
        # 20% discount -> 160, 10% tax -> 176
        self.assertEqual(cart.total(discount_percent=20, tax_rate=0.1), 176.0)

    def test_empty_cart_total(self):
        self.assertEqual(Cart().total(), 0.0)


class TestCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart()
        self.cart.add("expensive", 30)
        self.cart.add("cheap", 10)
        self.cart.add("mid", 20)

    def test_cheapest_returns_lowest_first(self):
        result = self.cart.cheapest(3)
        self.assertEqual([i["price"] for i in result], [10, 20, 30])

    def test_cheapest_returns_n_items(self):
        self.assertEqual(len(self.cart.cheapest(2)), 2)
        self.assertEqual(len(self.cart.cheapest(1)), 1)
        self.assertEqual(self.cart.cheapest(1)[0]["price"], 10)

    def test_cheapest_n_exceeds_length(self):
        self.assertEqual(len(self.cart.cheapest(10)), 3)


class TestSaveLoad(unittest.TestCase):
    def test_save_and_load_round_trip(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("B", 20, qty=1)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "nope.json")
            self.assertEqual(Cart.load(missing).items, [])

    def test_load_invalid_json_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("{not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_unexpected_errors(self):
        # A directory is not FileNotFoundError/JSONDecodeError, so it
        # must propagate rather than return an empty cart.
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(OSError):
                Cart.load(tmp)

    def test_save_closes_file(self):
        mock_file = mock.MagicMock()
        mock_file.__enter__.return_value = mock_file
        with mock.patch("builtins.open", return_value=mock_file) as mock_open:
            Cart([{"sku": "A", "price": 10, "qty": 1}]).save("dummy.json")
            mock_open.assert_called()
            mock_file.__exit__.assert_called()

    def test_load_closes_file(self):
        mock_file = mock.MagicMock()
        mock_file.__enter__.return_value = mock_file
        with mock.patch("builtins.open", return_value=mock_file), \
             mock.patch("json.load", return_value=[{"sku": "A", "price": 10, "qty": 1}]) as mock_load:
            loaded = Cart.load("dummy.json")
            self.assertEqual(loaded.items, [{"sku": "A", "price": 10, "qty": 1}])
            mock_file.__exit__.assert_called()


class TestMerge(unittest.TestCase):
    def test_merge_returns_new_cart_and_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("B", 20, qty=2)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "B", "price": 20, "qty": 2}])
        self.assertEqual(sorted(i["sku"] for i in merged.items), ["A", "B"])

    def test_merge_accumulates_overlapping_sku(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        merged = merge(a, b)
        self.assertEqual(merged.items, [{"sku": "A", "price": 10, "qty": 3}])
        self.assertEqual(a.items[0]["qty"], 1)
        self.assertEqual(b.items[0]["qty"], 2)

    def test_modifying_merged_does_not_affect_originals(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([])
        merged = merge(a, b)
        merged.add("A", 10, qty=10)
        self.assertEqual(a.items[0]["qty"], 1)


if __name__ == "__main__":
    unittest.main()
