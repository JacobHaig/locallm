import json
import os
import tempfile
import unittest


class Cart:
    def __init__(self, items=None):
        self.items = items if items is not None else []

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
                data = json.load(f)
            if not isinstance(data, list):
                return cls()
            return cls(data)
        except (OSError, json.JSONDecodeError):
            return cls()


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_default_items_not_shared_between_instances(self):
        a = Cart()
        b = Cart()
        a.add("x", 1)
        self.assertEqual(b.items, [])

    def test_add_accumulates_quantity_for_existing_sku(self):
        c = Cart()
        c.add("x", 10, 1)
        c.add("x", 10, 2)
        self.assertEqual(len(c.items), 1)
        self.assertEqual(c.items[0]["qty"], 3)

    def test_remove_removes_all_matching_items(self):
        c = Cart([
            {"sku": "a", "price": 1, "qty": 1},
            {"sku": "a", "price": 1, "qty": 1},
            {"sku": "b", "price": 2, "qty": 1},
        ])
        c.remove("a")
        self.assertEqual(c.items, [{"sku": "b", "price": 2, "qty": 1}])

    def test_total_uses_quantity_percentage_discount_and_tax(self):
        c = Cart([
            {"sku": "a", "price": 10, "qty": 2},
            {"sku": "b", "price": 5, "qty": 1},
        ])
        # subtotal = 25; 10% discount -> 22.5; 20% tax -> 27.0
        self.assertEqual(c.total(discount_percent=10), 27.0)

    def test_total_defaults(self):
        c = Cart([{"sku": "a", "price": 10, "qty": 1}])
        self.assertEqual(c.total(), 12.0)

    def test_cheapest_returns_n_lowest_prices_in_order(self):
        c = Cart([
            {"sku": "a", "price": 3, "qty": 1},
            {"sku": "b", "price": 1, "qty": 1},
            {"sku": "c", "price": 2, "qty": 1},
        ])
        self.assertEqual([i["price"] for i in c.cheapest(2)], [1, 2])

    def test_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            c = Cart([{"sku": "a", "price": 10, "qty": 2}])
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)

    def test_load_missing_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as d:
            loaded = Cart.load(os.path.join(d, "missing.json"))
            self.assertEqual(loaded.items, [])

    def test_load_invalid_json_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.json")
            with open(path, "w") as f:
                f.write("not valid json")
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, [])

    def test_merge_does_not_mutate_first_cart(self):
        a = Cart([{"sku": "x", "price": 1, "qty": 1}])
        b = Cart([{"sku": "y", "price": 2, "qty": 1}])
        merged = merge(a, b)
        self.assertEqual([i["sku"] for i in a.items], ["x"])
        self.assertEqual([i["sku"] for i in merged.items], ["x", "y"])

    def test_merge_accumulates_same_sku_and_is_independent(self):
        a = Cart([{"sku": "x", "price": 1, "qty": 1}])
        b = Cart([{"sku": "x", "price": 1, "qty": 2}])
        merged = merge(a, b)
        self.assertEqual(merged.items[0]["qty"], 3)
        merged.items[0]["qty"] = 99
        self.assertEqual(a.items[0]["qty"], 1)


if __name__ == "__main__":
    unittest.main()
