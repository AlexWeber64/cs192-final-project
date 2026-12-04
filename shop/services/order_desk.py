from shop.exceptions import InvalidInput
from shop.models.order import Order


class OrderDesk:
    """Turns carts into orders and keeps the order history."""

    def __init__(self, warehouse, orders=None):
        """Use the given warehouse; start with the orders loaded from disk, if any."""
        self._warehouse = warehouse
        self._orders = {}
        for order in orders or []:
            self._orders[order.order_id] = order

    @property
    def orders(self):
        """Copy of every order."""
        return list(self._orders.values())

    def checkout(self, customer, cart, payment):
        """Pay for the cart. Returns a PAID order, or a CANCELLED one if the payment
        was declined. Malformed details or short stock raise and change nothing."""
        customer.need("place_order")
        if cart.is_empty():
            raise InvalidInput("Your cart is empty.")
        cart_lines = cart.lines
        payment.check_details()
        self._warehouse.pick(cart_lines)

        paid = payment.try_charge(cart.total)
        order = Order(customer.user_id, cart_lines, payment.receipt_text(),
                      status=Order.PAID if paid else Order.CANCELLED)
        self._orders[order.order_id] = order
        if paid:
            cart.clear()
        else:
            self._warehouse.put_back(order.lines)
        return order

    def history_for(self, customer):
        """A customer's own orders."""
        customer.need("place_order")
        customer_orders = []
        for order in self._orders.values():
            if order.customer_id == customer.user_id:
                customer_orders.append(order)
        return customer_orders
