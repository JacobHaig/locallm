import json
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
        for i, item in enumerate(self.items):
            if item["sku"] == sku:
                self.items.pop(i)
                return

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        discounted = subtotal - (subtotal * discount_percent / 100)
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
    def test_no_shared_default_items(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10, 1)
        self.assertEqual(c2.items, [])

    def test_add_increments_qty(self):
        c = Cart()
        c.add("A", 10, 1)
        c.add("A", 10, 2)
        self.assertEqual(c.items[0]["qty"], 3)

    def test_remove_all_matching(self):
        c = Cart()
        c.add("A", 10, 1)
        c.add("B", 20, 1)
        c.add("A", 10, 1)
        c.remove("A")
        self.assertEqual(len(c.items), 1)
        self.assertEqual(c.items[0]["sku"], "B")

    def test_total_with_discount_and_tax(self):
        c = Cart()
        c.add("A", 100, 1)
        c.add("B", 50, 1)
        # subtotal = 150, discount 10% -> 135, tax 20% -> 162
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.2), 162.0)

    def test_cheapest_returns_correct_items(self):
        c = Cart()
        c.add("A", 100, 1)
        c.add("B", 50, 1)
        c.add("C", 20, 1)
        result = c.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["C", "B"])

    def test_save_and_load(self):
        import tempfile, os
        c = Cart()
        c.add("A", 10, 1)
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            path = f.name
        c.save(path)
        c2 = Cart.load(path)
        self.assertEqual(c2.items, c.items)
        os.unlink(path)

    def test_load_missing_file_returns_empty_cart(self):
        c = Cart.load("/nonexistent/path.json")
        self.assertEqual(c.items, [])

    def test_merge_does_not_mutate_originals(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("B", 20, 1)
        merged = merge(a, b)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(b.items), 1)
        self.assertEqual(len(merged.items), 2)


if __name__ == "__main__":
    unittest.main()
