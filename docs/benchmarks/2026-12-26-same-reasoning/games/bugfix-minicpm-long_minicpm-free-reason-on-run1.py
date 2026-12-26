- `Cart.__init__` uses mutable default argument `items=[]`.
- `Cart.remove` modifies the list while iterating over it.
- `Cart.add` overwrites existing quantity instead of incrementing it.
- `Cart.total` subtracts `discount_percent / 100` instead of applying the discount as a percentage.
- `Cart.total` multiplies by `tax_rate` instead of adding tax (`(1 + tax_rate)`).
- `Cart.cheapest` sorts descending and returns `n - 1` items instead of ascending `n` items.
- `Cart.save` opens a file but never closes it.
- `Cart.load` uses a bare `except:` that hides all exceptions.
- `merge` mutates its first argument because it aliases `a`.
- `Cart.load` does not validate that the loaded JSON is a list, so invalid types can corrupt the cart.

```python
import json
import os
import tempfile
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
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for i, item in enumerate(self.items):
            if item["sku"] == sku:
                del self.items[i]
                return

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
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
            with open(path) as f:
                data = json.load(f)
            if not isinstance(data, list):
                return cls()
            return cls(data)
        except (ValueError, FileNotFoundError):
            return cls()


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_cart_init_mutable_default(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])

    def test_add_existing_increments_qty(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("A", 10, 2)
        self.assertEqual(cart.items[0]["qty"], 3)

    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["sku"], "A")
        self.assertEqual(cart.items[0]["qty"], 1)

    def test_remove_first_occurrence(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.add("A", 10)
        cart.remove("A")
        skus = [item["sku"] for item in cart.items]
        self.assertEqual(skus, ["B", "A"])

    def test_total_discount(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        self.assertAlmostEqual(cart.total(discount_percent=10), 32.4)

    def test_total_tax(self):
        cart = Cart()
        cart.add("A", 100)
        self.assertAlmostEqual(cart.total(), 120.0)

    def test_total_no_discount_no_tax(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        self.assertAlmostEqual(cart.total(discount_percent=0, tax_rate=0), 30.0)

    def test_cheapest_ascending_and_count(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.add("C", 30)
        cheapest = cart.cheapest(2)
        self.assertEqual(len(cheapest), 2)
        prices = sorted(item["price"] for item in cheapest)
        self.assertEqual(prices, [10, 20])

    def test_cheapest_zero(self):
        cart = Cart()
        self.assertEqual(cart.cheapest(0), [])

    def test_save_and_load(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        with temp