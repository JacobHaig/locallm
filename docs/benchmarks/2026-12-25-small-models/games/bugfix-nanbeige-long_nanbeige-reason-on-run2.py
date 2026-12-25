import json
import os
import tempfile
import unittest
from unittest.mock import patch


class Cart:
    def __init__(self, items=[]):
        # Copy both list and item dicts so defaults/inputs do not leak or alias.
        self.items = [dict(item) for item in items]

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                item["price"] = price
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100.0)
        total_with_tax = discounted * (1 + tax_rate)
        return round(total_with_tax, 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding="utf-8") as f:
            items = json.load(f)
        return cls(items)


def merge(a, b):
    # Create an independent merged cart combining both inputs without mutating either.
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_default_items_are_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10, 2)
        self.assertEqual(c2.items, [])

    def test_add_accumulates_qty_and_updates_price(self):
        c = Cart()
        c.add("A", 10, 2)
        c.add("A", 10, 3)
        self.assertEqual(c.items, [{"sku": "A", "price": 10, "qty": 5}])
        c.add("A", 9, 1)
        self.assertEqual(c.items[0]["price"], 9)
        self.assertEqual(c.items[0]["qty"], 6)

    def test_remove_handles_duplicates_without_skipping(self):
        c = Cart()
        c.add("X", 10, 1)
        c.add("Y", 5, 1)
        c.add("X", 10, 2)
        c.remove("X")
        self.assertEqual([i["sku"] for i in c.items], ["Y"])
        c.remove("Z")
        self.assertEqual(len(c.items), 1)

    def test_total_includes_qty_discount_and_tax(self):
        c = Cart()
        c.add("A", 10, 2)
        c.add("B", 5, 3)

        expected = round((10 * 2 + 5 * 3) * (1 + 0.2), 2)
        self.assertEqual(c.total(), expected)

        expected_discount = round(
            (10 * 2 + 5 * 3) * (1 - 10 / 100) * (1 + 0.2), 2
        )
        self.assertEqual(c.total(discount_percent=10), expected_discount)

        expected_other = round(
            (10 * 2 + 5 * 3) * (1 - 20 / 100) * (1 + 0.1), 2
        )
        self.assertEqual(
            c.total(discount_percent=20, tax_rate=0.1), expected_other
        )

    def test_cheapest_returns_ascending_n_cheapest(self):
        c = Cart()
        c.add("a", 5, 1)
        c.add("b", 1, 1)
        c.add("c", 3, 1)
        c.add("d", 2, 1)

        self.assertEqual([i["sku"] for i in c.cheapest(2)], ["b", "d"])
        self.assertEqual([i["sku"] for i in c.cheapest(0)], [])
        self.assertEqual([i["sku"] for i in c.cheapest(10)], ["b", "d", "c", "a"])

    def test_save_and_load_roundtrip(self):
        c = Cart()
        c.add("A", 10, 2)
        c.add("B", 5, 1)

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)
            self.assertEqual(loaded.total(), c.total())

    @patch("builtins.open")
    def test_save_closes_file(self, mock_open):
        c = Cart()
        c.add("A", 1, 1)
        mock_file = mock_open.return_value.__enter__.return_value
        c.save("test.json")
        mock_file.close.assert_called_once()

    def test_load_propagates_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "missing.json")
            with self.assertRaises(FileNotFoundError):
                Cart.load(missing)

            bad = os.path.join(tmp, "bad.json")
            with open(bad, "w", encoding="utf-8") as f:
                f.write("{not valid json")
            with self.assertRaises(json.JSONDecodeError):
                Cart.load(bad)


class TestMerge(unittest.TestCase):
    def test_merge_combines_items_without_mutating_inputs(self):
        a = Cart()
        a.add("A", 10, 2)
        a.add("B", 5, 1)

        b = Cart()
        b.add("A", 10, 3)
        b.add("C", 7, 1)

        merged = merge(a, b)

        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual([i["sku"] for i in merged.items], ["A", "B", "C"])
        self.assertEqual(merged.items[0]["qty"], 5)
        self.assertEqual(merged.items[2]["sku"], "C")

        # Inputs remain unchanged and independent of merged cart.
        self.assertEqual(a.items[0]["qty"], 2)
        self.assertEqual(b.items[0]["qty"], 3)

        merged.add("A", 20, 1)
        self.assertEqual(a.items[0]["price"], 10)
        self.assertEqual(a.items[0]["qty"], 2)


if __name__ == "__main__":
    unittest.main()
