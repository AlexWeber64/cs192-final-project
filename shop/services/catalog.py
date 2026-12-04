from shop.exceptions import InvalidInput, NotFoundError


def _name_key(product):
    """Sort key: product name in lower case."""
    return product.name.lower()


class Catalog:
    """The product list with search and filters.

    Two lookups are kept in step:
      _products     product_id -> Product      (cart and checkout fetch by id)
      _ids_by_type  type -> {product ids}      (a 'clothing only' search skips electronics)
    """

    def __init__(self, products=None):
        """Start with the products loaded from disk, if any."""
        self._products = {}
        self._ids_by_type = {}
        for product in products or []:
            self._store(product)

    @property
    def products(self):
        """Copy of the product list."""
        return list(self._products.values())

    def get(self, product_id):
        """Product by id, or NotFoundError."""
        if product_id not in self._products:
            raise NotFoundError(f"No product with id '{product_id}'.")
        return self._products[product_id]

    def add_product(self, actor, product):
        """Admin only: put a product on sale."""
        actor.need("manage_products")
        self._store(product)

    def search(self, query="", product_type=None, category=None,
               min_price=None, max_price=None, in_stock_only=False):
        """Products matching the text and every filter given, sorted by name."""
        if product_type is None:
            candidates = self._products.values()
        else:
            ids = self._ids_by_type.get(product_type.lower(), set())
            candidates = []
            for product_id in ids:
                candidates.append(self._products[product_id])

        matches = []
        for product in candidates:
            if category and product.category.lower() != category.lower():
                continue
            if min_price is not None and product.price < min_price:
                continue
            if max_price is not None and product.price > max_price:
                continue
            if in_stock_only and not product.in_stock():
                continue
            if query and not product.matches(query):
                continue
            matches.append(product)
        return sorted(matches, key=_name_key)

    def _store(self, product):
        """Add to both lookups; ids must be unique."""
        if product.product_id in self._products:
            raise InvalidInput(f"Product id '{product.product_id}' already exists.")
        self._products[product.product_id] = product
        if product.TYPE not in self._ids_by_type:
            self._ids_by_type[product.TYPE] = set()
        self._ids_by_type[product.TYPE].add(product.product_id)
