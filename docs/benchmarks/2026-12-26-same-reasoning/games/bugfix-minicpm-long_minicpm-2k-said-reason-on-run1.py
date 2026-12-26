import json
import unittest


class Cart:
    def __init__(self, items=None):
        if items is None:
            items = []
        self.items = items

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] = qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for item in self.items[:]:
            if item["sku"] == sku:
                self.items.remove(item)

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * tax_rate, 2)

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
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_init_no_shared_default(self):
        c1 = Cart()
        c2 = Cart()
        c1.items.append({"sku": "A"})
        self.assertEqual(c2.items, [])

    def test_remove_all_occurrences(self):
        c = Cart()
        c.add("A", 10)
        c.add("A", 20)
        c.remove("A")
        self.assertEqual(len(c.items), 0)

    def test_total_discount(self):
        c = Cart()
        c.add("A", 100)
        self.assertEqual(c.total(discount_percent=10, tax_rate=1.0), 90)

    def test_cheapest(self):
        c = Cart()
        c.add("A", 10)
        c.add("B", 5)
        c.add("C", 7)
        result = c.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["B", "C"])

    def test_save_and_load(self):
        c = Cart()
        c.add("A", 100)
        c.save("test_cart.json")
        loaded = Cart.load("test_cart.json")
        self.assertEqual(loaded.items, [{"sku": "A", "price": 100, "qty": 1}])

    def test_merge_no_mutation(self):
        a = Cart()
        a.add("A", 10)
        b = Cart()
        b.add("B", 20)
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "B", "price": 20, "qty": 1}])
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 20, "qty": 1},
        ])


if __name__ == "__main__":
    unittest.main()
