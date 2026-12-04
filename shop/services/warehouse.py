from shop.exceptions import OutOfStockError


class Warehouse:
    """Every stock movement goes through here. The counts live on the Product
    objects inside the Catalog; Warehouse only moves them, so there is one number
    per product to keep right."""

    def __init__(self, catalog):
        """Work on the given catalog's products."""
        self._catalog = catalog

    def on_hand(self, product_id):
        """Units currently on the shelf."""
        return self._catalog.get(product_id).stock_quantity

    def check_enough(self, lines):
        """Raise OutOfStockError if any line asks for more than the shelf holds."""
        for line in lines:
            product = self._catalog.get(line.product_id)
            if line.qty > product.stock_quantity:
                raise OutOfStockError(
                    f"Only {product.stock_quantity} of '{product.name}' in stock "
                    f"(order needs {line.qty}).")

    def pick(self, lines):
        """Take stock for a whole order or for none of it: check every line first,
        so a shortage on line 3 never leaves lines 1 and 2 already deducted."""
        self.check_enough(lines)
        for line in lines:
            self._catalog.get(line.product_id).take_stock(line.qty)

    def put_back(self, lines):
        """Return stock after a declined payment."""
        for line in lines:
            self._catalog.get(line.product_id).add_stock(line.qty)

    def receive(self, actor, product_id, qty):
        """Admin only: book a delivery of new units."""
        actor.need("manage_inventory")
        self._catalog.get(product_id).add_stock(qty)
