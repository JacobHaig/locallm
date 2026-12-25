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
        for item in self.items:
            if item["sku"] == sku:
                self.items.remove(item)
                return

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        discounted = subtotal - subtotal * discount_percent / 100
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            return cls(json.load(open(path)))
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
    def test_mutable_default(self):
        a = Cart()
        a.add("x", 10)
        b = Cart()
        self.assertEqual(b.items, [])

    def test_add_accumulates(self):
        c = Cart()
        c.add("x", 10)
        c.add("x", 10, 3)
        self.assertEqual(c.items, [{"sku": "x", "price": 10, "qty": 4}])

    def test_remove(self):
        c = Cart()
        c.add("x", 10)
        c.remove("x")
        self.assertEqual(c.items, [])

    def test_total(self):
        c = Cart()
        c.add("x", 100, 2)
        self.assertEqual(c.total(), 240.0)
        self.assertEqual(c.total(discount_percent=10), 216.0)

    def test_cheapest(self):
        c = Cart()
        c.add("a", 30)
        c.add("b", 10)
        c.add("c", 20)
        self.assertEqual([i["sku"] for i in c.cheapest(2)], ["b", "a"])

    def test_save_load(self):
        c = Cart()
        c.add("x", 10)
        c.save("/tmp/cart_test.json")
        d = Cart.load("/tmp/cart_test.json")
        self.assertEqual(d.items, c.items)

    def test_load_missing(self):
        self.assertEqual(Cart.load("/tmp/does_not_exist_12345.json").items, [])

    def test_merge_independent(self):
        a = Cart()
        a.add("x", 10)
        b = Cart()
        b.add("y", 20)
        m = merge(a, b)
        a.add("z", 30)
        self.assertEqual(m.items, [{"sku": "x", "price": 10, "qty": 1},
                                   {"sku": "y", "price": 20, "qty": 1}])


if __name__ == "__main__":
    unittest.main()
