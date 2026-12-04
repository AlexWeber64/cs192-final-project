from shop.validation import need_nonneg_num, need_pos_int, need_text


class CartLine:
    """One product and a quantity, shared by Cart and Order.

    It keeps its own copy of id, name and price instead of pointing at the
    Product, so an order from last month does not change when an admin reprices
    the product, and still prints if the product later disappears.
    """

    def __init__(self, product_id, name, unit_price, qty):
        """Snapshot the product fields; price and qty are validated."""
        self.product_id = need_text(product_id, "Product id")
        self.name = need_text(name, "Product name")
        self.unit_price = need_nonneg_num(unit_price, "Unit price")
        self.qty = qty

    @property
    def qty(self):
        """Units on this line."""
        return self._qty

    @qty.setter
    def qty(self, value):
        """Quantities must stay positive whole numbers."""
        self._qty = need_pos_int(value)

    @property
    def line_total(self):
        """Price times qty, rounded per line so receipt lines add up to the order total."""
        return round(self.unit_price * self._qty, 2)

    def copy(self):
        """Independent copy: Order stores these, so a retry after a declined card
        can keep editing the cart without touching the order record."""
        return CartLine(self.product_id, self.name, self.unit_price, self._qty)

    def to_dict(self):
        """JSON form. 'quantity' is the key data/orders.json already uses."""
        return {"product_id": self.product_id, "name": self.name,
                "unit_price": self.unit_price, "quantity": self._qty}

    @classmethod
    def from_dict(cls, record):
        """Inverse of to_dict."""
        return cls(record["product_id"], record["name"],
                   record["unit_price"], record["quantity"])

    def __str__(self):
        """One receipt line: '2 x Wireless Mouse @ $24.99 = $49.98'."""
        return f"{self._qty} x {self.name} @ ${self.unit_price:.2f} = ${self.line_total:.2f}"
