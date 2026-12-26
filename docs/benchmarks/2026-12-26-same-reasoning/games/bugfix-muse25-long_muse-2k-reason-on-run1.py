import json
import copy
import unittest
import os
import tempfile


class Cart:
    def __init__(self, items=None):
        # Avoid mutable default and aliasing: copy list and each dict.
        self.items = [dict(item) for item in items] if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Do not mutate while iterating; rebuild the list.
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
        except (OSError, ValueError):
            return cls()


def merge(a, b):
    # Return a new cart; deep-copy dicts so neither a nor b is mutated/shared.
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCartInit(unittest.TestCase):
    def test_default_carts_are_independent(self):
        # Catches mutable-default bug.
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10, 1)
        self.assertEqual(c2.items, [])
        self.assertEqual(len(c1.items), 1)

    def test_init_does_not_alias_passed_list(self):
        source = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(source)
        cart.add("B", 5, 1)
        self.assertEqual(len(source), 1)
        # Mutating a dict in the cart must not mutate the caller's dict.
        cart.items[0]["qty"] = 99
        self.assertEqual(source[0]["qty"], 1)


class TestCartAdd(unittest.TestCase):
    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10, 2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_add_existing_increments_qty(self):
        # Catches overwrite-instead-of-increment bug.
        cart = Cart()
        cart.add("A", 10, 2)
        cart.add("A", 10, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)


class TestCartRemove(unittest.TestCase):
    def test_remove_single(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_does_not_skip_next_item(self):
        # Catches mutation-while-iterating bug.
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.add("C", 30)
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B", "C"])

    def test_remove_all_duplicates(self):
        # Catches mutation-while-iterating bug when duplicates exist.
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_nonexistent_is_noop(self):
        cart = Cart()
        cart.add("A", 10)
        cart.remove("ZZZ")
        self.assertEqual(len(cart.items), 1)


class TestCartTotal(unittest.TestCase):
    def test_total_uses_qty(self):
        # Catches subtotal-ignoring-qty bug.
        cart = Cart()
        cart.add("A", 10, 3)  # 30
        cart.add("B", 5, 2)   # 10
        self.assertEqual(cart.total(tax_rate=0), 40.0)

    def test_total_applies_tax_correctly(self):
        # Catches discounted * tax_rate bug.
        cart = Cart()
        cart.add("A", 100, 1)
        self.assertEqual(cart.total(tax_rate=0.2), 120.0)
        self.assertEqual(cart.total(tax_rate=0), 100.0)

    def test_total_applies_discount_as_percent(self):
        # Catches flat discount bug.
        cart = Cart()
        cart.add("A", 200, 1)
        # 10% discount: 200 -> 180, no tax
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 180.0)
        # 10% discount then 20% tax: 180 * 1.2 = 216
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 216.0)

    def test_total_default_tax(self):
        cart = Cart()
        cart.add("A", 100, 1)
        self.assertEqual(cart.total(), 120.0)


class TestCartCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart()
        self.cart.add("EXP", 100)
        self.cart.add("MID", 50)
        self.cart.add("CHEAP", 10)

    def test_cheapest_returns_cheapest_first(self):
        # Catches reverse=True bug.
        result = self.cart.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["CHEAP", "MID"])

    def test_cheapest_returns_n_items(self):
        # Catches [:n - 1] off-by-one bug.
        self.assertEqual(len(self.cart.cheapest(2)), 2)
        self.assertEqual(len(self.cart.cheapest(1)), 1)
        self.assertEqual(len(self.cart.cheapest(3)), 3)
        self.assertEqual(len(self.cart.cheapest(0)), 0)


class TestCartSaveLoad(unittest.TestCase):
    def test_save_and_load_roundtrip(self):
        # Catches file-handling bugs via functional round-trip.
        cart = Cart()
        cart.add("A", 10, 2)
        cart.add("B", 20, 1)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)

    def test_load_missing_file_returns_empty(self):
        loaded = Cart.load("/nonexistent/path/cart.json")
        self.assertEqual(loaded.items, [])

    def test_load_corrupt_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.json")
            with open(path, "w") as f:
                f.write("not json {")
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, [])


class TestMerge(unittest.TestCase):
    def test_merge_returns_new_cart_and_does_not_mutate_inputs(self):
        # Catches merged = a aliasing bug.
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("B", 20, 2)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(len(a.items), 1)
        self.assertEqual([i["sku"] for i in merged.items], ["A", "B"])
        # Mutating merged must not affect a's item dicts.
        merged.items[0]["qty"] = 99
        self.assertEqual(a.items[0]["qty"], 1)

    def test_merge_combines_quantities(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("A", 10, 2)
        b.add("B", 5, 1)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 2)
        a_item = next(i for i in merged.items if i["sku"] == "A")
        self.assertEqual(a_item["qty"], 3)
        # Originals unchanged.
        self.assertEqual(a.items[0]["qty"], 1)
        self.assertEqual(b.items[0]["qty"], 2)


if __name__ == "__main__":
    unittest.main()
