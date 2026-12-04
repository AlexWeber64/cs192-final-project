from getpass import getpass

from shop.app import Storefront
from shop.exceptions import InvalidInput, ShopError
from shop.models.order import Order
from shop.models.payment import CardPay, PayPalPay
from shop.models.product import ProductFactory


class Session:
    """Remembers who is logged in (None means a guest)."""

    def __init__(self):
        """Start as a guest."""
        self.user = None


def ask(prompt):
    """Prompt for one line and strip it."""
    return input(prompt).strip()


def ask_num(prompt, cast=int, optional=False):
    """Read a number; blank gives None when optional (price filters)."""
    text = ask(prompt)
    if optional and not text:
        return None
    try:
        return cast(text)
    except ValueError:
        raise InvalidInput("Please enter a valid number.")


def show_products(products):
    """Print each product listing, or a notice if the list is empty."""
    if not products:
        print("No products found.")
    for product in products:
        print(product.listing_line())


def browse(shop, session):
    """Menu: list the whole catalog."""
    show_products(shop.catalog.search())


def search(shop, session):
    """Menu: ask for words and filters, then list the matches."""
    types = "/".join(ProductFactory.type_names())
    show_products(shop.catalog.search(
        query=ask("Search words (blank for all): "),
        product_type=ask(f"Type ({types}, blank for any): ") or None,
        min_price=ask_num("Minimum price (blank for none): ", float, optional=True),
        max_price=ask_num("Maximum price (blank for none): ", float, optional=True),
        in_stock_only=ask("Only in stock? (y/n): ").lower() == "y",
    ))


def register(shop, session):
    """Menu: open a customer account."""
    customer = shop.accounts.register(ask("Username: "), ask("Email: "), getpass("Password: "))
    print(f"Account created for {customer.username}. You can log in now.")


def login(shop, session):
    """Menu: log in and remember who it was."""
    session.user = shop.accounts.login(ask("Username: "), getpass("Password: "))
    print(f"Welcome, {session.user.username} ({session.user.role})!")


def logout(shop, session):
    """Menu: log out and go back to guest."""
    shop.accounts.logout(session.user)
    session.user = None
    print("Logged out.")


def add_to_cart(shop, session):
    """Menu: add units of a product to the cart."""
    product = shop.catalog.get(ask("Product id: "))
    session.user.cart.add(product, ask_num("Quantity: "))
    print(f"Added. Cart total: ${session.user.cart.total:.2f}")


def view_cart(shop, session):
    """Menu: show cart lines and the total."""
    cart = session.user.cart
    if cart.is_empty():
        print("Your cart is empty.")
        return
    for line in cart.lines:
        print(f"  [{line.product_id}] {line}")
    print(f"  Total: ${cart.total:.2f}")


def change_qty(shop, session):
    """Menu: set a new quantity for a product in the cart."""
    product = shop.catalog.get(ask("Product id: "))
    session.user.cart.set_qty(product, ask_num("New quantity: "))
    print("Cart updated.")


def drop_from_cart(shop, session):
    """Menu: remove a product from the cart."""
    session.user.cart.drop(ask("Product id: "))
    print("Removed from cart.")


def ask_card():
    """Ask for card details and build the payment object."""
    # getpass for the CVV so it isn't echoed (or left in the terminal scrollback)
    return CardPay(ask("Card number (16 digits): "), ask("Expiry (MM/YY): "), getpass("CVV: "))


def ask_paypal():
    """Ask for the PayPal email and build the payment object."""
    return PayPalPay(ask("PayPal email: "))


PAY_CHOICES = {"1": ("Credit card", ask_card), "2": ("PayPal", ask_paypal)}


