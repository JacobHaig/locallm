import json
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch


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
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path) as f:
                return cls(json.load(f))
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return cls()


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCartInit(unittest.TestCase):
    def test_default_carts_do_not_share_items(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10, 1)
        self.assertEqual(c2.items, [])
        self.assertEqual(c1.items, [{"sku": "A", "price": 10, "qty": 1}])

    def test_init_copies_passed_items(self):
        initial = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(initial)
        cart.add("B", 5, 1)
        self.assertEqual(len(initial), 1)
        cart.add("A", 10, 2)
        self.assertEqual(initial[0]["qty"], 1)
        self.assertEqual(cart.items[0]["qty"], 3)


class TestCartAdd(unittest.TestCase):
    def test_add_new_sku(self):
        cart = Cart()
        cart.add("A", 10)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])

    def test_add_accumulates_qty_for_existing_sku(self):
        cart = Cart()
        cart.add("A", 10, 2)
        cart.add("A", 10, 3)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 5}])

    def test_add_same_sku_twice_with_default_qty(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("A", 10)
        self.assertEqual(cart.items[0]["qty"], 2)


class TestCartRemove(unittest.TestCase):
    def test_remove_existing_sku(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 5, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 5, "qty": 1}])

    def test_remove_all_duplicate_skus(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 5, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 5, "qty": 1}])

    def test_remove_missing_sku_leaves_cart_unchanged(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 1}])
        cart.remove("Z")
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])


class TestCartTotal(unittest.TestCase):
    def test_total_includes_qty(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 5, "qty": 1},
        ])
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 25.0)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 30.0)

    def test_total_applies_tax(self):
        cart = Cart([{"sku": "A", "price": 100, "qty": 1}])
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 100.0)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.1), 110.0)

    def test_total_applies_discount_percent(self):
        cart = Cart([{"sku": "A", "price": 100, "qty": 1}])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)
        self.assertEqual(cart.total(discount_percent=25, tax_rate=0), 75.0)
        self.assertEqual(cart.total(discount_percent=100, tax_rate=0), 0.0)

    def test_total_combines_discount_and_tax(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 5, "qty": 1},
        ])
        self.assertEqual(cart.total(discount_percent=20, tax_rate=0.2), 24.0)


class TestCartCheapest(unittest.TestCase):
    def test_cheapest_returns_lowest_prices_first(self):
        cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
            {"sku": "C", "price": 20, "qty": 1},
        ])
        result = cart.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["B", "C"])
        self.assertEqual([i["price"] for i in result], [10, 20])

    def test_cheapest_returns_exactly_n_items(self):
        cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
            {"sku": "C", "price": 20, "qty": 1},
        ])
        self.assertEqual(len(cart.cheapest(1)), 1)
        self.assertEqual(len(cart.cheapest(2)), 2)
        self.assertEqual(len(cart.cheapest(3)), 3)
        self.assertEqual(cart.cheapest(1)[0]["sku"], "B")


class TestCartSaveLoad(unittest.TestCase):
    def test_save_and_load_round_trip(self):
        cart = Cart()
        cart.add("A", 10, 2)
        cart.add("B", 5, 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_save_closes_file(self):
        mock_file = MagicMock()
        mock_file.__enter__.return_value = mock_file
        with patch("builtins.open", return_value=mock_file):
            cart = Cart([{"sku": "A", "price": 10, "qty": 1}])
            cart.save("dummy.json")
        mock_file.__enter__.assert_called()
        mock_file.__exit__.assert_called()
        mock_file.write.assert_called_once()

    def test_load_closes_file(self):
        mock_file = MagicMock()
        mock_file.__enter__.return_value = mock_file
        with patch("builtins.open", return_value=mock_file), patch(
            "json.load", return_value=[{"sku": "A", "price": 10, "qty": 1}]
        ):
            loaded = Cart.load("dummy.json")
        self.assertEqual(loaded.items, [{"sku": "A", "price": 10, "qty": 1}])
        mock_file.__enter__.assert_called()
        mock_file.__exit__.assert_called()

    def test_load_missing_file_returns_empty_cart(self):
        loaded = Cart.load(os.path.join(tempfile.gettempdir(), "no_such_cart.json"))
        self.assertEqual(loaded.items, [])

    def test_load_corrupt_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("{not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_propagates_unexpected_exceptions(self):
        mock_file = MagicMock()
        mock_file.__enter__.return_value = mock_file
        with patch("builtins.open", return_value=mock_file), patch(
            "json.load", side_effect=RuntimeError("boom")
        ):
            with self.assertRaises(RuntimeError):
                Cart.load("dummy.json")


class TestMerge(unittest.TestCase):
    def test_merge_does_not_mutate_inputs(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([{"sku": "B", "price": 5, "qty": 2}])
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "B", "price": 5, "qty": 2}])
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 5, "qty": 2},
        ])

    def test_merge_accumulates_qty_for_same_sku(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([{"sku": "A", "price": 10, "qty": 2}])
        merged = merge(a, b)
        self.assertEqual(merged.items, [{"sku": "A", "price": 10, "qty": 3}])
        self.assertEqual(a.items[0]["qty"], 1)
        self.assertEqual(b.items[0]["qty"], 2)


if __name__ == "__main__":
    unittest.main()
