import json
import unittest
from unittest.mock import patch, MagicMock


class Cart:
    def __init__(self, items=None):
        self.items = [] if items is None else list(items)

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items = [item for item in self.items if item["sku"] != sku]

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
        with open(path) as f:
            data = json.load(f)
        if isinstance(data, list):
            return cls(data)
        return cls()


def merge(a, b):
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_default_items_are_not_shared_between_instances(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("SKU-A", 10, 1)
        self.assertEqual(c2.items, [])

    def test_add_existing_sku_increments_quantity(self):
        c = Cart()
        c.add("SKU-A", 10, 2)
        c.add("SKU-A", 10, 3)
        self.assertEqual(len(c.items), 1)
        self.assertEqual(c.items[0]["qty"], 5)

    def test_add_existing_sku_without_qty_does_not_reset_quantity(self):
        c = Cart()
        c.add("SKU-A", 10, 5)
        c.add("SKU-A", 10)
        self.assertEqual(c.items[0]["qty"], 6)

    def test_remove_does_not_mutate_list_during_iteration(self):
        c = Cart()
        c.items = [
            {"sku": "A", "price": 1, "qty": 1},
            {"sku": "B", "price": 2, "qty": 1},
            {"sku": "C", "price": 3, "qty": 1},
        ]
        c.remove("B")
        self.assertEqual([i["sku"] for i in c.items], ["A", "C"])

    def test_remove_removes_all_matching_items(self):
        c = Cart()
        c.items = [
            {"sku": "A", "price": 1, "qty": 1},
            {"sku": "A", "price": 1, "qty": 1},
            {"sku": "A", "price": 1, "qty": 1},
        ]
        c.remove("A")
        self.assertEqual(c.items, [])

    def test_total_includes_quantity(self):
        c = Cart()
        c.add("SKU-A", 10, 3)
        self.assertEqual(c.total(tax_rate=0), 30)

    def test_total_applies_discount_as_percentage(self):
        c = Cart()
        c.add("SKU-A", 100, 1)
        self.assertEqual(c.total(discount_percent=10, tax_rate=0), 90)

    def test_total_includes_tax(self):
        c = Cart()
        c.add("SKU-A", 100, 1)
        self.assertEqual(c.total(tax_rate=0.2), 120)

    def test_cheapest_returns_cheapest_items_in_ascending_order(self):
        c = Cart()
        c.add("A", 10, 1)
        c.add("B", 5, 1)
        c.add("C", 7, 1)
        result = c.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["B", "C"])

    def test_cheapest_returns_n_items_not_n_minus_one(self):
        c = Cart()
        c.add("A", 10, 1)
        c.add("B", 5, 1)
        c.add("C", 7, 1)
        self.assertEqual(len(c.cheapest(1)), 1)
        self.assertEqual(len(c.cheapest(2)), 2)
        self.assertEqual(len(c.cheapest(3)), 3)

    def test_cheapest_returns_empty_for_non_positive_n(self):
        c = Cart()
        c.add("A", 10, 1)
        self.assertEqual(c.cheapest(0), [])
        self.assertEqual(c.cheapest(-1), [])

    def test_save_closes_file(self):
        c = Cart()
        c.add("A", 10, 1)
        with patch("builtins.open", return_value=MagicMock()) as mock_open:
            c.save("path")
        mock_open.return_value.close.assert_called_once()

    def test_save_writes_json(self):
        c = Cart()
        c.add("A", 10, 1)
        with patch("builtins.open", return_value=MagicMock()) as mock_open:
            c.save("path")
        mock_open.return_value.write.assert_called_once_with(json.dumps(c.items))

    def test_load_valid_file(self):
        c = Cart()
        c.add("A", 10, 1)
        c.add("B", 20, 2)
        c.save("test_cart.json")
        loaded = Cart.load("test_cart.json")
        self.assertEqual(loaded.items, c.items)

    def test_load_bare_except_does_not_swallow_non_file_errors(self):
        with self.assertRaises(TypeError):
            Cart.load(None)

    def test_load_invalid_json_raises(self):
        with open("test_invalid.json", "w") as f:
            f.write("not json")
        with self.assertRaises(json.JSONDecodeError):
            Cart.load("test_invalid.json")

    def test_load_non_list_json_returns_empty_cart(self):
        with open("test_non_list.json", "w") as f:
            f.write('{"not": "a list"}')
        self.assertEqual(Cart.load("test_non_list.json").items, [])

    def test_merge_does_not_mutate_input_carts(self):
        a = Cart()
        b = Cart()
        a.add("A", 10, 1)
        b.add("A", 10, 1)
        b.add("B", 20, 1)
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(b.items, [
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 20, "qty": 1},
        ])

    def test_merge_creates_new_cart(self):
        a = Cart()
        b = Cart()
        a.add("A", 10, 1)
        b.add("B", 20, 1)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(len(merged.items), 2)


if __name__ == "__main__":
    unittest.main()
