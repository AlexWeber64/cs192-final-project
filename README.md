# E-Shop System

A terminal e-shop written in Python (Python 3.8+, standard library only, tested with 3.8.20).
Users register and log in, browse and search a product catalog, fill a cart, pay with a
simulated payment method, and everything is saved to JSON files.

## How to run

```bash
python main.py
python demo.py
```

No packages need to be installed. Run both commands from this folder. `demo.py` works on a temporary copy of `data/`.

**Sample accounts** (in `data/users.json`):

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| Customer | `alice` | `alice123` |

## Project structure

```
main.py                  terminal menus (talks to the user, holds no shop rules)
demo.py                  scripted demo of all core features
data/                    sample users.json, products.json, orders.json
shop/
  app.py                 Storefront: creates the services and connects them
  filestore.py           FileStore: save, load and export (data access layer)
  exceptions.py          ShopError and its subclasses
  validation.py          need_* input checks shared by the models
  ids.py                 new_id: short unique ids
  models/                data and business rules of single objects
    user.py              User (abstract), Customer, Admin
    product.py           Product (abstract), Electronics, Clothing, ProductFactory
    cart_line.py         CartLine: a product snapshot plus a quantity
    cart.py              Cart
    order.py             Order and its paid/cancelled status
    payment.py           PayMethod (abstract), CardPay, PayPalPay
  services/              rules that involve several objects
    accounts.py          Accounts (sign-up, login, logout)
    catalog.py           Catalog (product list, search, filters)
    warehouse.py         Warehouse (stock checks and movements)
    order_desk.py        OrderDesk (checkout and order history)
```

## Class hierarchy

```
User (abstract) -> Customer, Admin
Product (abstract) -> Electronics, Clothing
PayMethod (abstract) -> CardPay, PayPalPay
Cart and Order hold CartLine objects
Storefront -> Accounts, Catalog, Warehouse, OrderDesk, FileStore
```

## Design patterns and decisions

- **Factory:** `ProductFactory` builds the right `Product` subclass from a type name. JSON loading and the admin "Add product" menu both use it.
- **Strategy:** `PayMethod` defines `check_details`, `try_charge` and `receipt_text`. `CardPay` and `PayPalPay` implement them, and `OrderDesk.checkout` does not change when a new payment method is added.
- **Dependency injection:** `Storefront` passes `Catalog` to `Warehouse` and `Warehouse` to `OrderDesk`. Models do not know about files or services.
- **Layers:** models hold data and single-object rules, services hold rules that involve several objects, `FileStore` is the only file access, and `main.py` is only the menu.
- **Encapsulation:** price, stock and cart quantity are private and change only through validated properties or methods, so stock cannot go negative.
- **Persistence:** every record is rebuilt into an object before saving, so invalid data is caught before it reaches disk.

## User guide (terminal app)

Start with `python main.py`, then type the number of a menu item.

**As a customer**
1. Choose **Register** (username, email, password of 6+ characters), then **Log in**.
2. **Browse products** or **Search / filter products**. Search words must all appear in the name, category or description. Filters (type, price range, in stock only) can be left blank.
3. **Add item to cart** using the product id shown in brackets, e.g. `prod-e002`. Use **Change item quantity** or **Remove item from cart** to adjust, and **View cart** to see the total.
4. **Checkout**, pick Credit card or PayPal, and enter the details. For a quick test use card `4111 1111 1111 1111`, a future expiry such as `12/99`, and any 3-digit CVV. Cards ending `0000` are declined, and PayPal orders over $1000 are declined.
5. **My orders** shows your order history and statuses.

**As an admin** (log in as `admin`)
* **Add product** (choose `electronics` or `clothing`, then answer the prompts).
* **Restock product** adds units.
* **Export data** writes `exports/catalog.json` and `exports/users.json` (user records omit password hashes).

Every successful action is saved to `data/`. Errors (wrong password, out of stock, bad card...) print a message and the program keeps running.

## Assumptions and limitations

- Passwords are stored as unsalted SHA-256 hashes.
- Prices use `float` rounded to cents.
- Carts are kept in memory only and are lost when the program exits. Users, products and orders are saved.
- New accounts are always customers. Admin accounts come from `data/users.json`.
- An order is either `paid` or `cancelled`; there is no shipping workflow.
- One user at a time (single-user terminal), and no concurrency handling.
- `main.py` changes the files in `data/`; `demo.py` does not.
