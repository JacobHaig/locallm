import json
import unittest
import copy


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
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return cls()


def merge(a, b):
    merged = Cart(copy.deepcopy(a.items))
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_default_items_not_shared(self):
        a = Cart()
        b = Cart()
        a.add("X", 10)
        self.assertEqual(b.items, [])

    def test_add_accumulates_qty(self):
        c = Cart()
        c.add("X", 10, qty=2)
        c.add("X", 10, qty=3)
        self.assertEqual(c.items, [{"sku": "X", "price": 10, "qty": 5}])

    def test_remove_all_matching_and_no_skip(self):
        c = Cart()
        c.add("A", 1)
        c.add("B", 2)
        c.add("A", 1)
        c.remove("A")
        self.assertEqual([i["sku"] for i in c.items], ["B"])

    def test_total_uses_qty_discount_and_tax(self):
        c = Cart()
        c.add("X", 10, qty=2)  # subtotal 20
        # 10% discount -> 18, +20% tax -> 21.6
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.2), 21.6)
        self.assertEqual(c.total(discount_percent=0, tax_rate=0.0), 20.0)

    def test_cheapest_returns_n_lowest(self):
        c = Cart()
        c.add("A", 30)
        c.add("B", 10)
        c.add("C", 20)
        self.assertEqual([i["sku"] for i in c.cheapest(2)], ["B", "C"])
        self.assertEqual([i["sku"] for i in c.cheapest(1)], ["B"])

    def test_save_and_load_roundtrip(self):
        import tempfile, os
        c = Cart()
        c.add("X", 10, qty=2)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)

    def test_load_missing_file_returns_empty(self):
        loaded = Cart.load("/nonexistent/path.json")
        self.assertEqual(loaded.items, [])

    def test_merge_does_not_mutate_first(self):
        a = Cart()
        a.add("X", 10, qty=1)
        b = Cart()
        b.add("X", 10, qty=2)
        b.add("Y", 5, qty=1)
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "X", "price": 10, "qty": 1}])
        self.assertEqual(merged.items, [
            {"sku": "X", "price": 10, "qty": 3},
            {"sku": "Y", "price": 5, "qty": 1},
        ])


if __name__ == "__main__":
    unittest.main()
