import json
import os
import tempfile
import unittest


class Cart:
    def __init__(self, items=None):
        if items is None:
            self.items = []
        else:
            self.items = list(items)

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(item["price"] * item["qty"] for item in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        if n <= 0:
            return []
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError):
            return cls()
        if not isinstance(data, list):
            return cls()
        return cls(data)


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_no_shared_default_items_list(self):
        first = Cart()
        second = Cart()
        first.add("A", 10, 1)
        self.assertEqual(second.items, [])

    def test_add_increments_existing_qty(self):
        cart = Cart()
        cart.add("A", 10, 2)
        cart.add("A", 10, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_remove_all_matching_without_iterator_bug(self):
        cart = Cart(
            items=[
                {"sku": "A", "price": 1, "qty": 1},
                {"sku": "A", "price": 1, "qty": 1},
                {"sku": "B", "price": 1, "qty": 1},
            ]
        )
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 1, "qty": 1}])

    def test_total_uses_qty_discount_percent_and_tax(self):
        cart = Cart()
        cart.add("A", 10, 2)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 24.0)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 21.6)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.0), 20.0)

    def test_cheapest_returns_n_cheapest(self):
        cart = Cart(
            items=[
                {"sku": "A", "price": 30, "qty": 1},
                {"sku": "B", "price": 10, "qty": 1},
                {"sku": "C", "price": 20, "qty": 1},
            ]
        )
        self.assertEqual(
            cart.cheapest(2),
            [
                {"sku": "B", "price": 10, "qty": 1},
                {"sku": "C", "price": 20, "qty": 1},
            ],
        )

    def test_cheapest_with_zero_or_negative_n_returns_empty(self):
        cart = Cart()
        cart.add("A", 10, 1)
        self.assertEqual(cart.cheapest(0), [])
        self.assertEqual(cart.cheapest(-1), [])

    def test_save_and_load_roundtrip(self):
        cart = Cart()
        cart.add("A", 10, 1)

        with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as f:
            path = f.name

        try:
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)
        finally:
            os.unlink(path)

    def test_load_missing_file_returns_empty_cart(self):
        cart = Cart.load("this-file-does-not-exist.json")
        self.assertEqual(cart.items, [])

    def test_load_invalid_json_returns_empty_cart(self):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as f:
            f.write("not json")
            path = f.name

        try:
            cart = Cart.load(path)
            self.assertEqual(cart.items, [])
        finally:
            os.unlink(path)

    def test_load_non_list_json_returns_empty_cart(self):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as f:
            f.write(json.dumps({"sku": "A", "price": 10, "qty": 1}))
            path = f.name

        try:
            cart = Cart.load(path)
            self.assertEqual(cart.items, [])
        finally:
            os.unlink(path)

    def test_merge_returns_new_cart_without_mutating_inputs(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("B", 5, 2)

        merged = merge(a, b)

        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "B", "price": 5, "qty": 2}])
        self.assertEqual(
            merged.items,
            [
                {"sku": "A", "price": 10, "qty": 1},
                {"sku": "B", "price": 5, "qty": 2},
            ],
        )

    def test_merge_combines_quantities_for_same_sku(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("A", 10, 2)

        merged = merge(a, b)

        self.assertEqual(merged.items, [{"sku": "A", "price": 10, "qty": 3}])


if __name__ == "__main__":
    unittest.main()
