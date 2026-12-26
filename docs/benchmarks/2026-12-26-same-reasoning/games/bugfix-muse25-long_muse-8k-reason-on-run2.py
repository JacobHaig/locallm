import json
import os
import tempfile
import unittest
from unittest.mock import mock_open, patch


class Cart:
    def __init__(self, items=None):
        # Copy list and each dict so default/caller data is never shared.
        self.items = [dict(item) for item in items] if items is not None else []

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
                data = json.load(f)
            return cls(data)
        except Exception:
            return cls()


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCartInit(unittest.TestCase):
    def test_default_carts_do_not_share_items(self):
        c1 = Cart()
        c1.add("A", 10, 1)
        c2 = Cart()
        self.assertEqual(c2.items, [])
        self.assertEqual(len(c1.items), 1)

    def test_init_does_not_alias_passed_list_or_dicts(self):
        original = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(original)
        cart.add("A", 10, 2)
        self.assertEqual(original[0]["qty"], 1)
        cart.add("B", 5, 1)
        self.assertEqual(len(original), 1)
        original.append({"sku": "C", "price": 1, "qty": 1})
        self.assertNotIn("C", [i["sku"] for i in cart.items])


class TestAdd(unittest.TestCase):
    def test_add_existing_sku_accumulates_qty(self):
        cart = Cart()
        cart.add("A", 10, 2)
        cart.add("A", 10, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_add_new_sku_appends(self):
        cart = Cart()
        cart.add("A", 10, 1)
        cart.add("B", 20, 2)
        self.assertEqual(cart.items, [
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 20, "qty": 2},
        ])


class TestRemove(unittest.TestCase):
    def test_remove_deletes_all_matching_and_preserves_others(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 20, "qty": 1},
            {"sku": "A", "price": 10, "qty": 3},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_nonexistent_is_noop(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 1}])
        cart.remove("ZZZ")
        self.assertEqual(len(cart.items), 1)


class TestTotal(unittest.TestCase):
    def test_total_multiplies_price_by_qty(self):
        cart = Cart()
        cart.add("A", 10, 3)
        cart.add("B", 20, 2)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 70)

    def test_total_discount_is_percentage_of_subtotal(self):
        cart = Cart([{"sku": "A", "price": 100, "qty": 1}])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90)

    def test_total_adds_tax_instead_of_replacing(self):
        cart = Cart([{"sku": "A", "price": 100, "qty": 1}])
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120)

    def test_total_combines_discount_qty_and_tax(self):
        cart = Cart()
        cart.add("A", 50, 2)  # subtotal 100
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 108)

    def test_total_empty_cart_is_zero(self):
        self.assertEqual(Cart().total(), 0)


class TestCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
            {"sku": "C", "price": 20, "qty": 1},
        ])

    def test_cheapest_returns_lowest_first(self):
        result = self.cart.cheapest(2)
        self.assertEqual([i["price"] for i in result], [10, 20])

    def test_cheapest_returns_exactly_n(self):
        self.assertEqual(len(self.cart.cheapest(3)), 3)
        self.assertEqual(len(self.cart.cheapest(1)), 1)
        self.assertEqual(self.cart.cheapest(1)[0]["price"], 10)


class TestSaveLoad(unittest.TestCase):
    def test_save_and_load_roundtrip(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 2}])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            self.assertEqual(Cart.load(path).items, cart.items)

    def test_save_uses_context_manager(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 1}])
        with patch("builtins.open", mock_open()) as m:
            cart.save("cart.json")
            m.assert_called_once_with("cart.json", "w")
            m().__enter__.assert_called_once()

    def test_load_uses_context_manager(self):
        data = json.dumps([{"sku": "A", "price": 10, "qty": 2}])
        with patch("builtins.open", mock_open(read_data=data)) as m:
            cart = Cart.load("cart.json")
            self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])
            m().__enter__.assert_called_once()

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(Cart.load(os.path.join(tmp, "missing.json")).items, [])

    def test_load_corrupt_json_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_keyboard_interrupt(self):
        with patch("builtins.open", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load("x.json")

    def test_load_does_not_swallow_system_exit(self):
        with patch("builtins.open", side_effect=SystemExit(1)):
            with self.assertRaises(SystemExit):
                Cart.load("x.json")


class TestMerge(unittest.TestCase):
    def test_merge_does_not_mutate_inputs(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([{"sku": "B", "price": 20, "qty": 1}])
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "B", "price": 20, "qty": 1}])
        self.assertEqual({i["sku"] for i in merged.items}, {"A", "B"})

    def test_merge_sums_quantities_for_same_sku(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 2}])
        b = Cart([{"sku": "A", "price": 10, "qty": 3}])
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 5)
        self.assertEqual(a.items[0]["qty"], 2)
        self.assertEqual(b.items[0]["qty"], 3)

    def test_merge_result_is_independent(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([{"sku": "B", "price": 20, "qty": 1}])
        merged = merge(a, b)
        merged.add("C", 5, 1)
        merged.add("A", 10, 10)
        self.assertNotIn("C", [i["sku"] for i in a.items])
        self.assertEqual(a.items[0]["qty"], 1)


if __name__ == "__main__":
    unittest.main()
