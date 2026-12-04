import hashlib
from abc import ABC, abstractmethod

from shop.exceptions import AuthError, InvalidInput
from shop.ids import new_id
from shop.models.cart import Cart
from shop.validation import need_email, need_text


def hash_pw(password):
    """SHA-256 hex digest. No salt: fine for a course project, not for a real shop
    (README lists it under limitations)."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


class User(ABC):
    """Shared account data and login state.

    Services never ask "is this an Admin?". They call user.need("manage_products"),
    and each subclass decides what it holds in rights(). A new role, say
    warehouse staff, then only touches this file.
    """

    ROLE = "user"

    def __init__(self, username, email, password_hash, user_id=None):
        """Validate the fields; every account starts logged out."""
        self.user_id = user_id or new_id("user")
        self.username = need_text(username, "Username")
        self.email = need_email(email)
        self.role = self.ROLE
        self._password_hash = need_text(password_hash, "Password hash")
        self._logged_in = False  # session state, never saved

    @property
    def is_logged_in(self):
        """True between a successful login and logout."""
        return self._logged_in

    def pw_matches(self, password):
        """Compare a typed password with the stored hash."""
        return hash_pw(password) == self._password_hash

    def login(self, password):
        """Log in, or raise AuthError on a wrong password."""
        if not self.pw_matches(password):
            raise AuthError("Invalid username or password.")
        self._logged_in = True

    def logout(self):
        """End the session."""
        self._logged_in = False

    @abstractmethod
    def rights(self):
        """Names of the actions this role may perform."""

    def need(self, right):
        """Guard for service methods: must be logged in and hold the right."""
        if not self._logged_in:
            raise AuthError("Please log in first.")
        if right not in self.rights():
            raise AuthError(f"A {self.role} is not allowed to do this ({right}).")

    def to_dict(self):
        """JSON form, password hash included (exports strip it)."""
        return {"role": self.role, "user_id": self.user_id, "username": self.username,
                "email": self.email, "password_hash": self._password_hash}

    @staticmethod
    def from_dict(record):
        """Rebuild a Customer or Admin from a saved record; its 'role' picks the class."""
        roles = {Customer.ROLE: Customer, Admin.ROLE: Admin}
        role = record["role"]
        if role not in roles:
            raise InvalidInput(f"Unknown user role '{role}'.")
        return roles[role](record["username"], record["email"],
                           record["password_hash"], record["user_id"])


class Customer(User):
    """A shopper: owns a cart and can place orders."""

    ROLE = "customer"

    def __init__(self, username, email, password_hash, user_id=None):
        """Same as User, plus an empty cart."""
        super().__init__(username, email, password_hash, user_id)
        self._cart = Cart()

    @property
    def cart(self):
        """This customer's cart."""
        return self._cart

    def rights(self):
        """Customers may only place orders."""
        return {"place_order"}


class Admin(User):
    """Shop staff: manages products and stock."""

    ROLE = "admin"

    def rights(self):
        """Everything except placing orders."""
        return {"manage_products", "manage_inventory"}
