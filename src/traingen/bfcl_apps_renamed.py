"""Renamed copies of 4 BFCL multi-turn apps (2026-12-02, app-split experiment; docs/plan/2026-12-02_multiturn_app_split_plan.md).

Each copy has BFCL's exact behaviour (same code, same state) behind new tool names, parameter names and suite text, like
memory_renamed.py does for memory. Trained group = these 4; held-out group = GorillaFileSystem, MathAPI, TwitterAPI,
VehicleControlAPI (never wrapped, never trained).

  MessageAPI -> ChatLinkAPI    TicketAPI -> HelpdeskAPI    TradingBot -> BrokerageAPI    TravelAPI -> TripDeskAPI

How: the wrapper owns a real BFCL instance and SHARES its __dict__, so BFCL's state checker (vars() of the instance) sees the
same attributes as on the original class. Only the renamed methods are public, so an old BFCL name fails like any unknown
function. Old function names inside result text are rewritten to the new ones.

  uv run python -m src.traingen.bfcl_apps_renamed     # self-check: every renamed call == the BFCL call (state + result)
"""
import copy, importlib, json, re
from pathlib import Path

_SRC = "bfcl_eval.eval_checker.multi_turn_eval.func_source_code."

# new class: (BFCL class, BFCL module, BFCL doc file, suite text, {old fn: (new fn, {old param: new param})})
APPS = {
    "ChatLinkAPI": ("MessageAPI", "message_api", "message_api.json",
                    "This tool belongs to ChatLink, a workspace messenger: members, contacts and direct messages.", {
        "add_contact": ("save_contact", {"user_name": "person_name"}),
        "delete_message": ("retract_last_message", {"receiver_id": "recipient_id"}),
        "get_message_stats": ("message_counts", {}),
        "get_user_id": ("lookup_member_id", {"user": "member_name"}),
        "list_users": ("member_directory", {}),
        "message_get_login_status": ("chat_session_status", {}),
        "message_login": ("chat_sign_in", {"user_id": "member_id"}),
        "search_messages": ("find_messages", {"keyword": "phrase"}),
        "send_message": ("post_message", {"receiver_id": "recipient_id", "message": "text"}),
        "view_messages_sent": ("sent_messages", {}),
    }),
    "HelpdeskAPI": ("TicketAPI", "ticket_api", "ticket_api.json",
                    "This tool belongs to Helpdesk, a support-case tracker: sign in, open, amend, settle and shut cases.", {
        "close_ticket": ("shut_case", {"ticket_id": "case_id"}),
        "create_ticket": ("open_case", {"title": "subject", "description": "details", "priority": "urgency"}),
        "edit_ticket": ("amend_case", {"ticket_id": "case_id", "updates": "changes"}),
        "get_ticket": ("fetch_case", {"ticket_id": "case_id"}),
        "get_user_tickets": ("my_cases", {"status": "state"}),
        "logout": ("helpdesk_sign_out", {}),
        "resolve_ticket": ("settle_case", {"ticket_id": "case_id", "resolution": "outcome"}),
        "ticket_get_login_status": ("helpdesk_session_status", {}),
        "ticket_login": ("helpdesk_sign_in", {"username": "account", "password": "passcode"}),
    }),
    "BrokerageAPI": ("TradingBot", "trading_bot", "trading_bot.json",
                     "This tool belongs to Brokerage, a stock-trading account: quotes, trades, a watch list and cash.", {
        "add_to_watchlist": ("watch_symbol", {"stock": "ticker"}),
        "cancel_order": ("revoke_order", {"order_id": "order_ref"}),
        "filter_stocks_by_price": ("price_screen", {"stocks": "tickers", "min_price": "floor", "max_price": "ceiling"}),
        "fund_account": ("deposit_cash", {"amount": "cash"}),
        "get_account_info": ("account_overview", {}),
        "get_available_stocks": ("sector_tickers", {"sector": "industry"}),
        "get_current_time": ("market_clock", {}),
        "get_order_details": ("order_lookup", {"order_id": "order_ref"}),
        "get_order_history": ("past_orders", {}),
        "get_stock_info": ("ticker_quote", {"symbol": "ticker"}),
        "get_symbol_by_name": ("ticker_for_company", {"name": "company"}),
        "get_transaction_history": ("cash_ledger", {"start_date": "from_date", "end_date": "to_date"}),
        "get_watchlist": ("watched_symbols", {}),
        "notify_price_change": ("price_move_alert", {"stocks": "tickers", "threshold": "percent"}),
        "place_order": ("submit_trade", {"order_type": "side", "symbol": "ticker", "price": "limit_price", "amount": "shares"}),
        "remove_stock_from_watchlist": ("unwatch_symbol", {"symbol": "ticker"}),
        "trading_get_login_status": ("broker_session_status", {}),
        "trading_login": ("broker_sign_in", {"username": "account", "password": "passcode"}),
        "trading_logout": ("broker_sign_out", {}),
        "withdraw_funds": ("withdraw_cash", {"amount": "cash"}),
    }),
    "TripDeskAPI": ("TravelAPI", "travel_booking", "travel_booking.json",
                    "This tool belongs to TripDesk, a travel desk: sign-in, flights, reservations, cards, cover and budgets.", {
        "authenticate_travel": ("trip_authorize", {"client_id": "app_id", "client_secret": "app_secret", "refresh_token": "renewal_token",
                                                   "grant_type": "auth_mode", "user_first_name": "first_name", "user_last_name": "last_name"}),
        "book_flight": ("reserve_flight", {"access_token": "token", "card_id": "card_ref", "travel_date": "date",
                                           "travel_from": "origin", "travel_to": "destination", "travel_class": "cabin"}),
        "cancel_booking": ("cancel_reservation", {"access_token": "token", "booking_id": "reservation_id"}),
        "compute_exchange_rate": ("fx_convert", {"base_currency": "from_code", "target_currency": "to_code", "value": "amount_value"}),
        "contact_customer_support": ("message_trip_support", {"booking_id": "reservation_id", "message": "note"}),
        "get_all_credit_cards": ("saved_cards", {}),
        "get_booking_history": ("reservation_history", {"access_token": "token"}),
        "get_budget_fiscal_year": ("fiscal_year_budget", {"lastModifiedAfter": "modified_since", "includeRemoved": "include_removed"}),
        "get_credit_card_balance": ("card_balance", {"access_token": "token", "card_id": "card_ref"}),
        "get_flight_cost": ("flight_price", {"travel_from": "origin", "travel_to": "destination", "travel_date": "date", "travel_class": "cabin"}),
        "get_nearest_airport_by_city": ("airport_for_city", {"location": "city"}),
        "list_all_airports": ("airport_codes", {}),
        "purchase_insurance": ("buy_trip_cover", {"access_token": "token", "insurance_type": "cover_type", "insurance_cost": "cover_price",
                                                  "booking_id": "reservation_id", "card_id": "card_ref"}),
        "register_credit_card": ("add_card", {"access_token": "token", "card_number": "number", "expiration_date": "expiry",
                                              "cardholder_name": "holder_name", "card_verification_number": "cvv"}),
        "retrieve_invoice": ("trip_invoice", {"access_token": "token", "booking_id": "reservation_id", "insurance_id": "cover_id"}),
        "set_budget_limit": ("set_trip_budget", {"access_token": "token", "budget_limit": "limit"}),
        "travel_get_login_status": ("trip_session_status", {}),
        "verify_traveler_information": ("check_traveler", {"first_name": "first_name", "last_name": "last_name",
                                                           "date_of_birth": "birth_date", "passport_number": "passport_no"}),
    }),
}
ORIGINAL = {new: spec[0] for new, spec in APPS.items()}
HELD_OUT = ("GorillaFileSystem", "MathAPI", "TwitterAPI", "VehicleControlAPI")


