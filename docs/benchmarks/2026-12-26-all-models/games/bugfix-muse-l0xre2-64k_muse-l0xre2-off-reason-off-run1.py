import copy
import json
import os
import tempfile
import unittest


class Cart:
    def __init__(self, items=None):
        self.items = copy.deepcopy(items) if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for item in list(self.items):
            if item["sku"] == sku:
                self.items.remove(item)
                break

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
        except (FileNotFoundError, json.JSONDecodeError, ValueError):
            return cls()


def merge(a, b):
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_mutable_default_not_shared(self):
        a = Cart()
        b = Cart()
        a.add("SKU1", 10)
        self.assertEqual(b.items, [])

    def test_add_accumulates_quantity(self):
        cart = Cart()
        cart.add("SKU1", 10, qty=2)
        cart.add("SKU1", 10, qty=3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_remove(self):
        cart = Cart()
        cart.add("SKU1", 10)
        cart.add("SKU2", 20)
        cart.remove("SKU1")
        self.assertEqual([i["sku"] for i in cart.items], ["SKU2"])

    def test_total_uses_quantity_discount_and_tax(self):
        cart = Cart()
        cart.add("SKU1", 10, qty=2)  # subtotal 20
        # 10% discount -> 18, 20% tax -> 21.60
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 21.6)
        self.assertEqual(cart.total(), 24.0)  # 20 * 1.2

    def test_cheapest_returns_n_cheapest_ascending(self):
        cart = Cart()
        cart.add("EXPENSIVE", 100)
        cart.add("CHEAP", 10)
        cart.add("MID", 50)
        result = cart.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["CHEAP", "MID"])

    def test_save_load_roundtrip(self):
        cart = Cart()
        cart.add("SKU1", 10, qty=2)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_load_missing_file_returns_empty(self):
        loaded = Cart.load("/nonexistent/path/cart.json")
        self.assertEqual(loaded.items, [])

    def test_merge_does_not_mutate_first_argument(self):
        a = Cart()
        a.add("SKU1", 10, qty=1)
        b = Cart()
        b.add("SKU1", 10, qty=2)
        b.add("SKU2", 20, qty=1)
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "SKU1", "price": 10, "qty": 1}])
        self.assertEqual(
            merged.items,
            [
                {"sku": "SKU1", "price": 10, "qty": 3},
                {"sku": "SKU2", "price": 20, "qty": 1},
            ],
        )


if __name__ == "__main__":
    unittest.main()
