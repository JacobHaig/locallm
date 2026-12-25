import json
import unittest


class Cart:
    def __init__(self, items=None):
        self.items = items if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] = qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for item in self.items:
            if item["sku"] == sku:
                self.items.remove(item)
                break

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
            with open(path) as f:
                return cls(json.load(f))
        except (FileNotFoundError, json.JSONDecodeError):
            return cls()


def merge(a, b):
    merged = Cart(list(a.items))
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):

    # Bug 1: mutable default argument
    def test_mutable_default_argument(self):
        c1 = Cart()
        c1.add("A", 10)
        c2 = Cart()
        self.assertEqual(c2.items, [])

    # Bug 2: remove mutates list during iteration
    def test_remove_skips_items(self):
        c = Cart()
        c.add("A", 10)
        c.add("B", 20)
        c.add("C", 30)
        # Manually duplicate "B" to simulate the skip scenario
        c.items.append({"sku": "B", "price": 20, "qty": 1})
        c.remove("B")
        # With the bug, the second "B" would remain because iteration
        # skips an element after removal. With the fix (break), only
        # the first "B" is removed.
        skus = [i["sku"] for i in c.items]
        self.assertEqual(skus, ["A", "C", "B"])

    def test_remove_single_item(self):
        c = Cart()
        c.add("X", 5)
        c.remove("X")
        self.assertEqual(c.items, [])

    # Bug 3: discount formula
    def test_total_discount_formula(self):
        c = Cart()
        c.add("A", 100, qty=1)
        # 100 with 10% discount = 90, then * 1.2 tax = 108
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.2), 108.0)

    # Bug 4: total returns wrong value (discounted * tax_rate instead of discounted * (1+tax_rate))
    def test_total_no_discount_no_tax(self):
        c = Cart()
        c.add("A", 50, qty=1)
        self.assertEqual(c.total(discount_percent=0, tax_rate=0), 50.0)

    def test_total_qty_respected(self):
        c = Cart()
        c.add("A", 10, qty=3)
        # subtotal = 30, tax 10% => 33
        self.assertEqual(c.total(discount_percent=0, tax_rate=0.1), 33.0)

    # Bug 5: cheapest sorts in wrong order
    def test_cheapest_returns_cheapest(self):
        c = Cart()
        c.add("A", 30)
        c.add("B", 10)
        c.add("C", 20)
        result = c.cheapest(2)
        prices = [i["price"] for i in result]
        self.assertEqual(prices, [10, 20])

    # Bug 6: cheapest off-by-one
    def test_cheapest_n_items(self):
        c = Cart()
        c.add("A", 30)
        c.add("B", 10)
        c.add("C", 20)
        result = c.cheapest(3)
        self.assertEqual(len(result), 3)

    # Bug 7: save doesn't close file
    def test_save_closes_file(self):
        import tempfile, os
        c = Cart()
        c.add("A", 10)
        path = tempfile.mktemp()
        try:
            c.save(path)
            # If file is properly closed, we can read it immediately
            with open(path) as f:
                data = json.load(f)
            self.assertEqual(data, [{"sku": "A", "price": 10, "qty": 1}])
        finally:
            if os.path.exists(path):
                os.unlink(path)

    # Bug 8: bare except in load
    def test_load_nonexistent_file(self):
        c = Cart.load("/nonexistent/path/to/file.json")
        self.assertEqual(c.items, [])

    def test_load_invalid_json(self):
        import tempfile, os
        path = tempfile.mktemp()
        try:
            with open(path, "w") as f:
                f.write("not valid json{{{")
            c = Cart.load(path)
            self.assertEqual(c.items, [])
        finally:
            if os.path.exists(path):
                os.unlink(path)

    # Bug 9: merge aliases original cart
    def test_merge_does_not_mutate_original(self):
        a = Cart()
        a.add("A", 10)
        b = Cart()
        b.add("B", 20)
        merged = merge(a, b)
        # Original cart 'a' should not be modified
        self.assertEqual(len(a.items), 1)
        self.assertEqual(a.items[0]["sku"], "A")
        # Merged should have both
        self.assertEqual(len(merged.items), 2)


if __name__ == "__main__":
    unittest.main()
