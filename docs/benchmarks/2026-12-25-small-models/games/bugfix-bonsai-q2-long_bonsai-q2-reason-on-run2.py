- `Cart.__init__` uses a mutable default `items=[]`, sharing state across instances.
- `Cart.__init__` does not copy a caller-supplied `items` list.
- `Cart.add` overwrites the quantity of an existing SKU instead of adding to it.
- `Cart.add` ignores the supplied price when updating an existing SKU.
- `Cart.remove` modifies the list while iterating, which can skip items or delete multiple matches.
- `Cart.total` computes the subtotal without multiplying each price by its quantity.
- `Cart.total` applies the discount as an absolute subtraction instead of a percentage of the subtotal.
- `Cart.total` returns only the tax amount instead of the discounted subtotal plus tax.
- `Cart.cheapest` sorts by price descending instead of ascending.
- `Cart.cheapest` returns `n - 1` items instead of `n`, and mishandles non-positive `n`.
- `Cart.save` does not close the file it opens.
- `Cart.load` uses a bare `except`, swallowing unrelated errors.
- `Cart.load` does not close the file it opens.
- `Cart.load` does not verify that the loaded JSON is a list.
- `merge` mutates the first cart instead of returning a new merged cart.

```python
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
                item["price"] = price
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for i, item in enumerate(self.items):
            if item["sku"] == sku:
                del self.items[i]
                break

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(item["price"] * item["qty"] for item in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        if n <= 0:
            return []
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            json.dump(self.items, f)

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


class _RecordingFile:
    def __init__(self, content=None):
        self.content = content
        self.written = []
        self.closed = False

    def read(self):
        return self.content

    def write(self, data):
        self.written.append(data)

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


class CartTests(unittest.TestCase):
    def test_mutable_default_not_shared(self):
        first = Cart()
        second = Cart()
        first.add("A", 1.0, 1)
        self.assertEqual(second.items, [])
        self.assertIsNot(first.items, second.items)

    def test_init_copies_provided_items(self):
        items = [{"sku": "A", "price": 1.0, "qty": 1}]
        cart = Cart(items)
        items.append({"sku": "B", "price": 2.0, "qty": 1})
        self.assertEqual(cart.items, [{"sku": "A", "price": 1.0, "qty": 1}])

    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10.0, 2)
       