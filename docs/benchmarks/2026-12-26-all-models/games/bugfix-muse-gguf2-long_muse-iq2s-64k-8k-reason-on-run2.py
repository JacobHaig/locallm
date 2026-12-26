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
        return sorted(self.items, key=lambda i: i["price"], reverse=False)[:n]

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


class TestInit(unittest.TestCase):
    def test_default_carts_do_not_share_items(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])
        self.assertEqual(len(c1.items), 1)

    def test_init_copies_input_list_and_dicts(self):
        source = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(source)
        cart.add("B", 20)
        cart.add("A", 10, qty=2)
        self.assertIsNot(cart.items, source)
        self.assertEqual(len(source), 1)
        self.assertEqual(source[0]["qty"], 1)


class TestAdd(unittest.TestCase):
    def test_add_existing_increments_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("A", 10, qty=3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20, qty=2)
        self.assertEqual(
            cart.items,
            [{"sku": "A", "price": 10, "qty": 1},
             {"sku": "B", "price": 20, "qty": 2}],
        )


class TestRemove(unittest.TestCase):
    def test_remove_single(self):
        cart = Cart([{"sku": "A", "price": 1, "qty": 1},
                     {"sku": "B", "price": 2, "qty": 1}])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 2, "qty": 1}])

    def test_remove_all_consecutive_duplicates(self):
        cart = Cart([{"sku": "A", "price": 1, "qty": 1},
                     {"sku": "A", "price": 1, "qty": 2},
                     {"sku": "B", "price": 2, "qty": 1}])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 2, "qty": 1}])

    def test_remove_missing_leaves_cart_unchanged(self):
        cart = Cart([{"sku": "A", "price": 1, "qty": 1}])
        cart.remove("Z")
        self.assertEqual(cart.items, [{"sku": "A", "price": 1, "qty": 1}])


class TestTotal(unittest.TestCase):
    def test_total_uses_qty(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 3}])
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 30.0)

    def test_total_discount_is_percent_of_subtotal(self):
        cart = Cart([{"sku": "A", "price": 100, "qty": 1}])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_adds_tax(self):
        cart = Cart([{"sku": "A", "price": 100, "qty": 1}])
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_total_combined(self):
        cart = Cart([{"sku": "A", "price": 50, "qty": 2}])
        # 100 * 0.8 * 1.1 = 88.0
        self.assertEqual(cart.total(discount_percent=20, tax_rate=0.1), 88.0)


class TestCheapest(unittest.TestCase):
    def test_cheapest_returns_lowest_first(self):
        cart = Cart([{"sku": "A", "price": 30, "qty": 1},
                     {"sku": "B", "price": 10, "qty": 1},
                     {"sku": "C", "price": 20, "qty": 1}])
        result = cart.cheapest(2)
        self.assertEqual([i["price"] for i in result], [10, 20])

    def test_cheapest_returns_exactly_n(self):
        cart = Cart([{"sku": "A", "price": 30, "qty": 1},
                     {"sku": "B", "price": 10, "qty": 1},
                     {"sku": "C", "price": 20, "qty": 1}])
        self.assertEqual(len(cart.cheapest(1)), 1)
        self.assertEqual(len(cart.cheapest(2)), 2)
        self.assertEqual(len(cart.cheapest(3)), 3)

    def test_cheapest_zero_returns_empty(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(cart.cheapest(0), [])


class TestSaveLoad(unittest.TestCase):
    def test_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart = Cart([{"sku": "A", "price": 10, "qty": 2}])
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_load_missing_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = Cart.load(os.path.join(tmp, "missing.json"))
            self.assertEqual(loaded.items, [])

    def test_load_corrupt_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with open(path, "w") as f:
                f.write("not json")
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, [])

    def test_load_propagates_unexpected_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with open(path, "w") as f:
                f.write("[]")
            with patch("json.load", side_effect=RuntimeError("boom")):
                with self.assertRaises(RuntimeError):
                    Cart.load(path)

    def test_save_closes_file(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 1}])
        fake_file = MagicMock()
        fake_file.__enter__.return_value = fake_file
        with patch("builtins.open", return_value=fake_file) as mock_open:
            cart.save("fake.json")
        mock_open.assert_called_once_with("fake.json", "w")
        fake_file.write.assert_called_once()
        fake_file.__exit__.assert_called_once()

    def test_load_closes_file(self):
        fake_file = MagicMock()
        fake_file.__enter__.return_value = fake_file
        with patch("builtins.open", return_value=fake_file) as mock_open, \
             patch("json.load", return_value=[{"sku": "X", "price": 1, "qty": 1}]) as mock_load:
            loaded = Cart.load("fake.json")
        self.assertEqual(loaded.items, [{"sku": "X", "price": 1, "qty": 1}])
        mock_open.assert_called_once_with("fake.json", "r")
        fake_file.__exit__.assert_called_once()


class TestMerge(unittest.TestCase):
    def test_merge_does_not_mutate_inputs(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 2}])
        b = Cart([{"sku": "B", "price": 20, "qty": 1}])
        original_a = [dict(i) for i in a.items]
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertEqual(a.items, original_a)
        self.assertEqual(len(merged.items), 2)

    def test_merge_sums_quantities(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 2}])
        b = Cart([{"sku": "A", "price": 10, "qty": 3}])
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 5)
        self.assertEqual(a.items[0]["qty"], 2)


if __name__ == "__main__":
    unittest.main()
