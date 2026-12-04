from shop.exceptions import InvalidInput
from shop.ids import new_id
from shop.models.cart_line import CartLine
from shop.validation import need_text


class Order:
    """A purchase by one customer.

    Status is PAID after a successful payment, or CANCELLED when the payment
    was declined. Declined orders are kept so the history shows what happened.
    """

    PAID = "paid"
    CANCELLED = "cancelled"
    _STATUSES = {PAID, CANCELLED}

    def __init__(self, customer_id, lines, paid_with, status=PAID, order_id=None):
        """Create an order from a customer id, line items and a payment description."""
        if not lines:
            raise InvalidInput("An order needs at least one item.")
        if status not in self._STATUSES:
            raise InvalidInput(f"Unknown order status '{status}'.")
        self.order_id = order_id or new_id("order")
        self.customer_id = need_text(customer_id, "Customer id")
        self._lines = [line.copy() for line in lines]
        self.paid_with = need_text(paid_with, "Payment method")
        self._status = status

    @property
    def lines(self):
        """Copy of the ordered lines."""
        return [line.copy() for line in self._lines]

    @property
    def status(self):
        """PAID or CANCELLED."""
        return self._status

    @property
    def total(self):
        """Sum of the line totals."""
        total = 0
        for line in self._lines:
            total += line.line_total
        return round(total, 2)

    def summary(self):
        """Printable receipt: header line, one line per item, total."""
        receipt = [f"Order {self.order_id} | {self._status.upper()} | {self.paid_with}"]
        receipt += [f"    {line}" for line in self._lines]
        receipt.append(f"    Total: ${self.total:.2f}")
        return "\n".join(receipt)

    def to_dict(self):
        """JSON form. Keys 'items' and 'payment_method' match data/orders.json."""
        return {
            "order_id": self.order_id,
            "customer_id": self.customer_id,
            "items": [line.to_dict() for line in self._lines],
            "payment_method": self.paid_with,
            "status": self._status,
        }

    @classmethod
    def from_dict(cls, record):
        """Inverse of to_dict."""
        return cls(
            customer_id=record["customer_id"],
            lines=[CartLine.from_dict(item) for item in record["items"]],
            paid_with=record["payment_method"],
            status=record["status"],
            order_id=record["order_id"],
        )
