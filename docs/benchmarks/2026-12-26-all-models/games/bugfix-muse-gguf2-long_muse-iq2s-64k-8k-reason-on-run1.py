import json
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch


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
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda i: i["price"])[:max(0, n)]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r") as f:
                return cls(json.load(f))
        except (OSError, ValueError):
            return cls()


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_default_items_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])
        self.assertEqual(len(c1.items), 1)

    def test_init_copies_input_list(self):
        items = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(items)
        cart.add("A", 10, 2)
        self.assertEqual(items[0]["qty"], 1)  # original dict not mutated
        items.append({"sku": "B", "price": 20, "qty": 1})
        self.assertEqual(len(cart.items), 1)  # cart not affected by external list

    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10, 2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_add_existing_increments_qty(self):
        cart = Cart()
        cart.add("A", 10, 2)
        cart.add("A", 10, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_remove_single_item(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.add("C", 30)
        cart.remove("B")
        self.assertEqual([i["sku"] for i in cart.items], ["A", "C"])

    def test_remove_removes_all_duplicates(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B"])

    def test_remove_missing_does_nothing(self):
        cart = Cart()
        cart.add("A", 10)
        cart.remove("X")
        self.assertEqual(len(cart.items), 1)

    def test_total_uses_qty(self):
        cart = Cart()
        cart.add("A", 10, 2)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 20.0)

    def test_total_discount_is_percent_of_subtotal(self):
        cart = Cart()
        cart.add("A", 100, 1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_adds_tax(self):
        cart = Cart()
        cart.add("A", 100, 1)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_total_combined_qty_discount_and_tax(self):
        cart = Cart()
        cart.add("A", 50, 2)  # subtotal 100, -10% = 90, +20% tax = 108
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 108.0)

    def test_cheapest_returns_cheapest_first(self):
        cart = Cart()
        cart.add("A", 30)
        cart.add("B", 10)
        cart.add("C", 20)
        self.assertEqual([i["price"] for i in cart.cheapest(2)], [10, 20])

    def test_cheapest_returns_exactly_n(self):
        cart = Cart()
        cart.add("A", 30)
        cart.add("B", 10)
        cart.add("C", 20)
        self.assertEqual(len(cart.cheapest(1)), 1)
        self.assertEqual(cart.cheapest(1)[0]["price"], 10)
        self.assertEqual(len(cart.cheapest(3)), 3)
        self.assertEqual(cart.cheapest(0), [])

    def test_save_and_load_roundtrip(self):
        cart = Cart()
        cart.add("A", 10, 2)
        cart.add("B", 20, 1)
        with tempfile.NamedTemporaryFile(delete=False, mode="w") as f:
            path = f.name
        cart.save(path)
        loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)
        os.remove(path)

    def test_save_closes_file(self):
        cart = Cart()
        cart.add("A", 10, 2)
        mock_file = MagicMock()
        mock_file.__enter__.return_value = mock_file
        with patch("builtins.open", return_value=mock_file):
            cart.save("dummy.json")
        mock_file.__exit__.assert_called_once()
        mock_file.write.assert_called_once()

    def test_load_closes_file(self):
        mock_file = MagicMock()
        mock_file.__enter__.return_value = mock_file
        with patch("builtins.open", return_value=mock_file), patch("json.load", return_value=[]):
            result = Cart.load("dummy.json")
        self.assertEqual(result.items, [])
        mock_file.__exit__.assert_called_once()

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as d:
            missing = os.path.join(d, "nope.json")
            self.assertEqual(Cart.load(missing).items, [])

    def test_load_invalid_json_returns_empty(self):
        with tempfile.NamedTemporaryFile(delete=False, mode="w") as f:
            f.write("not json")
            path = f.name
        self.assertEqual(Cart.load(path).items, [])
        os.remove(path)

    def test_load_propagates_unexpected_exception(self):
        with patch("builtins.open"), patch("json.load", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                Cart.load("dummy.json")

    def test_merge_does_not_mutate_a(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("A", 10, 2)
        b.add("B", 20, 1)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "A", "price": 10, "qty": 2}, {"sku": "B", "price": 20, "qty": 1}])
        self.assertEqual(merged.items, [{"sku": "A", "price": 10, "qty": 3}, {"sku": "B", "price": 20, "qty": 1}])

    def test_merge_returns_new_cart(self):
        a = Cart()
        a.add("A", 10)
        b = Cart()
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertEqual(merged.items, a.items)


if __name__ == "__main__":
    unittest.main()
