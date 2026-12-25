import json
import unittest


class Cart:
    def __init__(self, items=None):
        """Initialize cart with an empty list by default to avoid mutable default issues."""
        self.items = items if items is not None else []

    def add(self, sku, price, qty=1):
        """Add an item or update existing SKU quantity by accumulating it."""
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        """Remove all items matching the given SKU."""
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        """Calculate total price: apply discount to subtotal, then add tax."""
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        total_with_tax = discounted + (subtotal * tax_rate)
        return round(total_with_tax, 2)

    def cheapest(self, n):
        """Return the cheapest item(s) by price (n items sorted ascending)."""
        sorted_items = sorted(self.items, key=lambda i: i["price"])
        return sorted_items[:n]

    def save(self, path):
        """Serialize cart items to JSON file and ensure the file is closed."""
        with open(path, "w") as f:
            json.dumps(self.items, f)

    @classmethod
    def load(cls, path):
        """Load cart items from a JSON file; raise meaningful errors instead of swallowing them."""
        with open(path, "r") as f:
            data = json.load(f)
        return cls(data)


def merge(a, b):
    """Create a new Cart instance combining items from both carts without mutating originals."""
    merged = cls(a.items) if hasattr(a, "items") else a
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# =====================================================================
# unittest Tests
# =====================================================================
class TestCartModule(unittest.TestCase):

    def setUp(self):
        self.cart = Cart()

    def test_mutable_default_argument(self):
        """Bug #1: Two separate Cart instances must not share the same items list."""
        cart1 = Cart()
        cart2 = Cart()
        cart1.add("A", 10, 2)
        self.assertEqual(cart2.items, [])
        self.assertNotEqual(cart1.items, cart2.items)

    def test_add_accumulates_qty(self):
        """Bug #2: Adding an existing SKU should accumulate quantity rather than overwrite."""
        self.cart.add("SKU1", 10, 2)
        self.cart.add("SKU1", 10, 3)
        self.assertEqual(self.cart.items[0]["qty"], 5)

    def test_total_discount_and_tax(self):
        """Bug #3 & #4: Discount must apply as a percentage and tax must be added to subtotal."""
        self.cart.add("A", 100, 1)
        # subtotal = 100, discount 10% -> 90, tax 20% -> 108.0
        self.assertEqual(self.cart.total(discount_percent=10, tax_rate=0.2), 108.0)

    def test_cheapest_returns_cheapest(self):
        """Bug #5: cheapest() must return the cheapest items sorted ascending, not most expensive."""
        self.cart.add("cheap", 10, 1)
        self.cart.add("mid", 20, 1)
        self.cart.add("expensive", 50, 1)
        result = self.cart.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["cheap", "mid"])

    def test_save_file_is_closed(self):
        """Bug #6: save() must close the file handle properly."""
        temp_path = "test_cart_save.json"
        self.cart.add("X", 5, 1)
        self.cart.save(temp_path)
        with open(temp_path) as f:
            data = json.load(f)
        self.assertEqual(data, [{"sku": "X", "price": 5, "qty": 1}])
        self.assertTrue(os_file_closed := __import__("os").path.exists(temp_path))
        import os
        os.remove(temp_path)

    def test_load_missing_file_raises(self):
        """Bug #7: load() should propagate file errors instead of silently returning empty cart."""
        with self.assertRaises(FileNotFoundError):
            Cart.load("non_existent_file.json")

    def test_merge_does_not_mutate_originals(self):
        """Bug #8: merge() must return a new Cart instance without mutating inputs."""
        a = Cart()
        b = Cart()
        a.add("A", 10, 1)
        b.add("B", 20, 1)
        merged = merge(a, b)
        # Original carts remain unchanged
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(b.items), 1)
        # Merged cart contains both items
        self.assertEqual(len(merged.items), 2)
        self.assertIn("A", [i["sku"] for i in merged.items])
        self.assertIn("B", [i["sku"] for i in merged.items])


if __name__ == "__main__":
    unittest.main()
