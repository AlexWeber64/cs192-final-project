from shop.exceptions import AuthError, InvalidInput
from shop.models.user import Customer, hash_pw

MIN_PW_LEN = 6


class Accounts:
    """In-memory credential store, a dict keyed by lower-cased username so 'Alice'
    and 'alice' are one account and nobody can register a look-alike name."""

    def __init__(self, users=None):
        """Start with the users loaded from disk, if any."""
        self._by_name = {}
        for user in users or []:
            self.add_user(user)

    @property
    def users(self):
        """Copy of the account list."""
        return list(self._by_name.values())

    def add_user(self, user):
        """Register an existing User object; duplicate usernames are refused."""
        key = user.username.lower()
        if key in self._by_name:
            raise InvalidInput(f"Username '{user.username}' is already taken.")
        self._by_name[key] = user

    def register(self, username, email, password):
        """Sign-up always makes a customer; admins only come from data/users.json."""
        if len(password) < MIN_PW_LEN:
            raise InvalidInput(f"Password must be at least {MIN_PW_LEN} characters long.")
        customer = Customer(username, email, hash_pw(password))
        self.add_user(customer)
        return customer

    def login(self, username, password):
        """Return the user once logged in, or raise AuthError."""
        user = self._by_name.get(username.strip().lower())
        if user is None:
            # Same wording as a wrong password, so the message does not reveal
            # which usernames exist.
            raise AuthError("Invalid username or password.")
        user.login(password)
        return user

    def logout(self, user):
        """End the user's session."""
        user.logout()
