from copy import deepcopy


class PantryShopAPI:
    _DOC_OWNER = "PantryShopAPI, an online grocery store; most actions need a signed-in shopper."

    def __init__(self):
        self.catalog = {}            # {sku: {name, aisle, price, stock}}
        self.cart = {}               # {sku: qty}
        self.orders = {}             # {order_id: {items, total, slot, status}}
        self.shopper = None
        self.coupon = None
        self.delivery_slot = None
        self._accounts = {}
        self._coupons = {}
        self._next = 1

    def _load_scenario(self, config, long_context=False):
        self.catalog = deepcopy(config.get("catalog", {}))
        self.cart = deepcopy(config.get("cart", {}))
        self.orders = deepcopy(config.get("orders", {}))
        self.shopper = config.get("shopper")
        self._accounts = deepcopy(config.get("accounts", {"guest": "0000"}))
        self._coupons = deepcopy(config.get("coupons", {}))     # {code: percent_off}
        self.coupon = None; self.delivery_slot = None
        nums = [int(k[1:]) for k in self.orders if k[1:].isdigit()]
        self._next = max(nums, default=1000) + 1

    def _need_login(self):
        return None if self.shopper else {"error": "Not signed in. Call shopper_sign_in first."}

    def _total(self):
        sub = round(sum(self.catalog[s]["price"] * q for s, q in self.cart.items()), 2)
        off = round(sub * self._coupons.get(self.coupon, 0) / 100, 2) if self.coupon else 0.0
        return sub, off, round(sub - off, 2)

    def shopper_sign_in(self, username: str, pin: str) -> dict:
        """Sign in a shopper account.

        Args:
            username (str): Account user name.
            pin (str): Four-digit PIN.

        Returns:
            shopper (str): Signed-in user name.
        """
        if self._accounts.get(username) != str(pin): return {"error": "Unknown user name or wrong PIN."}
        self.shopper = username
        return {"shopper": username}

    def aisle_items(self, aisle: str) -> dict:
        """List the products in one aisle with price and stock.

        Args:
            aisle (str): Aisle name, e.g. 'dairy' or 'bakery'.

        Returns:
            items (list): Items 'sku | name | price | stock'.
        """
        rows = [f"{s} | {p['name']} | {p['price']:.2f} | {p['stock']}" for s, p in sorted(self.catalog.items()) if p["aisle"].lower() == aisle.lower()]
        if not rows: return {"error": f"No aisle named '{aisle}'. Aisles: {sorted({p['aisle'] for p in self.catalog.values()})}"}
        return {"items": rows}

    def find_groceries(self, keyword: str) -> dict:
        """Search product names for a keyword (case-insensitive).

        Args:
            keyword (str): Text to search for.

        Returns:
            items (list): Items 'sku | name | price | stock'.
        """
        k = keyword.lower()
        return {"items": [f"{s} | {p['name']} | {p['price']:.2f} | {p['stock']}" for s, p in sorted(self.catalog.items()) if k in p["name"].lower()]}

    def basket_add(self, sku: str, quantity: int = 1) -> dict:
        """Add units of a product to the cart (limited by stock).

        Args:
            sku (str): Product SKU.
            quantity (int): Units to add. Defaults to 1.

        Returns:
            cart (dict): SKU -> quantity after the change.
        """
        err = self._need_login()
        if err: return err
        if sku not in self.catalog: return {"error": f"Unknown SKU '{sku}'."}
        q = self.cart.get(sku, 0) + int(quantity)
        if q > self.catalog[sku]["stock"]: return {"error": f"Only {self.catalog[sku]['stock']} of {self.catalog[sku]['name']} in stock."}
        if int(quantity) <= 0: return {"error": "quantity must be positive."}
        self.cart[sku] = q
        return {"cart": dict(self.cart)}

    def basket_set_quantity(self, sku: str, quantity: int) -> dict:
        """Set the quantity of a product already in the cart; 0 removes it.

        Args:
            sku (str): Product SKU.
            quantity (int): New quantity.

        Returns:
            cart (dict): SKU -> quantity after the change.
        """
        err = self._need_login()
        if err: return err
        if sku not in self.cart: return {"error": f"'{sku}' is not in the cart."}
        if int(quantity) > self.catalog[sku]["stock"]: return {"error": f"Only {self.catalog[sku]['stock']} in stock."}
        if int(quantity) <= 0: del self.cart[sku]
        else: self.cart[sku] = int(quantity)
        return {"cart": dict(self.cart)}

    def basket_view(self) -> dict:
        """Show the cart with subtotal, discount and total.

        Returns:
            lines (list): Items 'sku | name | qty | line total'.
            subtotal (float): Before discount.
            discount (float): Coupon discount.
            total (float): Amount to pay.
        """
        err = self._need_login()
        if err: return err
        sub, off, tot = self._total()
        return {"lines": [f"{s} | {self.catalog[s]['name']} | {q} | {self.catalog[s]['price'] * q:.2f}" for s, q in sorted(self.cart.items())],
                "subtotal": sub, "discount": off, "total": tot}

    def use_promo(self, code: str) -> dict:
        """Apply a promo code to the cart (one code at a time).

        Args:
            code (str): Promo code.

        Returns:
            coupon (str): The applied code.
            discount (float): Discount now applied.
        """
        err = self._need_login()
        if err: return err
        if code not in self._coupons: return {"error": f"Promo code '{code}' is not valid."}
        self.coupon = code
        return {"coupon": code, "discount": self._total()[1]}

    def choose_delivery(self, day: str, window: str) -> dict:
        """Choose a delivery day and window for the next order.

        Args:
            day (str): Weekday name, e.g. 'Saturday'.
            window (str): One of 'morning', 'afternoon', 'evening'.

        Returns:
            delivery_slot (str): The chosen slot.
        """
        err = self._need_login()
        if err: return err
        if window not in ("morning", "afternoon", "evening"): return {"error": "window must be morning, afternoon or evening."}
        self.delivery_slot = f"{day.capitalize()} {window}"
        return {"delivery_slot": self.delivery_slot}

    def submit_order(self) -> dict:
        """Place the order for everything in the cart; needs a delivery slot. Empties the cart.

        Returns:
            order_id (str): Id of the new order.
            total (float): Amount charged.
        """
        err = self._need_login()
        if err: return err
        if not self.cart: return {"error": "The cart is empty."}
        if not self.delivery_slot: return {"error": "Choose a delivery slot first (choose_delivery)."}
        oid = f"o{self._next}"; self._next += 1
        tot = self._total()[2]
        for s, q in self.cart.items(): self.catalog[s]["stock"] -= q
        self.orders[oid] = {"items": dict(self.cart), "total": tot, "slot": self.delivery_slot, "status": "placed"}
        self.cart = {}; self.coupon = None; self.delivery_slot = None
        return {"order_id": oid, "total": tot}

    def order_status(self, order_id: str) -> dict:
        """Look up an order.

        Args:
            order_id (str): Order id such as 'o1001'.

        Returns:
            order (dict): Items, total, slot and status.
        """
        if order_id not in self.orders: return {"error": f"No order '{order_id}'."}
        return {"order": deepcopy(self.orders[order_id])}

    def withdraw_order(self, order_id: str) -> dict:
        """Cancel an order that has not been delivered yet; stock is returned.

        Args:
            order_id (str): Order id.

        Returns:
            status (str): New status.
        """
        err = self._need_login()
        if err: return err
        o = self.orders.get(order_id)
        if not o: return {"error": f"No order '{order_id}'."}
        if o["status"] != "placed": return {"error": f"Order {order_id} is {o['status']} and cannot be cancelled."}
        for s, q in o["items"].items(): self.catalog[s]["stock"] += q
        o["status"] = "cancelled"
        return {"status": "cancelled"}
