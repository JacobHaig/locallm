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
        """Calculate final total after discount and tax."""
        subtotal = sum(i["price"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        final_total = discounted * (1 + tax_rate)
        return round(final_total, 2)

    def cheapest(self, n):
        """Return up to n cheapest items sorted by price ascending."""
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        """Serialize cart items to JSON file and ensure the file is closed."""
        with open(path, "w") as f:
            json.dumps(self.items, f)

    @classmethod
    def load(cls, path):
        """Load cart items from a JSON file, safely handling file/parse errors."""
        try:
            with open(path, "r") as f:
                items = json.load(f)
            return cls(items)
        except (FileNotFoundError, json.JSONDecodeError):
            return cls()


def merge(a, b):
    """Create a new Cart instance combining items from carts a and b."""
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# =====================================================================
# unittest Tests
# =====================================================================
class TestCartModule(unittest.TestCase):

    def test_init_mutable_default(self):
        """Bug 1: Verify default argument does not share mutable state across instances."""
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10, 1)
        self.assertEqual(c2.items, [])  # c2 should remain empty

    def test_add_accumulates_qty(self):
        """Bug 2: Verify adding an existing SKU accumulates quantity rather than overwriting."""
        cart = Cart()
        cart.add("SKU1", 10, 2)
        cart.add("SKU1", 10, 3)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_total_discount_and_tax(self):
        """Bug 3 & 4: Verify discount percentage and tax calculation correctness."""
        cart = Cart()
        cart.add("A", 100, 1)
        # Expected: subtotal=100, discount=10% -> 90, tax=20% -> 108.00
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 108.0)

    def test_cheapest_returns_cheapest(self):
        """Bug 5: Verify cheapest returns cheapest items sorted ascending and correct count."""
        cart = Cart()
        cart.add("X", 100, 1)
        cart.add("Y", 30, 1)
        cart.add("Z", 50, 1)
        result = cart.cheapest(2)
        # Expected: [{'sku': 'Y', 'price': 30, 'qty': 1}, {'sku': 'Z', 'price': 50, 'qty': 1}]
        self.assertEqual(result[0]["price"], 30)
        self.assertEqual(result[1]["price"], 50)
        self.assertEqual(len(result), 2)

    def test_save_file_closed(self):
        """Bug 6: Verify save() properly closes the file handle."""
        cart = Cart()
        cart.add("A", 5, 2)
        temp_path = "test_cart_save.json"
        cart.save(temp_path)
        with open(temp_path) as f:
            data = json.load(f)
        self.assertEqual(data[0]["qty"], 2)
        self.assertTrue(os_file_exists := __import__("os").path.exists(temp_path))
        __import__("os").remove(temp_path)

    def test_load_missing_file_returns_empty(self):
        """Bug 7: Verify load() handles missing files gracefully and closes file."""
        cart = Cart.load("non_existent_file.json")
        self.assertEqual(cart.items, [])

    def test_merge_does_not_mutate_source(self):
        """Bug 8: Verify merge() returns a new Cart without mutating inputs."""
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("B", 20, 1)
        merged = merge(a, b)
        # a should remain unchanged
        self.assertEqual(len(a.items), 1)
        # merged should contain both items
        self.assertEqual(len(merged.items), 2)
        self.assertIn("A", [i["sku"] for i in merged.items])
        self.assertIn("B", [i["sku"] for i in merged.items])


if __name__ == "__main__":
    unittest.main()
