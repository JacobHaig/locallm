import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    def __init__(self, items=None):
        self.items = list(items) if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items[:] = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        if n <= 0:
            return []
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r") as f:
                data = json.load(f)
            if not isinstance(data, list):
                return cls()
            return cls(data)
        except (OSError, ValueError):
            return cls()


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_init_does_not_share_default_items(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 1.0, 1)
        self.assertEqual(c2.items, [])

    def test_init_copies_supplied_items(self):
        items = [{"sku": "A", "price": 1.0, "qty": 1}]
        c = Cart(items)
        c.add("B", 2.0, 1)
        self.assertEqual(items, [{"sku": "A", "price": 1.0, "qty": 1}])

    def test_add_new_item(self):
        c = Cart()
        c.add("A", 10.0, 2)
        self.assertEqual(c.items, [{"sku": "A", "price": 10.0, "qty": 2}])

    def test_add_existing_increments_qty(self):
        c = Cart()
        c.add("A", 10.0, 1)
        c.add("A", 10.0, 2)
        self.assertEqual(c.items, [{"sku": "A", "price": 10.0, "qty": 3}])

    def test_remove_does_not_skip_items(self):
        c = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "B", "price": 2.0, "qty": 1},
        ])
        c.remove("A")
        self.assertEqual(c.items, [{"sku": "B", "price": 2.0, "qty": 1}])

    def test_total_includes_qty(self):
        c = Cart()
        c.add("A", 10.0, 3)
        self.assertEqual(c.total(tax_rate=0.0), 30.0)

    def test_total_applies_discount_percent(self):
        c = Cart()
        c.add("A", 100.0, 1)
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.0), 90.0)

    def test_total_includes_tax(self):
        c = Cart()
        c.add("A", 100.0, 1)
        self.assertEqual(c.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_cheapest_returns_ascending(self):
        c = Cart()
        c.add("A", 5.0, 1)
        c.add("B", 2.0, 1)
        c.add("C", 8.0, 1)
        self.assertEqual([i["sku"] for i in c.cheapest(2)], ["B", "A"])

    def test_cheapest_returns_n_items(self):
        c = Cart()
        c.add("A", 5.0, 1)
        c.add("B", 2.0, 1)
        c.add("C", 8.0, 1)
        self.assertEqual(len(c.cheapest(3)), 3)

    def test_cheapest_with_zero_returns_empty(self):
        c = Cart()
        c.add("A", 5.0, 1)
        self.assertEqual(c.cheapest(0), [])

    def test_save_closes_file(self):
        c = Cart()
        mock_file = mock.MagicMock()
        mock_file.__enter__.return_value = mock_file

        def _exit(*args, **kwargs):
            mock_file.close()

        mock_file.__exit__.side_effect = _exit

        with mock.patch("builtins.open", return_value=mock_file):
            c.save("some-path")

        mock_file.close.assert_called_once()
        mock_file.write.assert_called_once()

    def test_load_returns_empty_for_missing_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "missing.json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_returns_empty_for_invalid_json(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write("not json")
            path = f.name
        try:
            c = Cart.load(path)
        finally:
            os.unlink(path)
        self.assertEqual(c.items, [])

    def test_load_returns_empty_for_non_list_json(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write(json.dumps({"sku": "A"}))
            path = f.name
        try:
            c = Cart.load(path)
        finally:
            os.unlink(path)
        self.assertEqual(c.items, [])

    def test_load_closes_file(self):
        mock_file = mock.MagicMock()
        mock_file.__enter__.return_value = mock_file

        def _exit(*args, **kwargs):
            mock_file.close()

        mock_file.__exit__.side_effect = _exit

        with mock.patch("builtins.open", return_value=mock_file), \
                mock.patch("json.load", return_value=[]):
            c = Cart.load("some-path")

        self.assertEqual(c.items, [])
        mock_file.close.assert_called_once()

    def test_load_does_not_catch_unrelated_exceptions(self):
        with mock.patch("builtins.open", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                Cart.load("some-path")

    def test_merge_does_not_mutate_first_cart(self):
        a = Cart()
        a.add("A", 10.0, 1)
        b = Cart()
        b.add("A", 10.0, 1)
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10.0, "qty": 1}])
        self.assertEqual(merged.items, [{"sku": "A", "price": 10.0, "qty": 2}])

    def test_merge_returns_new_cart(self):
        a = Cart()
        b = Cart()
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)

    def test_merge_combines_new_and_existing_items(self):
        a = Cart()
        a.add("A", 10.0, 1)
        b = Cart()
        b.add("B", 20.0, 2)
        merged = merge(a, b)
        self.assertEqual(
            merged.items,
            [
                {"sku": "A", "price": 10.0, "qty": 1},
                {"sku": "B", "price": 20.0, "qty": 2},
            ],
        )


if __name__ == "__main__":
    unittest.main()
