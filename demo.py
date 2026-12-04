import shutil
import tempfile
from datetime import date
from pathlib import Path

from shop.app import Storefront
from shop.models.payment import CardPay, PayPalPay
from shop.models.product import ProductFactory


def step(title):
    """Print a section heading."""
    print(f"\n=== {title} ===")


def main():
    """Walk through the features on a throwaway copy of data/,
    so the sample files stay as they are."""
    with tempfile.TemporaryDirectory() as tmp:
        data_dir = Path(tmp) / "data"
        shutil.copytree(Path(__file__).parent / "data", data_dir)
        shop = Storefront(data_dir)
        print(f"Loaded {len(shop.accounts.users)} users, {len(shop.catalog.products)} products, "
              f"{len(shop.desk.orders)} orders from sample data.")

        step("1. Admin logs in and manages the catalog")
        admin = shop.accounts.login("admin", "admin123")
        camera = ProductFactory.create("electronics", {
            "name": "Action Camera", "price": 249.0, "description": "4K waterproof camera",
            "stock_quantity": 5, "category": "Cameras", "warranty_years": 2,
        })
        hoodie = ProductFactory.create("clothing", {
            "name": "Zip Hoodie", "price": 45.0, "description": "Warm zip hoodie",
            "stock_quantity": 20, "category": "Tops", "size": "L",
        })
        shop.catalog.add_product(admin, camera)
        shop.catalog.add_product(admin, hoodie)
        shop.warehouse.receive(admin, camera.product_id, 3)
        print(camera.listing_line())
        print(hoodie.listing_line())

        step("2. A customer registers and logs in")
        bob = shop.accounts.register("bob", "bob@example.com", "secret99")
        shop.accounts.login("bob", "secret99")
        print(f"  {bob.username} is logged in: {bob.is_logged_in}")

        step("3. Search and filter")
        print("Search 'wireless':")
        for product in shop.catalog.search("wireless"):
            print("  ", product.name)
        print("Clothing between $15 and $50, in stock:")
        for product in shop.catalog.search(product_type="clothing", min_price=15,
                                           max_price=50, in_stock_only=True):
            print(f"   {product.name} (${product.price:.2f})")

        step("4. Shopping cart")
        mouse = shop.catalog.get("prod-e002")
        jeans = shop.catalog.get("prod-c002")
        bob.cart.add(camera, 2)
        bob.cart.add(mouse, 1)
        bob.cart.add(jeans, 3)
        bob.cart.set_qty(jeans, 1)
        bob.cart.drop(mouse.product_id)
        for line in bob.cart.lines:
            print("  ", line)
        print(f"  Cart total: ${bob.cart.total:.2f}")

        step("5. Checkout with a credit card")
        print(f"Camera stock before: {shop.warehouse.on_hand(camera.product_id)}")
        expiry = f"12/{(date.today().year + 1) % 100:02d}"
        order = shop.desk.checkout(bob, bob.cart, CardPay("4111 1111 1111 1111", expiry, "123"))
        print(order.summary())
        print(f"Camera stock after: {shop.warehouse.on_hand(camera.product_id)}  "
              f"(cart empty: {bob.cart.is_empty()})")

        step("6. A payment that is declined")
        bob.cart.add(shop.catalog.get("prod-e001"), 1)  # $1299, over the PayPal limit
        before = shop.warehouse.on_hand("prod-e001")
        declined = shop.desk.checkout(bob, bob.cart, PayPalPay("bob@example.com"))
        print(declined.summary())
        print(f"Laptop stock unchanged: {before} -> {shop.warehouse.on_hand('prod-e001')}")
        print("Bob's orders:")
        for past_order in shop.desk.history_for(bob):
            print(f"  {past_order.order_id} {past_order.status}")

        step("7. Save, export and reload")
        shop.save()
        shop.files.export_catalog(shop.catalog.products, Path(tmp) / "catalog_export.json")
        shop.files.export_users(shop.accounts.users, Path(tmp) / "users_export.json")
        again = Storefront(data_dir)
        print(f"Reloaded {len(again.accounts.users)} users, {len(again.catalog.products)} "
              f"products, {len(again.desk.orders)} orders.")
        user = again.accounts.login("bob", "secret99")
        print(f"Bob can log in again; camera stock is "
              f"{again.warehouse.on_hand(camera.product_id)}.")
        again.accounts.logout(user)

    print("\nDemo finished without errors.")


if __name__ == "__main__":
    main()