def _rewrite(text, fmap, pmap):
    for old, new in fmap.items(): text = re.sub(rf"\b{re.escape(old)}\b", new, text)
    for old, new in pmap.items():
        if old != new: text = re.sub(rf"\b{re.escape(old)}\b", new, text)
    return text


def _out(r, fmap):
    """Old function names in result text become the new ones. Result keys and other words stay as BFCL returns them."""
    if isinstance(r, str): return _rewrite(r, fmap, {})
    if isinstance(r, dict):
        return {k: (_rewrite(v, fmap, {}) if isinstance(v, str) else v) for k, v in r.items()}
    return r


def _make(new_cls, orig_cls_name, mod, fns):
    orig = getattr(importlib.import_module(_SRC + mod), orig_cls_name)
    fmap = {o: n for o, (n, _) in fns.items()}

    def __init__(self):
        inner = orig()
        self.__dict__.update(inner.__dict__)
        object.__setattr__(inner, "__dict__", self.__dict__)     # one shared state dict
        self.__dict__["_inner"] = inner

    def _load_scenario(self, scenario, long_context=False):
        return self._inner._load_scenario(scenario, long_context=long_context)

    def __eq__(self, other):
        return isinstance(other, type(self)) and self._inner == other._inner

    ns = {"__init__": __init__, "_load_scenario": _load_scenario, "__eq__": __eq__, "__hash__": None, "__module__": __name__,
          "_ORIG": orig, "_FMAP": fmap}
    for old, (new, pm) in fns.items():
        rev = {n: o for o, n in pm.items()}

        def method(self, *args, _old=old, _rev=rev, **kw):
            return _out(getattr(self._inner, _old)(*args, **{_rev.get(k, k): v for k, v in kw.items()}), fmap)
        method.__name__ = new
        ns[new] = method
    return type(new_cls, (), ns)


for _new, (_o, _m, _d, _s, _f) in APPS.items():
    globals()[_new] = _make(_new, _o, _m, _f)


