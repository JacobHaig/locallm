import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    def __init__(self, items=None):
        self.items = list(items) if items is not None else []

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
        if n <= 0:
            return []
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r") as f:
                data = json.load(f)
        except (OSError, ValueError):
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


class TestCartInit(unittest.TestCase):
    def test_default_items_not_shared_between_instances(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])
        self.assertEqual(len(c1.items), 1)

    def test_init_copies_passed_list(self):
        initial = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(initial)
        initial.append({"sku": "B", "price": 20, "qty": 1})
        self.assertEqual(len(cart.items), 1)
        cart.add("C", 30)
        self.assertEqual(len(initial), 2)  # external list not mutated by cart

    def test_init_with_items(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 2}])
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])


class TestCartAdd(unittest.TestCase):
    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_add_existing_sku_increments_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("A", 10, qty=3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_add_existing_sku_default_qty_increments_by_one(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("A", 10)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 2)


class TestCartRemove(unittest.TestCase):
    def test_remove_existing(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_nonexistent_is_noop(self):
        cart = Cart()
        cart.add("A", 10)
        cart.remove("ZZZ")
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])

    def test_remove_removes_all_duplicates(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 5, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 5, "qty": 1}])


class TestCartTotal(unittest.TestCase):
    def test_total_accounts_for_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=3)
        self.assertEqual(cart.total(tax_rate=0), 30.0)

    def test_total_applies_discount_as_percent_of_subtotal(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_applies_tax_on_top(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_total_combines_qty_discount_and_tax(self):
        cart = Cart()
        cart.add("A", 50, qty=2)   # 100
        cart.add("B", 100, qty=1)  # 100 -> subtotal 200
        # 200 * 0.75 * 1.10 = 165.0
        self.assertEqual(cart.total(discount_percent=25, tax_rate=0.1), 165.0)

    def test_total_empty_cart(self):
        self.assertEqual(Cart().total(), 0.0)


class TestCartCheapest(unittest.TestCase):
    def _cart(self):
        cart = Cart()
        cart.add("expensive", 30)
        cart.add("cheap", 10)
        cart.add("middle", 20)
        return cart

    def test_cheapest_returns_cheapest_in_ascending_order(self):
        result = self._cart().cheapest(2)
        self.assertEqual([i["price"] for i in result], [10, 20])

    def test_cheapest_returns_exactly_n_items(self):
        self.assertEqual(len(self._cart().cheapest(3)), 3)
        self.assertEqual(len(self._cart().cheapest(1)), 1)

    def test_cheapest_n_larger_than_cart(self):
        result = self._cart().cheapest(10)
        self.assertEqual([i["price"] for i in result], [10, 20, 30])

    def test_cheapest_zero_returns_empty(self):
        self.assertEqual(self._cart().cheapest(0), [])


class TestCartSaveLoad(unittest.TestCase):
    def test_save_load_roundtrip(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("B", 20, qty=1)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_save_uses_context_manager_and_closes_file(self):
        handle = mock.MagicMock()
        with mock.patch("builtins.open", return_value=handle) as mock_open:
            Cart([{"sku": "A", "price": 10, "qty": 1}]).save("dummy.json")
            handle.__enter__.assert_called_once()
            handle.__exit__.assert_called_once()
            handle.__enter__.return_value.write.assert_called_once_with(
                json.dumps([{"sku": "A", "price": 10, "qty": 1}])
            )

    def test_load_uses_context_manager_and_closes_file(self):
        handle = mock.MagicMock()
        handle.__enter__.return_value.read.return_value = (
            '[{"sku": "A", "price": 10, "qty": 1}]'
        )
        with mock.patch("builtins.open", return_value=handle):
            cart = Cart.load("dummy.json")
            self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])
            handle.__enter__.assert_called_once()
            handle.__exit__.assert_called_once()

    def test_load_missing_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(Cart.load(os.path.join(tmp, "nope.json")).items, [])

    def test_load_corrupt_json_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_propagates_unexpected_errors(self):
        with mock.patch("builtins.open", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                Cart.load("x.json")


class TestMerge(unittest.TestCase):
    def test_merge_returns_new_cart_and_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("B", 20, qty=2)
        a_before = list(a.items)
        b_before = list(b.items)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, a_before)
        self.assertEqual(b.items, b_before)
        self.assertEqual(len(merged.items), 2)

    def test_merge_combines_distinct_items(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("B", 20, qty=2)
        merged = merge(a, b)
        self.assertEqual(
            {i["sku"]: i["qty"] for i in merged.items}, {"A": 1, "B": 2}
        )

    def test_merge_combines_quantities_for_same_sku(self):
        a = Cart()
        a.add("A", 10, qty=2)
        b = Cart()
        b.add("A", 10, qty=3)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 5)


if __name__ == "__main__":
    unittest.main()
