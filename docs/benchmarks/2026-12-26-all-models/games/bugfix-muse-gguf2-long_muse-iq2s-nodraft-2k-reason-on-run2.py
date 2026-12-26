import json
import unittest
import os
import tempfile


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
        except FileNotFoundError:
            return cls()


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_init_mutable_default_not_shared(self):
        c1 = Cart()
        c1.add("A", 10)
        c2 = Cart()
        self.assertEqual(c2.items, [])

    def test_init_does_not_alias_passed_list(self):
        source = [{"sku": "A", "price": 10, "qty": 1}]
        c = Cart(source)
        c.add("B", 20)
        self.assertEqual(len(source), 1)
        self.assertEqual(len(c.items), 2)

    def test_add_increments_existing_qty(self):
        c = Cart()
        c.add("A", 10, qty=2)
        c.add("A", 10, qty=3)
        self.assertEqual(len(c.items), 1)
        self.assertEqual(c.items[0]["qty"], 5)

    def test_remove_removes_item(self):
        c = Cart()
        c.add("A", 10)
        c.add("B", 20)
        c.add("C", 30)
        c.remove("B")
        self.assertEqual([i["sku"] for i in c.items], ["A", "C"])
        c.remove("A")
        self.assertEqual([i["sku"] for i in c.items], ["C"])

    def test_remove_multiple_adjacent(self):
        # Adjacent removals / successive removals expose mutation-during-iteration bugs
        c = Cart()
        for sku in ["A", "B", "C", "D"]:
            c.add(sku, 10)
        c.remove("A")
        c.remove("B")
        self.assertEqual([i["sku"] for i in c.items], ["C", "D"])

    def test_total_uses_qty(self):
        c = Cart()
        c.add("A", 10, qty=3)
        # 10*3 = 30, no discount, tax 0
        self.assertEqual(c.total(discount_percent=0, tax_rate=0), 30.0)

    def test_total_discount_is_percentage_of_subtotal(self):
        c = Cart()
        c.add("A", 100)
        # 100 - 10% = 90, no tax
        self.assertEqual(c.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_applies_tax_as_1_plus_rate(self):
        c = Cart()
        c.add("A", 100)
        # 100 * 1.2 = 120
        self.assertEqual(c.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_total_combined_discount_and_tax(self):
        c = Cart()
        c.add("A", 100, qty=2)  # 200
        # 200 * 0.9 * 1.1 = 198
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.1), 198.0)

    def test_cheapest_order_and_count(self):
        c = Cart()
        c.add("expensive", 30)
        c.add("cheap", 10)
        c.add("medium", 20)
        result = c.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["cheap", "medium"])
        self.assertEqual(len(result), 2)
        self.assertEqual(len(c.cheapest(1)), 1)
        self.assertEqual(c.cheapest(1)[0]["sku"], "cheap")

    def test_save_and_load_roundtrip(self):
        c = Cart()
        c.add("A", 10, qty=2)
        c.add("B", 20)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "missing.json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_invalid_json_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("{not valid json")
            with self.assertRaises(json.JSONDecodeError):
                Cart.load(path)

    def test_merge_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("B", 20)
        b.add("A", 10, qty=2)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(a.items[0]["qty"], 1)
        self.assertEqual(len(merged.items), 2)
        # A qty should be 1 + 2 = 3 in merged
        merged_a = [i for i in merged.items if i["sku"] == "A"][0]
        self.assertEqual(merged_a["qty"], 3)

    def test_merge_combines_quantities(self):
        a = Cart()
        a.add("A", 10, qty=2)
        b = Cart()
        b.add("A", 10, qty=3)
        merged = merge(a, b)
        self.assertEqual(merged.items[0]["qty"], 5)


if __name__ == "__main__":
    unittest.main()