def docs(cls_name):
    """BFCL multi_turn_func_doc entries for one renamed app: new names, parameter names, suite text; same descriptions otherwise."""
    import bfcl_eval
    orig, _m, docfile, suite, fns = APPS[cls_name]
    fmap = {o: n for o, (n, _) in fns.items()}
    path = Path(bfcl_eval.__file__).parent / "data/multi_turn_func_doc" / docfile
    out = []
    for line in open(path):
        if not line.strip(): continue
        d = json.loads(line)
        new, pm = fns[d["name"]]
        desc = d["description"]
        desc = suite + " Tool description: " + desc.split("Tool description:", 1)[-1].strip()
        desc = _rewrite(desc, fmap, pm)
        props = {pm.get(k, k): {**v, "description": _rewrite(v.get("description", ""), fmap, pm)} for k, v in d["parameters"]["properties"].items()}
        params = {**d["parameters"], "properties": props, "required": [pm.get(k, k) for k in d["parameters"].get("required", [])]}
        resp = json.loads(_rewrite(json.dumps(d.get("response", {})), fmap, pm))
        out.append({"name": new, "description": desc, "parameters": params, "response": resp})
    return out


def default_state(cls_name):
    orig, mod, *_ = APPS[cls_name]
    m = importlib.import_module(_SRC + mod)
    return copy.deepcopy(getattr(m, "DEFAULT_STATE", {}))


def register():
    from .bfcl_bridge import register_env_class
    for c in APPS: register_env_class(c, __name__)


def self_check():
    """Run a short call script on BFCL's class and on the renamed class; state and results must match."""
    from bfcl_eval.eval_checker.multi_turn_eval.multi_turn_utils import execute_multi_turn_func_call
    register()
    scripts = {
        "ChatLinkAPI": ["message_login(user_id='USR001')", "get_user_id(user='Bob')", "send_message(receiver_id='USR002', message='hi there')",
                        "view_messages_sent()", "search_messages(keyword='file')", "add_contact(user_name='Eve')", "delete_message(receiver_id='USR002')",
                        "get_message_stats()"],
        "HelpdeskAPI": ["ticket_login(username='ana', password='pw')", "create_ticket(title='Printer', description='jams', priority=4)",
                        "edit_ticket(ticket_id=1, updates={'priority': 2})", "get_ticket(ticket_id=1)", "resolve_ticket(ticket_id=1, resolution='fixed')",
                        "get_user_tickets(status='Resolved')", "close_ticket(ticket_id=1)", "logout()"],
        "BrokerageAPI": ["trading_login(username='ana', password='pw')", "get_symbol_by_name(name='Apple')", "get_stock_info(symbol='AAPL')",
                         "add_to_watchlist(stock='AAPL')", "place_order(order_type='Buy', symbol='AAPL', price=150.0, amount=10)",
                         "get_order_history()", "fund_account(amount=500)", "get_watchlist()", "remove_stock_from_watchlist(symbol='AAPL')",
                         "get_available_stocks(sector='Technology')", "get_account_info()"],
        "TripDeskAPI": ["list_all_airports()", "get_nearest_airport_by_city(location='Rivermist')", "get_flight_cost(travel_from='RMS', travel_to='SBK', travel_date='2024-11-15', travel_class='economy')",
                        "compute_exchange_rate(base_currency='USD', target_currency='EUR', value=100)", "get_all_credit_cards()"],
    }
    bad = 0
    for new, calls in scripts.items():
        orig = ORIGINAL[new]; fmap = {o: n for o, (n, _) in APPS[new][4].items()}; pm_all = APPS[new][4]
        renamed = []
        for c in calls:
            name, rest = c.split("(", 1)
            for o, n in pm_all[name][1].items(): rest = re.sub(rf"\b{o}=", f"{n}=", rest)
            renamed.append(f"{fmap[name]}({rest}")
        r1, i1 = execute_multi_turn_func_call(calls, {}, [orig], "selfchk_o", f"sc_{new}")
        r2, i2 = execute_multi_turn_func_call(renamed, {}, [new], "selfchk_n", f"sc_{new}")
        s1 = {k: v for k, v in vars(i1[orig]).items() if not k.startswith("_")}
        s2 = {k: v for k, v in vars(i2[new]).items() if not k.startswith("_")}
        same_state = json.dumps(s1, sort_keys=True, default=str) == json.dumps(s2, sort_keys=True, default=str)
        errs = [x for x in r2 if x.startswith("Error during execution")]
        same_res = all(_rewrite(a, fmap, {}) == b for a, b in zip(r1, r2))
        old_blocked = execute_multi_turn_func_call([calls[0]], {}, [new], "selfchk_b", f"sc_{new}")[0][0].startswith("Error")
        ok = same_state and same_res and old_blocked and not errs
        bad += not ok
        print(f"{new:13s} state={same_state} results={same_res} old_name_blocked={old_blocked} errors={len(errs)} {'OK' if ok else 'FAIL'}")
        if not same_res:
            for a, b in zip(r1, r2):
                if _rewrite(a, fmap, {}) != b: print("   ", a[:120], "|", b[:120]); break
    from .leakcheck import check
    for new in APPS:
        ok, why, _ = check(docs(new), "")
        print(f"{new:13s} leakcheck names/params: {'clean' if ok else why[:4]}")
    return bad == 0


if __name__ == "__main__":
    raise SystemExit(0 if self_check() else 1)
