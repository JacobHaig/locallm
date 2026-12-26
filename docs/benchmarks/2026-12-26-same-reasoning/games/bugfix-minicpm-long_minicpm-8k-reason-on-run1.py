import json
import unittest
import tempfile
import os


class Cart:
    def __init__(self, items=None):
        self.items = items if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["price"] = price
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            json.dump(self.items, f)

    @classmethod
    def load(cls, path):
        try:
            with open(path) as f:
                return cls(json.load(f))
        except (FileNotFoundError, json.JSONDecodeError):
            return cls()


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_mutable_default_argument(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])

    def test_remove(self):
        c = Cart()
        c.add("A", 10, 1)
        c.add("B", 20, 1)
        c.remove("A")
        self.assertEqual(len(c.items), 1)
        self.assertEqual(c.items[0]["sku"], "B")
        c.remove("C")  # should not raise
        self.assertEqual(len(c.items), 1)

    def test_total(self):
        c = Cart()
        c.add("A", 100, 1)
        self.assertEqual(c.total(), 120.0)  # 100 * 1.2
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.2), 108.0)  # (100-10)*1.2=108
        c2 = Cart()
        c2.add("A", 100, 1)
        c2.add("B", 200, 1)
        self.assertEqual(c2.total(discount_percent=10, tax_rate=0.1), 297.0)  # (300-30)*1.1=297

    def test_cheapest(self):
        c = Cart()
        c.add("A", 10)
        c.add("B", 20)
        c.add("C", 30)
        self.assertEqual(c.cheapest(1)[0]["price"], 10)
        self.assertEqual(c.cheapest(2)[0]["price"], 10)
        self.assertEqual(c.cheapest(2)[1]["price"], 20)
        self.assertEqual(c.cheapest(3)[0]["price"], 10)
        self.assertEqual(c.cheapest(3)[1]["price"], 20)
        self.assertEqual(c.cheapest(3)[2]["price"], 30)

    def test_save_and_load(self):
        c = Cart()
        c.add("A", 10)
        c.add("B", 20)
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as f:
            path = f.name
        try:
            c.save(path)
            c2 = Cart.load(path)
            self.assertEqual(c.items, c2.items)
        finally:
            os.unlink(path)

    def test_load_nonexistent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "nonexistent.json")
            c = Cart.load(path)
            self.assertEqual(c.items, [])

    def test_merge(self):
        a = Cart()
        a.add("A", 10, 2)
        b = Cart()
        b.add("B", 20, 3)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 2)
        self.assertEqual(merged.items[0]["sku"], "A")
        self.assertEqual(merged.items[1]["sku"], "B")
        self.assertEqual(merged.items[0]["qty"], 2)
        self.assertEqual(merged.items[1]["qty"], 3)
        self.assertEqual(a.items[0]["qty"], 2)
        self.assertEqual(b.items[0]["qty"], 3)
        # merge duplicates
        a2 = Cart()
        a2.add("A", 10, 1)
        b2 = Cart()
        b2.add("A", 15, 2)
        merged2 = merge(a2, b2)
        self.assertEqual(merged2.cheapest(1)[0]["qty"], 3)
        self.assertEqual(merged2.cheapest(1)[0]["price"], 15)

    def test_add_existing_sku(self):
        c = Cart()
        c.add("A", 10, 1)
        c.add("A", 20, 3)
        self.assertEqual(c.items[0]["price"], 20)
        self.assertEqual(c.items[0]["qty"], 4)


if __name__ == "__main__":
    unittest.main()
