import json
import copy
import unittest
import os
import tempfile


class Cart:
    def __init__(self, items=None):
        self.items = copy.deepcopy(items) if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for item in self.items:
            if item["sku"] == sku:
                self.items.remove(item)
                break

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
        except (OSError, ValueError):
            return cls()


def merge(a, b):
    merged = Cart(copy.deepcopy(a.items))
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_init_no_shared_mutable_default(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])

    def test_add_existing_increments_qty(self):
        c = Cart()
        c.add("A", 10, qty=2)
        c.add("A", 10, qty=3)
        self.assertEqual(len(c.items), 1)
        self.assertEqual(c.items[0]["qty"], 5)

    def test_remove(self):
        c = Cart()
        c.add("A", 10)
        c.add("B", 20)
        c.add("C", 30)
        c.remove("B")
        self.assertEqual([i["sku"] for i in c.items], ["A", "C"])
        # Removing a missing sku should not raise
        c.remove("ZZZ")
        self.assertEqual(len(c.items), 2)

    def test_total_uses_qty(self):
        c = Cart()
        c.add("A", 10, qty=3)
        # 30 * 1.2 = 36.0
        self.assertEqual(c.total(tax_rate=0.2), 36.0)

    def test_total_discount_is_percentage(self):
        c = Cart()
        c.add("A", 100, qty=1)
        # 100 - 10% = 90, * 1.0 tax = 90.0
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.0), 90.0)

    def test_total_applies_tax_as_addition(self):
        c = Cart()
        c.add("A", 100, qty=1)
        # 100 * 1.2 = 120.0
        self.assertEqual(c.total(tax_rate=0.2), 120.0)

    def test_cheapest_returns_cheapest_n(self):
        c = Cart()
        c.add("A", 30)
        c.add("B", 10)
        c.add("C", 20)
        result = c.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["B", "C"])

    def test_save_and_load_roundtrip(self):
        c = Cart()
        c.add("A", 10, qty=2)
        c.add("B", 20, qty=1)
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            path = tmp.name
        try:
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)
        finally:
            os.unlink(path)

    def test_load_missing_file_returns_empty(self):
        loaded = Cart.load("/nonexistent/path.json")
        self.assertEqual(loaded.items, [])

    def test_load_corrupt_file_returns_empty(self):
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as tmp:
            tmp.write("not json")
            path = tmp.name
        try:
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, [])
        finally:
            os.unlink(path)

    def test_merge_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("B", 20, qty=2)
        merged = merge(a, b)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(b.items), 1)
        self.assertEqual(len(merged.items), 2)
        self.assertIsNot(merged, a)

    def test_merge_combines_quantities(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 3)


if __name__ == "__main__":
    unittest.main()
