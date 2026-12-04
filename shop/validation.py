import math

from shop.exceptions import InvalidInput


def need_text(value, label):
    """Stripped text, or InvalidInput when the value is blank or not a string."""
    if not isinstance(value, str) or not value.strip():
        raise InvalidInput(f"{label} must not be empty.")
    return value.strip()


def need_pos_int(value, label="Quantity"):
    """The value if it is a positive whole number; booleans are rejected."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise InvalidInput(f"{label} must be a positive whole number.")
    return value


def need_nonneg_int(value, label):
    """The value if it is a whole number of 0 or more; booleans are rejected."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise InvalidInput(f"{label} must be a whole number of 0 or more.")
    return value


def need_nonneg_num(value, label):
    """The value as a finite float if it is 0 or more; booleans are rejected."""
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value < 0):
        raise InvalidInput(f"{label} must be a finite number of 0 or more.")
    return float(value)  # JSON may hand us 1299 instead of 1299.0


def need_email(value):
    """The email if it has one '@' and a dotted domain. Loose on purpose: a real
    mail server is the only true address check."""
    email = need_text(value, "Email")
    domain = email.split("@")[-1]
    if email.count("@") != 1 or "." not in domain or email.startswith("@"):
        raise InvalidInput(f"'{email}' is not a valid email address.")
    return email
