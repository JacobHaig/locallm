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
        except (OSError, json.JSONDecodeError):
            return cls()


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_default_items_not_shared(self):
        a = Cart()
        b = Cart()
        a.add("SKU1", 10)
        self.assertEqual(b.items, [])

    def test_add_accumulates_qty(self):
        cart = Cart()
        cart.add("SKU1", 10, qty=2)
        cart.add("SKU1", 10, qty=3)
        self.assertEqual(cart.items, [{"sku": "SKU1", "price": 10, "qty": 5}])

    def test_remove(self):
        cart = Cart()
        cart.add("SKU1", 10)
        cart.add("SKU2", 20)
        cart.remove("SKU1")
        self.assertEqual(cart.items, [{"sku": "SKU2", "price": 20, "qty": 1}])
        cart.remove("MISSING")
        self.assertEqual(cart.items, [{"sku": "SKU2", "price": 20, "qty": 1}])

    def test_total_uses_qty_discount_and_tax(self):
        cart = Cart()
        cart.add("SKU1", 10, qty=2)  # subtotal 20
        # 20 * (1 - 0.10) * (1 + 0.2) = 21.6
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 21.6)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 20.0)

    def test_cheapest_returns_n_cheapest(self):
        cart = Cart()
        cart.add("EXPENSIVE", 30)
        cart.add("CHEAP", 10)
        cart.add("MIDDLE", 20)
        result = cart.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["CHEAP", "MIDDLE"])

    def test_save_and_load_roundtrip(self):
        import tempfile, os
        cart = Cart()
        cart.add("SKU1", 10, qty=2)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)
            # Missing file returns empty cart, not an exception
            self.assertEqual(Cart.load(os.path.join(tmp, "missing.json")).items, [])

    def test_merge_does_not_mutate_original(self):
        a = Cart()
        a.add("SKU1", 10, qty=1)
        b = Cart()
        b.add("SKU1", 10, qty=2)
        b.add("SKU2", 20, qty=1)
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "SKU1", "price": 10, "qty": 1}])
        self.assertEqual(merged.items, [
            {"sku": "SKU1", "price": 10, "qty": 3},
            {"sku": "SKU2", "price": 20, "qty": 1},
        ])


if __name__ == "__main__":
    unittest.main()
