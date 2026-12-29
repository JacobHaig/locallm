import json
import os
import tempfile
import unittest
from unittest.mock import patch


class Cart:
    def __init__(self, items=None):
        self.items = [] if items is None else [dict(item) for item in items]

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
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestInit(unittest.TestCase):
    def test_default_carts_are_independent(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 1)
        self.assertEqual(c2.items, [])
        self.assertEqual(len(c1.items), 1)

    def test_init_does_not_alias_caller_list(self):
        items = [{"sku": "A", "price": 1, "qty": 1}]
        cart = Cart(items)
        cart.add("B", 2)
        cart.add("A", 1, qty=10)
        self.assertEqual(items, [{"sku": "A", "price": 1, "qty": 1}])
        self.assertEqual(cart.items[0]["qty"], 11)
        self.assertEqual(len(cart.items), 2)


class TestAdd(unittest.TestCase):
    def test_add_accumulates_qty_for_existing_sku(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("A", 10, qty=3)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 5}])

    def test_add_new_sku(self):
        cart = Cart()
        cart.add("A", 10)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])


class TestRemove(unittest.TestCase):
    def test_remove_removes_all_matching_and_keeps_others(self):
        cart = Cart([
            {"sku": "A", "price": 1, "qty": 1},
            {"sku": "A", "price": 1, "qty": 1},
            {"sku": "B", "price": 2, "qty": 1},
            {"sku": "A", "price": 1, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 2, "qty": 1}])

    def test_remove_missing_sku_is_noop(self):
        cart = Cart([{"sku": "A", "price": 1, "qty": 1}])
        cart.remove("Z")
        self.assertEqual(cart.items, [{"sku": "A", "price": 1, "qty": 1}])


class TestTotal(unittest.TestCase):
    def test_total_multiplies_price_by_qty(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 3}])
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 30.0)

    def test_total_applies_discount_as_percentage_of_subtotal(self):
        cart = Cart([{"sku": "A", "price": 100, "qty": 1}])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_adds_tax_instead_of_multiplying_by_tax_rate(self):
        cart = Cart([{"sku": "A", "price": 100, "qty": 1}])
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_total_combines_qty_discount_and_tax(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 2}])
        self.assertEqual(cart.total(discount_percent=25, tax_rate=0.2), 18.0)


class TestCheapest(unittest.TestCase):
    def test_cheapest_returns_least_expensive_first(self):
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
            {"sku": "D", "price": 40, "qty": 1},
        ])
        self.assertEqual(len(cart.cheapest(1)), 1)
        self.assertEqual(len(cart.cheapest(3)), 3)
        self.assertEqual(len(cart.cheapest(4)), 4)
        self.assertEqual([i["price"] for i in cart.cheapest(3)], [10, 20, 30])


class TestSaveLoad(unittest.TestCase):
    def test_save_writes_complete_file_and_roundtrips(self):
        cart = Cart([{"sku": "A", "price": 1, "qty": 2}, {"sku": "B", "price": 2, "qty": 1}])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            with open(path, "r") as f:
                self.assertEqual(json.load(f), cart.items)
            self.assertEqual(Cart.load(path).items, cart.items)

    def test_save_closes_file(self):
        with patch("builtins.open") as mock_open:
            mock_file = mock_open.return_value.__enter__.return_value
            cart = Cart([{"sku": "A", "price": 1, "qty": 1}])
            cart.save("dummy.json")
            mock_open.assert_called_once_with("dummy.json", "w")
            mock_file.write.assert_called_once()
            mock_open.return_value.__exit__.assert_called_once()

    def test_load_closes_file(self):
        with patch("builtins.open") as mock_open:
            mock_file = mock_open.return_value.__enter__.return_value
            mock_file.read.return_value = json.dumps([{"sku": "A", "price": 1, "qty": 1}])
            cart = Cart.load("dummy.json")
            self.assertEqual(cart.items, [{"sku": "A", "price": 1, "qty": 1}])
            mock_open.return_value.__exit__.assert_called_once()

    def test_load_missing_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(Cart.load(os.path.join(tmp, "missing.json")).items, [])

    def test_load_corrupt_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("{ not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_keyboard_interrupt(self):
        with patch("builtins.open", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load("dummy.json")


class TestMerge(unittest.TestCase):
    def test_merge_does_not_mutate_inputs(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([{"sku": "B", "price": 20, "qty": 2}])
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "B", "price": 20, "qty": 2}])
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 20, "qty": 2},
        ])

    def test_merge_accumulates_duplicate_skus(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([{"sku": "A", "price": 10, "qty": 2}])
        merged = merge(a, b)
        self.assertEqual(merged.items, [{"sku": "A", "price": 10, "qty": 3}])


if __name__ == "__main__":
    unittest.main()
