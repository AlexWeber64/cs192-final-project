from abc import ABC, abstractmethod
from datetime import date

from shop.exceptions import InvalidInput
from shop.validation import need_email


class PayMethod(ABC):
    """Strategy interface: OrderDesk.checkout only calls these three methods, so a
    new way to pay is one new subclass and checkout stays untouched."""

    @abstractmethod
    def check_details(self):
        """Raise InvalidInput if the details are malformed (checked before stock moves)."""

    @abstractmethod
    def try_charge(self, amount):
        """True if the charge went through, False if the provider declined it."""

    @abstractmethod
    def receipt_text(self):
        """What goes on the order record. Must never contain the full card number."""


class CardPay(PayMethod):
    """16-digit card, MM/YY expiry, 3-digit CVV. Simulated: a card number ending
    in 0000 is always declined, which gives a way to test the failure path."""

    def __init__(self, card_number, expiry, cvv):
        """Keep the raw details; nothing is checked until check_details."""
        self._card_number = card_number.replace(" ", "")  # people type 4111 1111 ...
        self._expiry = expiry.strip()
        self._cvv = cvv.strip()

    def check_details(self):
        """Number, CVV and expiry must all be well formed."""
        if not (self._card_number.isdigit() and len(self._card_number) == 16):
            raise InvalidInput("Card number must be 16 digits.")
        if not (self._cvv.isdigit() and len(self._cvv) == 3):
            raise InvalidInput("CVV must be 3 digits.")
        self._check_expiry()

    def _check_expiry(self):
        """Expiry must be MM/YY and not before the current month."""
        try:
            mm, yy = self._expiry.split("/")
            month, year = int(mm), 2000 + int(yy)
        except ValueError:
            raise InvalidInput("Expiry must look like MM/YY.")
        if not 1 <= month <= 12:
            raise InvalidInput("Expiry month must be between 01 and 12.")
        today = date.today()
        # A card works through the last day of its expiry month, so compare
        # (year, month) pairs rather than full dates.
        if (year, month) < (today.year, today.month):
            raise InvalidInput("This card has expired.")

    def try_charge(self, amount):
        """Approve unless the number ends in 0000."""
        return not self._card_number.endswith("0000")

    def receipt_text(self):
        """Only the last four digits."""
        return f"Credit card ending {self._card_number[-4:]}"


class PayPalPay(PayMethod):
    """PayPal account identified by email. Simulated: the pretend account holds
    PAYPAL_LIMIT dollars, and any order above that is declined."""

    PAYPAL_LIMIT = 1000.00

    def __init__(self, email):
        """Keep the account email."""
        self._email = email.strip()

    def check_details(self):
        """The email must look like an email."""
        need_email(self._email)

    def try_charge(self, amount):
        """Approve when the total fits inside PAYPAL_LIMIT."""
        return amount <= self.PAYPAL_LIMIT

    def receipt_text(self):
        """Names the PayPal account."""
        return f"PayPal ({self._email})"
