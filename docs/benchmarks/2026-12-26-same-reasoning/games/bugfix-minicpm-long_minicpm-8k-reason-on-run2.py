import json
import unittest


class Cart:
    def __init__(self, items=None):
        if items is None:
            self.items = []
        else:
            self.items = items

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["price"] = price
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for item in list(self.items):
            if item["sku"] == sku:
                self.items.remove(item)

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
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
        except (FileNotFoundError, json.JSONDecodeError):
            return cls()


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_init_no_shared_items(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])

    def test_add_increments_qty_and_updates_price(self):
        cart = Cart()
        cart.add("A", 10, 2)
        cart.add("A", 20)  # different price, same SKU
        self.assertEqual(cart.items[0]["qty"], 3)
        self.assertEqual(cart.items[0]["price"], 20)

    def test_remove_does_not_skip_items(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.add("C", 30)
        cart.remove("B")
        self.assertEqual([item["sku"] for item in cart.items], ["A", "C"])

    def test_total_applies_discount_and_tax(self):
        cart = Cart()
        cart.add("A", 100)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 108.0)
        self.assertEqual(cart.total(), 120.0)

    def test_cheapest_returns_n_cheapest(self):
        cart = Cart()
        cart.add("A", 100)
        cart.add("B", 50)
        cart.add("C", 75)
        self.assertEqual([item["sku"] for item in cart.cheapest(2)], ["B", "C"])

    def test_save_and_load(self):
        import os
        import tempfile

        cart = Cart()
        cart.add("A", 10)
        fd, path = tempfile.mkstemp()
        os.close(fd)
        try:
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)
        finally:
            os.unlink(path)

    def test_merge_does_not_mutate_inputs(self):
        a = Cart()
        a.add("A", 10, 2)
        b = Cart()
        b.add("B", 20, 1)

        merged = merge(a, b)

        self.assertEqual(len(merged.items), 2)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(b.items), 1)


if __name__ == "__main__":
    unittest.main()
