import json
import os
import tempfile
import unittest
from unittest.mock import patch


class Cart:
    def __init__(self, items=None):
        if items is None:
            self.items = []
        else:
            # Copy each item dict so external mutation cannot leak in
            # and cart mutation cannot leak out.
            self.items = [dict(item) for item in items]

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
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.items, f)

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return cls(data)
        except (OSError, ValueError, TypeError):
            return cls()


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class _TrackingFile:
    """Wrap a real file and record whether it was closed."""

    def __init__(self, real):
        self._real = real
        self.closed = False

    def write(self, data):
        return self._real.write(data)

    def read(self, *args, **kwargs):
        return self._real.read(*args, **kwargs)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True
        self._real.close()
        return False

    def close(self):
        self.closed = True
        self._real.close()


class TestCartInit(unittest.TestCase):
    def test_default_carts_do_not_share_items(self):
        cart1 = Cart()
        cart1.add("A", 10.0)
        cart2 = Cart()
        self.assertEqual(cart2.items, [])

    def test_init_copies_input_list(self):
        source = [{"sku": "A", "price": 10.0, "qty": 1}]
        cart = Cart(source)
        source.append({"sku": "B", "price": 5.0, "qty": 1})
        source[0]["qty"] = 99
        self.assertEqual(cart.items, [{"sku": "A", "price": 10.0, "qty": 1}])
        cart.add("C", 7.0)
        self.assertEqual(len(source), 2)


class TestCartAdd(unittest.TestCase):
    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10.0, qty=2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10.0, "qty": 2}])

    def test_add_existing_sku_accumulates_qty(self):
        cart = Cart()
        cart.add("A", 10.0, qty=2)
        cart.add("A", 10.0, qty=3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)


class TestCartRemove(unittest.TestCase):
    def test_remove_existing_item(self):
        cart = Cart()
        cart.add("A", 10.0)
        cart.add("B", 20.0)
        cart.add("C", 30.0)
        cart.remove("B")
        self.assertEqual([i["sku"] for i in cart.items], ["A", "C"])

    def test_remove_all_consecutive_duplicates(self):
        cart = Cart([
            {"sku": "A", "price": 10.0, "qty": 1},
            {"sku": "A", "price": 10.0, "qty": 1},
            {"sku": "A", "price": 10.0, "qty": 1},
            {"sku": "B", "price": 20.0, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B"])

    def test_remove_nonexistent_leaves_cart_unchanged(self):
        cart = Cart()
        cart.add("A", 10.0)
        cart.remove("Z")
        self.assertEqual(cart.items, [{"sku": "A", "price": 10.0, "qty": 1}])


class TestCartTotal(unittest.TestCase):
    def test_total_multiplies_price_by_qty(self):
        cart = Cart()
        cart.add("A", 10.0, qty=3)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 30.0)

    def test_total_discount_percent_of_subtotal(self):
        cart = Cart()
        cart.add("A", 100.0, qty=1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)
        self.assertEqual(cart.total(discount_percent=50, tax_rate=0), 50.0)

    def test_total_adds_tax(self):
        cart = Cart()
        cart.add("A", 100.0, qty=1)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 120.0)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.1), 110.0)

    def test_total_discount_and_tax_combined(self):
        cart = Cart()
        cart.add("A", 100.0, qty=2)  # subtotal 200
        # 200 * 0.9 = 180; 180 * 1.1 = 198
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.1), 198.0)


class TestCheapest(unittest.TestCase):
    def test_cheapest_returns_n_cheapest_ascending(self):
        cart = Cart([
            {"sku": "A", "price": 30.0, "qty": 1},
            {"sku": "B", "price": 10.0, "qty": 1},
            {"sku": "C", "price": 20.0, "qty": 1},
            {"sku": "D", "price": 40.0, "qty": 1},
        ])
        result = cart.cheapest(2)
        self.assertEqual([i["price"] for i in result], [10.0, 20.0])

    def test_cheapest_one(self):
        cart = Cart([
            {"sku": "A", "price": 30.0, "qty": 1},
            {"sku": "B", "price": 10.0, "qty": 1},
        ])
        self.assertEqual(len(cart.cheapest(1)), 1)
        self.assertEqual(cart.cheapest(1)[0]["price"], 10.0)

    def test_cheapest_three(self):
        cart = Cart([
            {"sku": "A", "price": 30.0, "qty": 1},
            {"sku": "B", "price": 10.0, "qty": 1},
            {"sku": "C", "price": 20.0, "qty": 1},
        ])
        self.assertEqual(
            [i["price"] for i in cart.cheapest(3)], [10.0, 20.0, 30.0]
        )


class TestSaveLoad(unittest.TestCase):
    def test_save_load_roundtrip(self):
        cart = Cart()
        cart.add("A", 10.0, qty=2)
        cart.add("B", 20.0, qty=1)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)

    def test_save_writes_valid_json(self):
        cart = Cart([{"sku": "A", "price": 10.0, "qty": 1}])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            with open(path, encoding="utf-8") as f:
                self.assertEqual(json.load(f), cart.items)

    def test_save_closes_file(self):
        import builtins

        real_open = builtins.open
        created = []

        def tracking_open(path, mode="r", *args, **kwargs):
            real = real_open(path, mode, *args, **kwargs)
            wrapper = _TrackingFile(real)
            created.append(wrapper)
            return wrapper

        cart = Cart([{"sku": "A", "price": 10.0, "qty": 1}])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with patch("builtins.open", side_effect=tracking_open):
                cart.save(path)
        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].closed, "save() did not close the file")

    def test_load_closes_file(self):
        import builtins

        real_open = builtins.open
        created = []

        def tracking_open(path, mode="r", *args, **kwargs):
            real = real_open(path, mode, *args, **kwargs)
            wrapper = _TrackingFile(real)
            created.append(wrapper)
            return wrapper

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump([{"sku": "A", "price": 10.0, "qty": 1}], f)
            with patch("builtins.open", side_effect=tracking_open):
                loaded = Cart.load(path)
        self.assertEqual(loaded.items, [{"sku": "A", "price": 10.0, "qty": 1}])
        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].closed, "load() did not close the file")

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = Cart.load(os.path.join(tmp, "missing.json"))
        self.assertEqual(loaded.items, [])

    def test_load_corrupt_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write("not json")
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, [])

    def test_load_does_not_swallow_unexpected_exceptions(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump([], f)
            with patch("json.load", side_effect=RuntimeError("boom")):
                with self.assertRaises(RuntimeError):
                    Cart.load(path)


class TestMerge(unittest.TestCase):
    def test_merge_combines_and_does_not_mutate_inputs(self):
        a = Cart([{"sku": "A", "price": 10.0, "qty": 1}])
        b = Cart([
            {"sku": "A", "price": 10.0, "qty": 2},
            {"sku": "B", "price": 5.0, "qty": 1},
        ])
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertEqual(
            merged.items,
            [
                {"sku": "A", "price": 10.0, "qty": 3},
                {"sku": "B", "price": 5.0, "qty": 1},
            ],
        )
        self.assertEqual(a.items, [{"sku": "A", "price": 10.0, "qty": 1}])
        self.assertEqual(
            b.items,
            [
                {"sku": "A", "price": 10.0, "qty": 2},
                {"sku": "B", "price": 5.0, "qty": 1},
            ],
        )

    def test_merge_result_is_independent(self):
        a = Cart([{"sku": "A", "price": 10.0, "qty": 1}])
        b = Cart()
        merged = merge(a, b)
        merged.add("C", 1.0)
        self.assertEqual(len(a.items), 1)


if __name__ == "__main__":
    unittest.main()
