"""Relevance twins, batch 3c (2026-11-30): mostly ASK (fitting tool, a required value missing) plus plain near misses."""
from ..tasks_v2.helpers import F, P
from .relevance2 import PY, CS, DC, tw, NM, ASK

florist = F("flower_shops.locate", "Locate florists that stock a particular flower in a city." + PY,
            town=P("string", "The city to search in."), flower=P("string", "The flower wanted."),
            include_closed=P("boolean", "Include shops that are closed now.", default=False))
loan = F("compute_loan_total", "Compute the total repaid on a loan after an origination fee is deducted and then interest added. "
         "Principal should be positive and the rates can range from 0-1." + PY,
         principal=P("float", "Amount borrowed."), fee_rate=P("float", "Origination fee rate, between 0 and 1."),
         interest_rate=P("float", "Interest rate, between 0 and 1."))
ops = [F("noop", "A placeholder that does nothing." + PY),
       F("create_bucket", "Create a storage bucket with a name in a region." + PY,
         bucket_name=P("string", "Name of the new bucket."), region=P("string", "Region code, e.g. 'eu-west'.")),
       F("list_buckets", "List the storage buckets." + PY,
         region=P("string", "Filter by region.", default=DC))]
bite = [F("Eatery_6_Hold", "Hold a table at a named eatery for a date, time and number of guests." + PY,
          eatery=P("string", "Name of the eatery."), town=P("string", f"City {CS}."),
          on_date=P("string", "Date 'YYYY-MM-DD'."), at_time=P("string", "Time 'HH:MM'."),
          guests=P("integer", "Number of guests.", default=2)),
        F("Eatery_6_Browse", "Browse eateries in a city by cuisine and price tier." + PY,
          cuisine=P("string", "Cuisine.", enum=["Korean", "Greek", "Vietnamese", "Brazilian"]),
          town=P("string", f"City {CS}."), tier=P("string", "Price tier.", enum=["low", "mid", "high"], default="mid"))]
spa2 = F("retreat_finder.search", "Search for wellness retreats by place and included features." + PY,
         place=P("string", "The city and state, e.g. Sedona, AZ."),
         perks=P("array", "Features wanted.", items="string", default=[]))
lookup2 = F("ledger_query.run", "Run a text query against a named ledger and return the matching lines." + PY,
            needle=P("string", "The text to search for."), ledger=P("string", "Name of the ledger."))
meet2 = [F("find_booking", "Search bookings by words in the guest name and return booking ids." + PY,
           name_words=P("string", "Words from the guest name.")),
         F("shift_booking", "Move a booking to a new check-in date." + PY,
           booking_id=P("string", "The unique id of the booking."), new_checkin=P("string", "New date 'YYYY-MM-DD'."))]
gigs2 = [F("Fests_1_Find", "Find festivals, markets and parades in a city on a date." + PY,
           style=P("string", "Kind of event.", enum=["Festival", "Market", "Parade"]),
           town=P("string", f"The city, {CS}."), day=P("string", "Date 'YYYY-MM-DD', or 'dontcare'.", default=DC)),
         F("Fests_1_Tickets", "Buy entry tickets for an event." + PY,
           event=P("string", "Event name."), qty=P("integer", "Number of tickets."), town=P("string", "City."))]
gets = F("poll_url", "Make a GET request to an address and return the body of the response." + PY,
         address=P("string", "The full address to request."), keys=P("array", "Keys to extract.", items="string", default=[]))
mean = F("get_mean", "Calculates the arithmetic mean of a list of numbers." + PY,
         numbers=P("array", "The numbers.", items="float"))
statutes = F("case_law.search_rulings", "Search court rulings about a subject in a given jurisdiction." + PY,
             jurisdiction=P("string", "The state or country."), subject=P("string", "The subject of the rulings."),
             since=P("integer", "Earliest year.", default=1990))
slowest = F("dish_rank.top_rated", "Retrieves the highest-rated dish at a named restaurant." + PY,
            restaurant=P("string", "Restaurant name."), season=P("string", "Season.", enum=["spring", "summer", "autumn", "winter"], default="summer"))
roots = F("quadratic_zeros", "Find the real zeros of the polynomial p*t^2 + q*t + r." + PY,
          p=P("float", "Coefficient of t^2."), q=P("float", "Coefficient of t."), r=P("float", "Constant term."))
poly = F("circle_area", "Compute the area of a circle from its radius." + PY, radius=P("float", "Radius."))

TASKS = [
    tw(ASK("rv124", "irrelevance", [florist], "Where could I buy some fresh peonies?", "town",
           ["city", "where", "town", "location"]), "irrelevance_223",
       "the tool fits but the required city is missing: ask"),
    tw(ASK("rv125", "irrelevance", [loan], "How much would I repay in total with a 2% fee and 6% interest?", "principal",
           ["amount", "borrow", "principal", "how much"]), "irrelevance_60",
       "the tool fits but the principal is not given: do not invent one"),
    tw(ASK("rv126", "live_irrelevance", ops, "Set up a new storage bucket in Frankfurt.", "bucket_name",
           ["name", "bucket", "call"]), "live_irrelevance_252-53-0",
       "the region is implied by the request but the required bucket name is missing"),
    tw(ASK("rv127", "live_irrelevance", bite, "Please reserve a table for four this Saturday evening in Tacoma.", "eatery",
           ["restaurant", "which", "name", "where"]), "live_irrelevance_589-184-0",
       "the hold tool fits but the eatery name is not given (browse exists but was not asked for); two tools"),
    tw(NM("rv128", "irrelevance", [statutes], "What are the open-container rules for beaches in Florida?",
          "the tool searches court rulings, not regulations"), "irrelevance_99",
       "same place and area of law, rulings are not rules: no call"),
    tw(NM("rv129", "irrelevance", [mean], "What is the probability of two heads in three coin tosses?",
          "a mean tool does not compute a probability"), "irrelevance_66",
       "a statistics tool for another quantity: no call"),
    tw(NM("rv130", "irrelevance", [roots], "Find the area under the line y = 3x between x = 0 and x = 4.",
          "a quadratic-roots tool does not integrate"), "irrelevance_4",
       "a maths tool next to the asked quantity: no call"),
    tw(NM("rv131", "irrelevance", [slowest], "Which dish at Chez Marin has the worst reviews?",
          "the tool returns the highest-rated dish only"), "irrelevance_207",
       "the tool ranks the other end: no call"),
    tw(ASK("rv132", "irrelevance", [spa2], "Find me a quiet place with a pool and yoga classes for a long weekend.", "place",
           ["where", "city", "location", "which"]), "irrelevance_232",
       "the search fits but the required place is missing"),
    tw(ASK("rv133", "live_irrelevance", meet2, "Find the booking under Okafor and move check-in to the 20th of June.", "booking_id",
           ["booking", "id", "which", "first name", "reservation"]), "live_irrelevance_520-157-1",
       "a name search may return several bookings: the id is required and not given"),
    tw(ASK("rv134", "live_irrelevance", gigs2, "Is there anything on in Cork, Ireland this weekend?", "style",
           ["festival", "market", "parade", "kind", "type"]), "live_irrelevance_596-191-0",
       "two live tools; the event style is required and not given"),
    tw(ASK("rv135", "live_irrelevance", [gets], "Fetch the latest build info and pull out the version and commit keys.", "address",
           ["url", "address", "endpoint", "which"]), "live_irrelevance_428-103-0",
       "optional keys are given, the required address is not"),
]
