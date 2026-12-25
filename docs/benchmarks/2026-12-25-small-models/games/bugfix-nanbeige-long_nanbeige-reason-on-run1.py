import json
import os
import tempfile
import unittest


class Cart:
    def __init__(self, items=[]):
        # Preserve public signature, but copy the input list to avoid mutable-default/aliasing bugs.
        self.items = list(items) if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["price"] = price
                item["qty"] = qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Build a new list instead of removing while iterating over the same list.
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
        discounted = subtotal * (1.0 - discount_percent / 100.0)
        return round(discounted * (1.0 + tax_rate), 2)

    def cheapest(self, n):
        if n <= 0:
            return []
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls(data)


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCartCorrections(unittest.TestCase):
    def test_mutable_default_and_aliasing(self):
        # Catches bugs 1 & 2: shared mutable default and external list aliasing.
        c1 = Cart()
        c1.add("sku-a", 10, 2)
        c2 = Cart()
        self.assertEqual(c2.items, [])

        external = [{"sku": "x", "price": 1, "qty": 1}]
        cart = Cart(external)
        external.append({"sku": "y", "price": 2, "qty": 2})
        self.assertEqual([i["sku"] for i in cart.items], ["x"])

    def test_add_updates_price_for_existing_sku(self):
        # Catches bug 3: add ignored the provided price on existing SKU.
        cart = Cart()
        cart.add("sku", 10, 1)
        cart.add("sku", 20, 2)
        self.assertEqual(cart.items[0], {"sku": "sku", "price": 20, "qty": 2})

    def test_remove_does_not_mutate_list_while_iterating(self):
        # Catches bug 4: list mutation during iteration.
        cart = Cart()
        cart.add("a", 1, 1)
        cart.add("b", 2, 1)
        cart.add("a", 3, 1)
        cart.remove("a")
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["sku"], "b")

    def test_total_discount_and_tax(self):
        # Catches bug 5: incorrect discount percentage and missing base + tax calculation.
        cart = Cart()
        cart.add("item", 100, 1)
        self.assertEqual(cart.total(), 120.0)                 # no discount, 20% tax
        self.assertEqual(cart.total(discount_percent=20), 96.0)  # 20% off then 20% tax

    def test_cheapest_returns_n_cheapest_ascending(self):
        # Catches bug 6: wrong sort direction and wrong slice length.
        cart = Cart()
        cart.add("a", 100, 1)
        cart.add("b", 30, 1)
        cart.add("c", 20, 1)
        cart.add("d", 50, 1)
        self.assertEqual([i["sku"] for i in cart.cheapest(2)], ["c", "b"])
        self.assertEqual(len(cart.cheapest(10)), 4)

    def test_save_and_load_roundtrip(self):
        # Catches save/load correctness, including proper file handling and JSON round-trip.
        cart = Cart()
        cart.add("x", 1.5, 2)
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_load_invalid_path_raises_instead_of_silent_empty(self):
        # Catches bug 8: broad exception swallowing and missing file-handle cleanup.
        with self.assertRaises(FileNotFoundError):
            Cart.load("/definitely/not/a/real/file.json")

    def test_merge_returns_independent_cart_and_does_not_mutate_inputs(self):
        # Catches bug 9: merge aliases/mutates input cart a.
        a = Cart()
        b = Cart()
        a.add("shared", 10, 1)
        b.add("y", 20, 1)
        b.add("z", 30, 2)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(b.items), 2)
        self.assertEqual(len(merged.items), 3)

        b.add("shared", 25, 2)
        merged = merge(a, b)
        self.assertEqual(merged.items[0]["price"], 25)
        self.assertEqual(merged.items[0]["qty"], 2)
        self.assertEqual(len(merged.items), 3)


if __name__ == "__main__":
    unittest.main()