def checkout(shop, session):
    """Menu: choose how to pay, then pay for the cart."""
    view_cart(shop, session)
    if session.user.cart.is_empty():
        return
    for key, (label, _) in PAY_CHOICES.items():
        print(f"  {key}. {label}")
    choice = ask("Pay with: ")
    if choice not in PAY_CHOICES:
        raise InvalidInput("Please choose one of the listed payment methods.")
    payment = PAY_CHOICES[choice][1]()
    order = shop.desk.checkout(session.user, session.user.cart, payment)
    if order.status == Order.PAID:
        print("Payment successful!")
    else:
        print("Payment was declined. Your cart is unchanged, so you can try again.")
    print(order.summary())


def my_orders(shop, session):
    """Menu: the logged-in customer's order history."""
    orders = shop.desk.history_for(session.user)
    if not orders:
        print("You have no orders yet.")
    for order in orders:
        print(order.summary())


# What an admin is asked on top of the common fields, per product type:
# (field name, prompt, converter). A new type in ProductFactory needs a row here.
EXTRA_FIELD = {
    "electronics": ("warranty_years", "Warranty (years): ", int),
    "clothing": ("size", "Size (S/M/L/XL): ", str),
}


def add_product(shop, session):
    """Admin menu: create a product of the chosen type."""
    kind = ask(f"Type ({'/'.join(ProductFactory.type_names())}): ").lower()
    if kind not in EXTRA_FIELD:
        raise InvalidInput(f"Unknown product type '{kind}'.")
    fields = {
        "name": ask("Name: "),
        "price": ask_num("Price: ", float),
        "description": ask("Description: "),
        "stock_quantity": ask_num("Stock quantity: "),
        "category": ask("Category: "),
    }
    key, prompt, cast = EXTRA_FIELD[kind]
    fields[key] = ask_num(prompt, cast)
    product = ProductFactory.create(kind, fields)
    shop.catalog.add_product(session.user, product)
    print(f"Added product {product.product_id}.")


def restock(shop, session):
    """Admin menu: book a delivery of units."""
    shop.warehouse.receive(session.user, ask("Product id: "), ask_num("Units to add: "))
    print("Stock updated.")


def export_data(shop, session):
    """Admin menu: write the catalog and users (no password hashes) to exports/."""
    session.user.need("manage_products")
    shop.files.export_catalog(shop.catalog.products, "exports/catalog.json")
    shop.files.export_users(shop.accounts.users, "exports/users.json")
    print("Exported to exports/catalog.json and exports/users.json (no passwords).")


# Each menu entry is a (label, function) pair; main() calls the chosen function.
MENUS = {
    None: [("Register", register), ("Log in", login)],
    "customer": [("Browse products", browse), ("Search / filter products", search),
                 ("Add item to cart", add_to_cart), ("View cart", view_cart),
                 ("Change item quantity", change_qty), ("Remove item from cart", drop_from_cart),
                 ("Checkout", checkout), ("My orders", my_orders), ("Log out", logout)],
    "admin": [("Add product", add_product), ("Restock product", restock),
              ("Export data", export_data), ("Log out", logout)],
}


def main():
    """Run the menu loop until the user quits."""
    try:
        shop = Storefront("data")
    except ShopError as err:
        print(f"Could not load data: {err}")
        return
    session = Session()
    print("=== Welcome to the E-Shop ===")
    try:
        while True:
            menu = MENUS[session.user.role if session.user else None]
            print()
            for n, (label, _) in enumerate(menu, start=1):
                print(f"  {n}. {label}")
            print("  0. Quit")
            choice = ask("> ")
            if choice == "0":
                break
            if not choice.isdigit() or not 1 <= int(choice) <= len(menu):
                print("Please pick a number from the menu.")
                continue
            try:
                _, action = menu[int(choice) - 1]
                action(shop, session)
                shop.save()  # save after every action, so Ctrl-C never loses a sale
            except ShopError as err:
                print(f"Error: {err}")
    except (EOFError, KeyboardInterrupt):
        print()
    try:
        shop.save()
    except ShopError as err:
        print(f"Could not save data: {err}")
        return
    print("Data saved. Goodbye!")


if __name__ == "__main__":
    main()
