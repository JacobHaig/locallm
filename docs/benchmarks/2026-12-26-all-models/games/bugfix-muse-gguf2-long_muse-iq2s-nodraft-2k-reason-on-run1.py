import json
import unittest


class Cart:
    def __init__(self, items=None):
        # Avoid mutable default argument and aliasing the caller's list.
        self.items = list(items) if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Do not mutate the list while iterating over it.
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
    # Create a new cart with independent copies of a's items so a is not mutated.
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCartInit(unittest.TestCase):
    def test_default_carts_do_not_share_items(self):
        a = Cart()
        b = Cart()
        a.add("SKU1", 10.0, 1)
        self.assertEqual(b.items, [])

    def test_init_does_not_alias_caller_list(self):
        items = [{"sku": "SKU1", "price": 10.0, "qty": 1}]
        cart = Cart(items)
        cart.add("SKU2", 5.0, 1)
        self.assertEqual(len(items), 1)


class TestAdd(unittest.TestCase):
    def test_add_existing_sku_accumulates_qty(self):
        cart = Cart()
        cart.add("SKU1", 10.0, 2)
        cart.add("SKU1", 10.0, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_add_new_sku(self):
        cart = Cart()
        cart.add("SKU1", 10.0, 2)
        cart.add("SKU2", 5.0)
        self.assertEqual(len(cart.items), 2)


class TestRemove(unittest.TestCase):
    def test_remove_removes_all_duplicates_and_preserves_others(self):
        cart = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "B", "price": 2.0, "qty": 1},
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "C", "price": 3.0, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B", "C"])

    def test_remove_nonexistent_is_noop(self):
        cart = Cart([{"sku": "A", "price": 1.0, "qty": 1}])
        cart.remove("X")
        self.assertEqual(len(cart.items), 1)


class TestTotal(unittest.TestCase):
    def test_total_accounts_for_qty(self):
        cart = Cart()
        cart.add("SKU1", 10.0, 3)
        # 30 * 1.2 = 36.0
        self.assertEqual(cart.total(), 36.0)

    def test_total_discount_is_percentage_of_subtotal(self):
        cart = Cart()
        cart.add("SKU1", 100.0, 1)
        # 100 * 0.9 * 1.2 = 108.0
        self.assertEqual(cart.total(discount_percent=10), 108.0)

    def test_total_applies_tax_on_top(self):
        cart = Cart()
        cart.add("SKU1", 100.0, 1)
        self.assertEqual(cart.total(tax_rate=0.2), 120.0)
        self.assertEqual(cart.total(tax_rate=0.0), 100.0)

    def test_total_combined(self):
        cart = Cart()
        cart.add("SKU1", 50.0, 2)  # subtotal 100
        # 100 * 0.75 * 1.1 = 82.5
        self.assertEqual(cart.total(discount_percent=25, tax_rate=0.1), 82.5)


class TestCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart([
            {"sku": "A", "price": 30.0, "qty": 1},
            {"sku": "B", "price": 10.0, "qty": 1},
            {"sku": "C", "price": 20.0, "qty": 1},
        ])

    def test_cheapest_returns_n_lowest(self):
        result = self.cart.cheapest(2)
        self.assertEqual(len(result), 2)
        self.assertEqual([i["sku"] for i in result], ["B", "C"])

    def test_cheapest_one(self):
        self.assertEqual([i["sku"] for i in self.cart.cheapest(1)], ["B"])

    def test_cheapest_all(self):
        self.assertEqual(
            [i["sku"] for i in self.cart.cheapest(3)],
            ["B", "C", "A"],
        )


class TestSaveLoad(unittest.TestCase):
    def test_save_and_load_roundtrip(self):
        import os
        import tempfile

        cart = Cart()
        cart.add("SKU1", 10.0, 2)
        cart.add("SKU2", 5.0, 1)

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_load_missing_file_returns_empty(self):
        import os
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "missing.json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_corrupt_file_raises(self):
        import os
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("{ not valid json")
            with self.assertRaises(json.JSONDecodeError):
                Cart.load(path)


class TestMerge(unittest.TestCase):
    def test_merge_does_not_mutate_first_cart(self):
        a = Cart()
        a.add("SKU1", 10.0, 2)
        b = Cart()
        b.add("SKU1", 10.0, 3)
        b.add("SKU2", 5.0, 1)

        merged = merge(a, b)

        self.assertIsNot(merged, a)
        self.assertEqual(a.items, [{"sku": "SKU1", "price": 10.0, "qty": 2}])
        self.assertEqual(
            merged.items,
            [
                {"sku": "SKU1", "price": 10.0, "qty": 5},
                {"sku": "SKU2", "price": 5.0, "qty": 1},
            ],
        )

    def test_merge_does_not_mutate_second_cart(self):
        a = Cart()
        a.add("SKU1", 10.0, 1)
        b = Cart()
        b.add("SKU1", 10.0, 2)

        merge(a, b)
        self.assertEqual(b.items, [{"sku": "SKU1", "price": 10.0, "qty": 2}])


if __name__ == "__main__":
    unittest.main()
