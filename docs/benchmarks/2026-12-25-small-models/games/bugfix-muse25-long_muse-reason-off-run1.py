import json
import unittest
import tempfile
import os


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
        for item in list(self.items):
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
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_init_no_shared_mutable_default(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])
        self.assertEqual(len(c1.items), 1)

    def test_add_existing_accumulates_qty(self):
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
        c.remove("A")
        self.assertEqual([i["sku"] for i in c.items], ["C"])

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
        self.assertEqual(len(c.cheapest(1)), 1)
        self.assertEqual(c.cheapest(1)[0]["sku"], "B")

    def test_save_and_load_roundtrip(self):
        c = Cart()
        c.add("A", 10, qty=2)
        c.add("B", 20, qty=1)
        with tempfile.NamedTemporaryFile(delete=False) as f:
            path = f.name
        try:
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)
        finally:
            os.unlink(path)

    def test_load_missing_file_returns_empty(self):
        loaded = Cart.load("/nonexistent/path.json")
        self.assertEqual(loaded.items, [])

    def test_merge_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("B", 20, qty=2)
        merged = merge(a, b)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(b.items), 1)
        self.assertEqual(len(merged.items), 2)
        self.assertEqual({i["sku"] for i in merged.items}, {"A", "B"})

    def test_merge_accumulates_duplicate_sku(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 3)


if __name__ == "__main__":
    unittest.main()
