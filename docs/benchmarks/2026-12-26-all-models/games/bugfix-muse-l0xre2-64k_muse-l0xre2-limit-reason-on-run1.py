import json
import copy
import os
import tempfile
import unittest


class Cart:
    def __init__(self, items=None):
        if items is None:
            self.items = []
        else:
            # Copy to avoid aliasing the caller's list/dicts.
            self.items = [dict(item) for item in items]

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
        except (OSError, ValueError, TypeError):
            return cls()


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestMutableDefault(unittest.TestCase):
    def test_default_carts_are_independent(self):
        a = Cart()
        b = Cart()
        a.add("SKU1", 10.0)
        self.assertEqual(b.items, [])
        self.assertEqual(len(a.items), 1)

    def test_passed_items_are_copied(self):
        source = [{"sku": "A", "price": 1.0, "qty": 1}]
        c = Cart(source)
        source.append({"sku": "B", "price": 2.0, "qty": 1})
        self.assertEqual(len(c.items), 1)


class TestAdd(unittest.TestCase):
    def test_add_new_item(self):
        c = Cart()
        c.add("A", 5.0, qty=2)
        self.assertEqual(c.items, [{"sku": "A", "price": 5.0, "qty": 2}])

    def test_add_existing_increments_qty(self):
        c = Cart()
        c.add("A", 5.0, qty=2)
        c.add("A", 5.0, qty=3)
        self.assertEqual(len(c.items), 1)
        self.assertEqual(c.items[0]["qty"], 5)

    def test_add_existing_default_qty_increments_by_one(self):
        c = Cart()
        c.add("A", 5.0)
        c.add("A", 5.0)
        self.assertEqual(c.items[0]["qty"], 2)


class TestRemove(unittest.TestCase):
    def test_remove_single_item(self):
        c = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "B", "price": 2.0, "qty": 1},
            {"sku": "C", "price": 3.0, "qty": 1},
        ])
        c.remove("B")
        self.assertEqual([i["sku"] for i in c.items], ["A", "C"])

    def test_remove_first_item(self):
        c = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "B", "price": 2.0, "qty": 1},
        ])
        c.remove("A")
        self.assertEqual([i["sku"] for i in c.items], ["B"])

    def test_remove_consecutive_duplicates(self):
        # Catches mutating the list while iterating over it.
        c = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "A", "price": 1.0, "qty": 2},
            {"sku": "B", "price": 2.0, "qty": 1},
        ])
        c.remove("A")
        self.assertEqual(c.items, [{"sku": "B", "price": 2.0, "qty": 1}])

    def test_remove_nonexistent_is_noop(self):
        c = Cart([{"sku": "A", "price": 1.0, "qty": 1}])
        c.remove("Z")
        self.assertEqual(len(c.items), 1)


class TestTotal(unittest.TestCase):
    def test_total_uses_qty(self):
        c = Cart()
        c.add("A", 10.0, qty=3)
        # 30 * 1.2 = 36.0 (default tax)
        self.assertEqual(c.total(), 36.0)

    def test_total_no_tax(self):
        c = Cart()
        c.add("A", 10.0, qty=2)
        self.assertEqual(c.total(tax_rate=0), 20.0)

    def test_total_applies_tax_as_add_on(self):
        c = Cart()
        c.add("A", 100.0)
        self.assertEqual(c.total(tax_rate=0.2), 120.0)

    def test_total_applies_discount_percent(self):
        c = Cart()
        c.add("A", 100.0)
        # 10% off -> 90, plus 20% tax -> 108.0
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.2), 108.0)
        self.assertEqual(c.total(discount_percent=50, tax_rate=0), 50.0)

    def test_total_empty_cart(self):
        self.assertEqual(Cart().total(), 0.0)


class TestCheapest(unittest.TestCase):
    def setUp(self):
        self.c = Cart([
            {"sku": "expensive", "price": 30.0, "qty": 1},
            {"sku": "cheap", "price": 10.0, "qty": 1},
            {"sku": "mid", "price": 20.0, "qty": 1},
        ])

    def test_cheapest_returns_cheapest_first(self):
        result = self.c.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["cheap", "mid"])

    def test_cheapest_returns_exactly_n(self):
        self.assertEqual(len(self.c.cheapest(1)), 1)
        self.assertEqual(len(self.c.cheapest(3)), 3)
        self.assertEqual(self.c.cheapest(1)[0]["sku"], "cheap")


class TestSaveLoad(unittest.TestCase):
    def test_save_load_roundtrip(self):
        c = Cart()
        c.add("A", 10.0, qty=2)
        c.add("B", 5.0, qty=1)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            c.save(path)
            # File must be written and readable after save returns.
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = Cart.load(os.path.join(tmp, "nope.json"))
            self.assertEqual(loaded.items, [])

    def test_load_corrupt_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("{not json")
            self.assertEqual(Cart.load(path).items, [])


class TestMerge(unittest.TestCase):
    def test_merge_does_not_mutate_arguments(self):
        a = Cart([{"sku": "A", "price": 10.0, "qty": 1}])
        b = Cart([{"sku": "B", "price": 5.0, "qty": 2}])
        merged = merge(a, b)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(b.items), 1)
        self.assertEqual(len(merged.items), 2)

    def test_merge_combines_quantities(self):
        a = Cart([{"sku": "A", "price": 10.0, "qty": 1}])
        b = Cart([{"sku": "A", "price": 10.0, "qty": 2}])
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 3)
        self.assertEqual(a.items[0]["qty"], 1)

    def test_merge_returns_new_object(self):
        a = Cart()
        b = Cart()
        self.assertIsNot(merge(a, b), a)


if __name__ == "__main__":
    unittest.main()
