import json
from pathlib import Path

from shop.exceptions import DataFileError, ShopError
from shop.models.order import Order
from shop.models.product import ProductFactory
from shop.models.user import User


class FileStore:
    """The only code that touches files: users, products and orders as JSON."""

    def __init__(self, data_dir="data"):
        """Point the store at the folder holding users.json, products.json, orders.json."""
        self._dir = Path(data_dir)

    def save_users(self, users):
        """Write every user, password hashes included, to users.json."""
        self._save(self._dir / "users.json", [u.to_dict() for u in users], User.from_dict)

    def load_users(self):
        """Users from users.json (empty list on first run)."""
        return self._load_list(self._dir / "users.json", User.from_dict)

    def save_products(self, products):
        """Write the catalog to products.json."""
        self._save(self._dir / "products.json", [p.to_dict() for p in products],
                   ProductFactory.from_dict)

    def load_products(self):
        """Products from products.json (empty list on first run)."""
        return self._load_list(self._dir / "products.json", ProductFactory.from_dict)

    def save_orders(self, orders):
        """Write the order history to orders.json."""
        self._save(self._dir / "orders.json", [o.to_dict() for o in orders],
                   Order.from_dict)

    def load_orders(self):
        """Orders from orders.json (empty list on first run)."""
        return self._load_list(self._dir / "orders.json", Order.from_dict)

    def export_catalog(self, products, path):
        """Write the catalog to any path the admin picks."""
        self._save(Path(path), [p.to_dict() for p in products], ProductFactory.from_dict)

    def export_users(self, users, path):
        """Write users to any path, without password hashes: an export leaves the
        shop's control, so the hashes stay behind."""
        path = Path(path)
        records = [u.to_dict() for u in users]
        self._check(records, User.from_dict, path.name)
        for record in records:
            del record["password_hash"]
        self._write(path, records)

    def _save(self, path, records, rebuild):
        """Validate every record with its matching from_dict function, then write the file."""
        self._check(records, rebuild, path.name)
        self._write(path, records)

    def _check(self, records, rebuild, name):
        """Rebuild each record into a real object, so every model check runs before saving."""
        for record in records:
            try:
                rebuild(record)
            except (KeyError, TypeError, ValueError, ShopError) as err:
                raise DataFileError(f"Not saving {name}: invalid record ({err}).")

    def _write(self, path, records):
        """Write the records to the path as JSON."""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(records, indent=2), encoding="utf-8")
        except (OSError, TypeError, ValueError) as err:
            raise DataFileError(f"Could not write {path}: {err}")

    def _load_list(self, path, rebuild):
        """Rebuild each JSON record into an object. A missing file is a first run."""
        if not path.exists():
            return []
        try:
            records = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(records, list):
                raise ValueError("expected a JSON list")
            rebuilt = []
            for record in records:
                rebuilt.append(rebuild(record))
            return rebuilt
        except (OSError, KeyError, TypeError, ValueError, ShopError) as err:
            raise DataFileError(f"Could not load {path}: {err}")
