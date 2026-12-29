import json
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
        except Exception:
            return cls()


def merge(a, b):
    merged = Cart(list(a.items))
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_default_items_not_shared(self):
        c1 = Cart()
        c1.add("A", 10)
        self.assertEqual(Cart().items, [])

    def test_add_accumulates_qty(self):
        c = Cart()
        c.add("A", 10, 2)
        c.add("A", 10, 3)
        self.assertEqual(c.items, [{"sku": "A", "price": 10, "qty": 5}])

    def test_remove_all_matching_and_no_skip(self):
        c = Cart()
        c.add("A", 10)
        c.add("B", 20)
        c.add("A", 10)
        c.remove("A")
        self.assertEqual([i["sku"] for i in c.items], ["B"])

    def test_total_uses_qty_discount_and_tax(self):
        c = Cart()
        c.add("A", 10, 2)  # subtotal 20
        self.assertEqual(c.total(), 24.0)  # 20 * 1.2
        self.assertEqual(c.total(discount_percent=50, tax_rate=0), 10.0)

    def test_cheapest_returns_n_lowest(self):
        c = Cart()
        c.add("A", 30)
        c.add("B", 10)
        c.add("C", 20)
        self.assertEqual([i["sku"] for i in c.cheapest(2)], ["B", "C"])

    def test_save_and_load_roundtrip(self):
        import tempfile, os
        c = Cart()
        c.add("A", 10, 2)
        with tempfile.NamedTemporaryFile(delete=False) as f:
            path = f.name
        c.save(path)
        self.assertEqual(Cart.load(path).items, c.items)
        os.unlink(path)

    def test_load_missing_file_returns_empty(self):
        self.assertEqual(Cart.load("/nonexistent/path.json").items, [])

    def test_merge_does_not_mutate_first(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("B", 20, 2)
        merged = merge(a, b)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(merged.items), 2)


if __name__ == "__main__":
    unittest.main()
