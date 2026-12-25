import json
import os
import tempfile
import unittest
import unittest.mock


class Cart:
    def __init__(self, items=None):
        self.items = [dict(item) for item in items] if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items[:] = [item for item in self.items if item["sku"] != sku]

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
            with open(path, "r") as f:
                return cls(json.load(f))
        except (OSError, ValueError):
            return cls()


def merge(a, b):
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class _TrackingFile:
    """File-like object recording whether the context manager was exited."""

    def __init__(self, read_data=None):
        self._read_data = read_data
        self.closed = False
        self.exited = False
        self.written = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.exited = True
        self.close()
        return False

    def write(self, data):
        self.written.append(data)
        return len(data)

    def read(self, *args, **kwargs):
        return self._read_data or ""

    def close(self):
        self.closed = True


class TestCartInit(unittest.TestCase):
    def test_default_carts_are_independent(self):
        a = Cart()
        b = Cart()
        a.add("A", 10, 1)
        self.assertEqual(b.items, [])
        b.add("B", 20, 1)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])

    def test_init_copies_passed_list(self):
        initial = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(initial)
        initial.append({"sku": "B", "price": 20, "qty": 1})
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])
        cart.add("C", 30, 1)
        self.assertEqual(len(initial), 2)
        initial[0]["qty"] = 99
        self.assertEqual(cart.items[0]["qty"], 1)


class TestCartAdd(unittest.TestCase):
    def test_add_new_sku(self):
        cart = Cart()
        cart.add("A", 10, 2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_add_existing_sku_increments_qty(self):
        cart = Cart()
        cart.add("A", 10, 2)
        cart.add("A", 10, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_add_different_skus(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        self.assertEqual(len(cart.items), 2)


class TestCartRemove(unittest.TestCase):
    def test_remove_existing(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_all_duplicate_skus(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_preserves_order_of_remaining(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.add("C", 30)
        cart.remove("B")
        self.assertEqual([i["sku"] for i in cart.items], ["A", "C"])

    def test_remove_missing_is_noop(self):
        cart = Cart()
        cart.add("A", 10)
        cart.remove("ZZZ")
        self.assertEqual(len(cart.items), 1)


class TestCartTotal(unittest.TestCase):
    def test_total_includes_qty(self):
        cart = Cart()
        cart.add("A", 10, 3)
        self.assertEqual(cart.total(tax_rate=0), 30.0)

    def test_total_applies_discount_as_percentage(self):
        cart = Cart()
        cart.add("A", 100, 1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)
        self.assertEqual(cart.total(discount_percent=20, tax_rate=0), 80.0)

    def test_total_adds_tax(self):
        cart = Cart()
        cart.add("A", 100, 1)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_total_combined_qty_discount_and_tax(self):
        cart = Cart()
        cart.add("A", 10, 2)  # subtotal 20 -> -10% = 18 -> +20% tax = 21.6
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 21.6)


class TestCartCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
            {"sku": "C", "price": 20, "qty": 1},
        ])

    def test_cheapest_returns_cheapest_first(self):
        result = self.cart.cheapest(2)
        self.assertEqual([i["price"] for i in result], [10, 20])

    def test_cheapest_returns_exactly_n(self):
        self.assertEqual(len(self.cart.cheapest(1)), 1)
        self.assertEqual(self.cart.cheapest(1)[0]["price"], 10)
        self.assertEqual(len(self.cart.cheapest(2)), 2)
        self.assertEqual(len(self.cart.cheapest(3)), 3)

    def test_cheapest_zero(self):
        self.assertEqual(self.cart.cheapest(0), [])

    def test_cheapest_more_than_available(self):
        result = self.cart.cheapest(10)
        self.assertEqual([i["price"] for i in result], [10, 20, 30])


class TestCartSaveLoad(unittest.TestCase):
    def test_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart = Cart()
            cart.add("A", 10, 2)
            cart.add("B", 20, 1)
            cart.save(path)
            self.assertEqual(Cart.load(path).items, cart.items)

    def test_save_closes_file(self):
        fake = _TrackingFile()
        with unittest.mock.patch("builtins.open", return_value=fake):
            cart = Cart()
            cart.add("A", 10, 1)
            cart.save("dummy.json")
        self.assertTrue(fake.exited)
        self.assertTrue(fake.closed)

    def test_load_closes_file(self):
        data = json.dumps([{"sku": "A", "price": 10, "qty": 1}])
        fake = _TrackingFile(read_data=data)
        with unittest.mock.patch("builtins.open", return_value=fake):
            cart = Cart.load("dummy.json")
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertTrue(fake.exited)
        self.assertTrue(fake.closed)

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(Cart.load(os.path.join(tmp, "nope.json")).items, [])

    def test_load_corrupt_json_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("{not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_propagates_keyboard_interrupt(self):
        with unittest.mock.patch("builtins.open", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load("dummy.json")

    def test_load_propagates_system_exit(self):
        with unittest.mock.patch("builtins.open", side_effect=SystemExit(1)):
            with self.assertRaises(SystemExit):
                Cart.load("dummy.json")

    def test_load_empty_carts_are_independent(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "nope.json")
            first = Cart.load(missing)
            first.add("A", 10, 1)
            second = Cart.load(missing)
            self.assertEqual(second.items, [])


class TestMerge(unittest.TestCase):
    def test_merge_combines_and_sums_quantities(self):
        a = Cart()
        a.add("A", 10, 1)
        a.add("B", 20, 1)
        b = Cart()
        b.add("A", 10, 2)
        b.add("C", 30, 3)
        merged = merge(a, b)
        by_sku = {item["sku"]: item for item in merged.items}
        self.assertEqual(by_sku["A"]["qty"], 3)
        self.assertEqual(by_sku["B"]["qty"], 1)
        self.assertEqual(by_sku["C"]["qty"], 3)

    def test_merge_returns_new_cart(self):
        a, b = Cart(), Cart()
        a.add("A", 10, 1)
        b.add("B", 20, 1)
        merged = merge(a, b)
        self.assertIsInstance(merged, Cart)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)

    def test_merge_does_not_mutate_a(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("A", 10, 2)
        snapshot = [dict(item) for item in a.items]
        merge(a, b)
        self.assertEqual(a.items, snapshot)

    def test_merge_does_not_mutate_b(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("A", 10, 2)
        snapshot = [dict(item) for item in b.items]
        merge(a, b)
        self.assertEqual(b.items, snapshot)

    def test_merge_same_cart_doubles_without_mutating_original(self):
        a = Cart()
        a.add("A", 10, 1)
        merged = merge(a, a)
        self.assertEqual(merged.items[0]["qty"], 2)
        self.assertEqual(a.items[0]["qty"], 1)


if __name__ == "__main__":
    unittest.main()
