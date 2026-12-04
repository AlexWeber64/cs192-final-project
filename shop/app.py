from shop.filestore import FileStore
from shop.services.accounts import Accounts
from shop.services.catalog import Catalog
from shop.services.order_desk import OrderDesk
from shop.services.warehouse import Warehouse


class Storefront:
    """Builds the services and hands each one what it needs (dependency injection).
    No other class knows which service depends on which."""

    def __init__(self, data_dir="data"):
        """Load saved data and wire everything up."""
        self.files = FileStore(data_dir)
        self.accounts = Accounts(self.files.load_users())
        self.catalog = Catalog(self.files.load_products())
        # Warehouse moves stock on the catalog's own Product objects and the desk
        # goes through the warehouse, so a product's stock never has two owners.
        self.warehouse = Warehouse(self.catalog)
        self.desk = OrderDesk(self.warehouse, self.files.load_orders())

    def save(self):
        """Write users, products and orders back to the data folder."""
        self.files.save_users(self.accounts.users)
        self.files.save_products(self.catalog.products)
        self.files.save_orders(self.desk.orders)
