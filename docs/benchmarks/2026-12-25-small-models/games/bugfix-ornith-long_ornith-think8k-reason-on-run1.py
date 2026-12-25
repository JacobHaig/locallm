import os
import unittest

from module import Cart, merge


class CartTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mktemp()

    def tearDown(self):
        if os.path.exists(self.tmp):
            os.remove(self.tmp)

    def test_mutate_default_argument(self):
        a = Cart()
        b = Cart()
        a.add("x", 10)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(b.items), 0)

    def test_remove_middle_item(self):
        c = Cart()
        c.add("a", 1)
        c.add("b", 2)
        c.add("c", 3)
        c.remove("b")
        self.assertEqual([i["sku"] for i in c.items], ["a", "c"])

    def test_remove_no_double_sided_effect(self):
        c = Cart()
        c.add("a", 1)
        c.add("a", 2)
        c.add("a", 3)
        c.remove("a")
        # only the first matching item is removed
        self.assertEqual(len(c.items), 2)
        self.assertEqual([i["qty"] for i in c.items], [1, 2])

    def test_remove_nonexistent(self):
        c = Cart()
        c.add("a", 1)
        c.remove("nope")
        self.assertEqual(len(c.items), 1)

    def test_total_with_discount_and_tax(self):
        c = Cart()
        c.add("a", 100)
        c.add("b", 50)
        # subtotal 150, 10% discount -> 135, +20% tax -> 162.00
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.2), 162.00)

    def test_total_no_discount_or_tax(self):
        c = Cart()
        c.add("a", 100)
        c.add("b", 50)
        self.assertEqual(c.total(), 150.00)

    def test_cheapest_returns_n_items_ascending(self):
        c = Cart()
        c.add("expensive", 30)
        c.add("cheap", 10)
        c.add("middle", 20)
        cheapest = c.cheapest(2)
        self.assertEqual(len(cheapest), 2)
        self.assertEqual([i["sku"] for i in cheapest], ["cheap", "middle"])

    def test_cheapest_all_items(self):
        c = Cart()
        c.add("expensive", 30)
        c.add("cheap", 10)
        self.assertEqual(len(c.cheapest(5)), 2)

    def test_save_and_load_roundtrip(self):
        c = Cart()
        c.add("x", 10, 2)
        c.save(self.tmp)
        loaded = Cart.load(self.tmp)
        self.assertEqual(loaded.items, c.items)

    def test_merge_does_not_mutate_first(self):
        a = Cart()
        a.add("x", 10, 2)
        b = Cart()
        b.add("y", 30, 1)
        merged = merge(a, b)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(merged.items), 2)
        self.assertEqual([i["sku"] for i in merged.items], ["x", "y"])


if __name__ == "__main__":
    unittest.main()
