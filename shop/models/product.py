from abc import ABC, abstractmethod

from shop.exceptions import InvalidInput, OutOfStockError
from shop.ids import new_id
from shop.validation import need_nonneg_int, need_nonneg_num, need_pos_int, need_text


class Product(ABC):
    """Base class for everything on sale.

    Stock is private on purpose: take_stock and add_stock are the only ways to
    change it, and take_stock refuses to go below zero.
    """

    TYPE = "product"

    def __init__(self, name, price, description, stock_quantity, category, product_id=None):
        """Validate the common fields; subclasses add their own."""
        self.product_id = product_id or new_id("prod")
        self.name = need_text(name, "Product name")
        self.description = description
        self.category = need_text(category, "Category")
        self.price = price
        self._stock_quantity = need_nonneg_int(stock_quantity, "Stock")

    @property
    def stock_quantity(self):
        """Units on the shelf."""
        return self._stock_quantity

    @property
    def price(self):
        """Price per unit."""
        return self._price

    @price.setter
    def price(self, value):
        """Prices may be 0 (giveaways) but never negative."""
        self._price = need_nonneg_num(value, "Price")

    def in_stock(self):
        """True if at least one unit is left."""
        return self._stock_quantity > 0

    def take_stock(self, qty):
        """Remove units for an order; raises rather than going negative."""
        qty = need_pos_int(qty)
        if qty > self._stock_quantity:
            raise OutOfStockError(f"Only {self._stock_quantity} of '{self.name}' left in stock.")
        self._stock_quantity -= qty

    def add_stock(self, qty):
        """Add units (a delivery, a declined payment)."""
        self._stock_quantity += need_pos_int(qty)

    def matches(self, text):
        """True if every typed word appears in name, category or description.
        AND rather than OR, so 'wireless mouse' narrows the list."""
        haystack = f"{self.name} {self.category} {self.description}".lower()
        for word in text.lower().split():
            if word not in haystack:
                return False
        return True

    def listing_line(self):
        """Catalog entry for the menus; the middle part differs per product type."""
        return (f"[{self.product_id}] {self.name} | ${self.price:.2f} | "
                f"{self.category} | {self._type_blurb()} | "
                f"stock: {self.stock_quantity}\n    {self.description}")

    @abstractmethod
    def _type_blurb(self):
        """The part of the listing only this kind of product has."""

    @abstractmethod
    def _type_json(self):
        """Extra keys this kind of product adds to its saved record."""

    def to_dict(self):
        """JSON form; ProductFactory.from_dict reverses it."""
        record = {
            "type": self.TYPE,
            "product_id": self.product_id,
            "name": self.name,
            "price": self.price,
            "description": self.description,
            "stock_quantity": self.stock_quantity,
            "category": self.category,
        }
        record.update(self._type_json())
        return record


class Electronics(Product):
    """A gadget sold with a warranty."""

    TYPE = "electronics"

    def __init__(self, name, price, description, stock_quantity, category,
                 warranty_years=1, product_id=None):
        """Common fields plus warranty length (0 means no warranty)."""
        super().__init__(name, price, description, stock_quantity, category, product_id)
        self.warranty_years = need_nonneg_int(warranty_years, "Warranty years")

    def _type_blurb(self):
        """Warranty length for the listing."""
        return f"warranty: {self.warranty_years} year(s)"

    def _type_json(self):
        """Warranty field for the saved record."""
        return {"warranty_years": self.warranty_years}


class Clothing(Product):
    """A garment with a size."""

    TYPE = "clothing"

    def __init__(self, name, price, description, stock_quantity, category,
                 size="M", product_id=None):
        """Common fields plus size, stored upper-case so 'xl' and 'XL' are one size."""
        super().__init__(name, price, description, stock_quantity, category, product_id)
        self.size = need_text(size, "Size").upper()

    def _type_blurb(self):
        """Size for the listing."""
        return f"size: {self.size}"

    def _type_json(self):
        """Size field for the saved record."""
        return {"size": self.size}


class ProductFactory:
    """Factory pattern: the one place that turns a type name into a Product subclass.

    Loading products.json and the admin 'Add product' menu both come through
    here. A new product type is a new subclass, one entry in _types, a branch
    in create, and a prompt in main.EXTRA_FIELD.
    """

    _types = (Electronics.TYPE, Clothing.TYPE)

    @classmethod
    def type_names(cls):
        """Type names the factory can build, in the order the menus list them."""
        return list(cls._types)

    @classmethod
    def create(cls, product_type, fields):
        """Build a product of the named type from a dictionary of fields."""
        name = fields["name"]
        price = fields["price"]
        description = fields["description"]
        stock_quantity = fields["stock_quantity"]
        category = fields["category"]
        product_id = fields.get("product_id")
        if product_type == Electronics.TYPE:
            return Electronics(name, price, description, stock_quantity, category,
                               fields["warranty_years"], product_id)
        if product_type == Clothing.TYPE:
            return Clothing(name, price, description, stock_quantity, category,
                            fields["size"], product_id)
        raise InvalidInput(
            f"Unknown product type '{product_type}'. "
            f"Choose from: {', '.join(cls._types)}.")

    @classmethod
    def from_dict(cls, record):
        """Rebuild a product from a saved record; its 'type' field picks the class."""
        return cls.create(record["type"], record)
