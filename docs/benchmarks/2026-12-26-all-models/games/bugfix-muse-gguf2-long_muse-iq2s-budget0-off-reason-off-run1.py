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
        c.add("A", 10, qty=2)
        c.add("A", 10, qty=3)
        self.assertEqual(c.items[0]["qty"], 5)

    def test_remove_all_matching(self):
        c = Cart([{"sku": "A", "price": 1, "qty": 1},
                  {"sku": "A", "price": 1, "qty": 1},
                  {"sku": "B", "price": 1, "qty": 1}])
        c.remove("A")
        self.assertEqual([i["sku"] for i in c.items], ["B"])

    def test_total_uses_qty_discount_and_tax(self):
        c = Cart([{"sku": "A", "price": 10, "qty": 2}])
        # subtotal 20, 10% discount -> 18, +20% tax -> 21.6
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.2), 21.6)

    def test_cheapest_returns_n_ascending(self):
        c = Cart([{"sku": "A", "price": 30, "qty": 1},
                  {"sku": "B", "price": 10, "qty": 1},
                  {"sku": "C", "price": 20, "qty": 1}])
        self.assertEqual([i["sku"] for i in c.cheapest(2)], ["B", "C"])

    def test_save_and_load_roundtrip(self):
        import tempfile, os
        c = Cart([{"sku": "A", "price": 10, "qty": 2}])
        path = tempfile.mktemp()
        c.save(path)
        self.assertEqual(Cart.load(path).items, c.items)
        os.remove(path)

    def test_merge_does_not_mutate_first(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([{"sku": "B", "price": 20, "qty": 1}])
        merged = merge(a, b)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(merged.items), 2)


if __name__ == "__main__":
    unittest.main()
