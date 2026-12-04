class ShopError(Exception):
    """Parent of every deliberate shop error; main.py catches just this per menu action."""


class InvalidInput(ShopError):
    """Bad quantity, blank name, invalid payment details, or an unknown record."""


class AuthError(ShopError):
    """Wrong credentials, or an action the current role may not perform."""


class NotFoundError(ShopError):
    """Unknown product id, order id, or an item that is not in the cart."""


class OutOfStockError(ShopError):
    """Asked for more units than the shelf holds."""


class DataFileError(ShopError):
    """A JSON data file could not be read, written, or passed validation."""
