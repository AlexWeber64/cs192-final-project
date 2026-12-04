from shop.exceptions import NotFoundError, OutOfStockError
from shop.models.cart_line import CartLine
from shop.validation import need_pos_int


class Cart:
    """What a customer is about to buy. Memory only: it is lost on exit (see README)."""

    def __init__(self):
        """Start empty."""
        self._lines = {}  # product_id -> CartLine

    @property
    def lines(self):
        """Copy of the lines, so callers cannot edit the cart behind its back."""
        return [line.copy() for line in self._lines.values()]

    @property
    def total(self):
        """Sum of all line totals."""
        total = 0
        for line in self._lines.values():
            total += line.line_total
        return round(total, 2)

    def is_empty(self):
        """True when nothing has been added."""
        return not self._lines

    def add(self, product, qty=1):
        """Add units; adding a product already in the cart raises its quantity."""
        qty = need_pos_int(qty)
        have = self._lines.get(product.product_id)
        wanted = qty + (have.qty if have else 0)
        self._check_stock(product, wanted)
        if have:
            have.qty = wanted
        else:
            self._lines[product.product_id] = CartLine(
                product.product_id, product.name, product.price, qty)

    def set_qty(self, product, qty):
        """Replace the quantity of a product that is already in the cart."""
        qty = need_pos_int(qty)
        if product.product_id not in self._lines:
            raise NotFoundError(f"'{product.name}' is not in your cart.")
        self._check_stock(product, qty)
        self._lines[product.product_id].qty = qty

    def drop(self, product_id):
        """Take a product out of the cart."""
        if product_id not in self._lines:
            raise NotFoundError(f"Product '{product_id}' is not in your cart.")
        del self._lines[product_id]

    def clear(self):
        """Empty the cart (after a successful payment)."""
        self._lines.clear()

    def _check_stock(self, product, wanted):
        """Early out-of-stock warning. Nothing is reserved: Warehouse.pick checks
        again at checkout, because stock can drop while a cart sits open."""
        if not product.in_stock():
            raise OutOfStockError(f"'{product.name}' is out of stock.")
        if wanted > product.stock_quantity:
            raise OutOfStockError(
                f"Only {product.stock_quantity} of '{product.name}' in stock "
                f"(your cart would hold {wanted}).")
