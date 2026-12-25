import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    def __init__(self, items=None):
        self.items = [] if items is None else items

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["price"] = price
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for index in range(len(self.items) - 1, -1, -1):
            if self.items[index]["sku"] == sku:
                self.items.pop(index)

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(item["price"] * item["qty"] for item in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        if n <= 0:
            return []
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path) as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            return cls()
        if not isinstance(data, list):
            return cls()
        return cls(data)


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.cart = Cart()

    def _path(self, name):
        return os.path.join(self.temp_dir.name, name)

    def test_default_items_are_not_shared(self):
        first = Cart()
        second = Cart()
        first.items.append({"sku": "A", "price": 1.0, "qty": 1})
        self.assertEqual(second.items, [])

    def test_add_new_item(self):
        self.cart.add("A", 10.0, 2)
        self.assertEqual(self.cart.items, [{"sku": "A", "price": 10.0, "qty": 2}])

    def test_add_existing_sku_increments_qty_and_updates_price(self):
        self.cart.add("A", 10.0, 2)
        self.cart.add("A", 11.0, 3)
        self.assertEqual(len(self.cart.items), 1)
        self.assertEqual(self.cart.items[0]["price"], 11.0)
        self.assertEqual(self.cart.items[0]["qty"], 5)

    def test_remove_removes_all_matching_items(self):
        self.cart = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "B", "price": 2.0, "qty": 1},
        ])
        self.cart.remove("A")
        self.assertEqual(self.cart.items, [{"sku": "B", "price": 2.0, "qty": 1}])

    def test_total_uses_qty_discount_and_tax(self):
        self.cart = Cart([
            {"sku": "A", "price": 10.0, "qty": 2},
            {"sku": "B", "price": 5.0, "qty": 1},
        ])
        self.assertEqual(self.cart.total(discount_percent=10, tax_rate=0.2), 27.0)
        self.assertEqual(self.cart.total(discount_percent=0, tax_rate=0.0), 25.0)

    def test_cheapest_returns_n_cheapest(self):
        self.cart = Cart([
            {"sku": "A", "price": 3.0, "qty": 1},
            {"sku": "B", "price": 1.0, "qty": 1},
            {"sku": "C", "price": 2.0, "qty": 1},
        ])
        self.assertEqual([item["sku"] for item in self.cart.cheapest(1)], ["B"])
        self.assertEqual([item["sku"] for item in self.cart.cheapest(2)], ["B", "C"])
        self.assertEqual([item["sku"] for item in self.cart.cheapest(0)], [])
        self.assertEqual([item["sku"] for item in self.cart.cheapest(10)], ["B", "C", "A"])

    def test_save_closes_file_and_writes_json(self):
        self.cart.add("A", 1.0, 1)
        with mock.patch("builtins.open") as mock_open:
            mock_open.return_value.__enter__.return_value = mock_open.return_value
            self.cart.save("cart.json")
            mock_open.assert_called_once_with("cart.json", "w")
            mock_open.return_value.__enter__.assert_called_once()
            mock_open.return_value.__exit__.assert_called_once()
            mock_open.return_value.write.assert_called_once()
            written = mock_open.return_value.write.call_args[0][0]
            self.assertEqual(json.loads(written), self.cart.items)

    def test_save_and_load_roundtrip(self):
        self.cart.add("A", 10.0, 2)
        path = self._path("cart.json")
        self.cart.save(path)
        loaded = Cart.load(path)
        self.assertEqual(loaded.items, self.cart.items)

    def test_load_closes_file(self):
        self.cart.add("A", 1.0, 1)
        with mock.patch("builtins.open") as mock_open:
            mock_open.return_value.__enter__.return_value = mock_open.return_value
            mock_open.return_value.read.return_value = json.dumps(self.cart.items)
            loaded = Cart.load("cart.json")
            mock_open.assert_called_once_with("cart.json")
            mock_open.return_value.__enter__.assert_called_once()
            mock_open.return_value.__exit__.assert_called_once()
            self.assertEqual(loaded.items, self.cart.items)

    def test_load_invalid_json_returns_empty(self):
        path = self._path("bad.json")
        with open(path, "w") as f:
            f.write("not json")
        self.assertEqual(Cart.load(path).items, [])

    def test_load_non_path_raises(self):
        with self.assertRaises(TypeError):
            Cart.load(123)

    def test_load_non_list_json_returns_empty(self):
        path = self._path("number.json")
        with open(path, "w") as f:
            f.write("123")
        self.assertEqual(Cart.load(path).items, [])

    def test_merge_does_not_mutate_carts_and_combines_items(self):
        a = Cart([{"sku": "A", "price": 10.0, "qty": 2}])
        b = Cart([{"sku": "A", "price": 10.0, "qty": 3}, {"sku": "B", "price": 5.0, "qty": 1}])
        original_a = [dict(item) for item in a.items]
        original_b = [dict(item) for item in b.items]

        merged = merge(a, b)

        self.assertIsNot(merged, a)
        self.assertEqual(a.items, original_a)
        self.assertEqual(b.items, original_b)
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10.0, "qty": 5},
            {"sku": "B", "price": 5.0, "qty": 1},
        ])


if __name__ == "__main__":
    unittest.main()
