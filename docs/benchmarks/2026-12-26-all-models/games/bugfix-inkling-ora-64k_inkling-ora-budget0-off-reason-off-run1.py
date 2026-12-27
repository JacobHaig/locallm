import json
import unittest


class Cart:
    def __init__(self, items=None):
        self.items = list(items) if items else []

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
                return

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
        with open(path) as f:
            return cls(json.load(f))


def merge(a, b):
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_default_items_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("a", 1.0)
        self.assertEqual(c2.items, [])

    def test_add_increments_quantity(self):
        c = Cart()
        c.add("a", 1.0, 2)
        c.add("a", 1.0, 3)
        self.assertEqual(c.items, [{"sku": "a", "price": 1.0, "qty": 5}])

    def test_remove_removes_single_entry(self):
        c = Cart([{"sku": "a", "price": 1.0, "qty": 1},
                  {"sku": "b", "price": 2.0, "qty": 1}])
        c.remove("a")
        self.assertEqual([i["sku"] for i in c.items], ["b"])

    def test_total_uses_qty_discount_and_tax(self):
        c = Cart([{"sku": "a", "price": 10.0, "qty": 2}])
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.2), 18.0)

    def test_cheapest_returns_n_lowest_prices(self):
        c = Cart([{"sku": "a", "price": 5.0, "qty": 1},
                  {"sku": "b", "price": 1.0, "qty": 1},
                  {"sku": "c", "price": 3.0, "qty": 1}])
        self.assertEqual([i["sku"] for i in c.cheapest(2)], ["b", "c"])

    def test_save_and_load_roundtrip(self):
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            c = Cart([{"sku": "a", "price": 1.0, "qty": 2}])
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)

    def test_load_raises_on_missing_file(self):
        with self.assertRaises(OSError):
            Cart.load("/nonexistent/path/cart.json")

    def test_merge_does_not_mutate_inputs(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        b = Cart([{"sku": "b", "price": 2.0, "qty": 1}])
        merged = merge(a, b)
        self.assertEqual([i["sku"] for i in a.items], ["a"])
        self.assertEqual([i["sku"] for i in b.items], ["b"])
        self.assertEqual([i["sku"] for i in merged.items], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
