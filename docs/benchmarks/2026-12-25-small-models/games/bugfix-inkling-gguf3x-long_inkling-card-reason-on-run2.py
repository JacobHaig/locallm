import json
import os
import tempfile
import unittest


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
        except (OSError, json.JSONDecodeError):
            return cls()


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_default_items_are_not_shared_between_instances(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 1.0)
        self.assertEqual(c2.items, [])

    def test_add_existing_sku_increments_qty(self):
        c = Cart()
        c.add("A", 1.0, 2)
        c.add("A", 1.0, 3)
        self.assertEqual(c.items, [{"sku": "A", "price": 1.0, "qty": 5}])

    def test_remove_removes_all_matching_items(self):
        c = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "B", "price": 2.0, "qty": 1},
        ])
        c.remove("A")
        self.assertEqual(c.items, [{"sku": "B", "price": 2.0, "qty": 1}])

    def test_total_uses_qty_discount_and_tax(self):
        c = Cart()
        c.add("A", 10.0, 2)  # 20
        c.add("B", 5.0, 1)   # 5 -> subtotal 25
        # discount 20% -> 20.0; tax 20% -> 24.0
        self.assertEqual(c.total(discount_percent=20, tax_rate=0.2), 24.0)

    def test_cheapest_returns_n_lowest_price_items(self):
        c = Cart()
        c.add("A", 30, 1)
        c.add("B", 10, 1)
        c.add("C", 20, 1)
        c.add("D", 5, 1)
        c.add("E", 40, 1)
        result = c.cheapest(3)
        self.assertEqual([i["sku"] for i in result], ["D", "B", "C"])

    def test_save_load_roundtrip(self):
        c = Cart()
        c.add("A", 10.0, 2)
        c.add("B", 5.0, 1)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)

    def test_load_missing_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as d:
            loaded = Cart.load(os.path.join(d, "nope.json"))
            self.assertEqual(loaded.items, [])

    def test_load_invalid_json_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.json")
            with open(path, "w") as f:
                f.write("{not valid json")
            self.assertEqual(Cart.load(path).items, [])

    def test_merge_does_not_mutate_first_cart(self):
        a = Cart()
        a.add("A", 1.0, 1)
        b = Cart()
        b.add("B", 2.0, 1)
        merged = merge(a, b)
        self.assertEqual([i["sku"] for i in a.items], ["A"])
        self.assertEqual([i["sku"] for i in merged.items], ["A", "B"])

    def test_merge_combines_quantities_for_shared_sku(self):
        a = Cart()
        a.add("A", 1.0, 2)
        b = Cart()
        b.add("A", 1.0, 3)
        merged = merge(a, b)
        self.assertEqual(merged.items, [{"sku": "A", "price": 1.0, "qty": 5}])
        # first cart must be unaffected
        self.assertEqual(a.items, [{"sku": "A", "price": 1.0, "qty": 2}])


if __name__ == "__main__":
    unittest.main()
