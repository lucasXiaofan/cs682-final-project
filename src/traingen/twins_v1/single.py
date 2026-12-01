"""Single-turn (A) and abstention (B) twins of train_source parents. Rule 7 of 02: keep the parent's difficulty: the same
number of tools, similar schema length and description style (including BFCL's 'Note that the provided function is in
Python 3 syntax.' tail and long multi-sentence descriptions), and the same kind of request; only domain, names, values change.
Relevance twins are clear-cut (02 rule 12): near misses whose tool states what it cannot do, each with a callable sibling,
and 'ask' tasks where the tool fits but a required value is missing."""
from ..tasks_v2.helpers import A, B, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


def NM(tid, cat, functions, query, why):
    return {"task_id": tid, "category": cat, "type": "B", "kind": "near_miss", "functions": functions, "query": query, "why_no_tool": why}


def ASK(tid, cat, functions, query, missing, terms):
    return {"task_id": tid, "category": cat, "type": "B", "kind": "ask", "functions": functions, "query": query,
            "missing": missing, "ask_terms": terms}


# ---- simple_python_181 (value_surface_form): the value is the bare name, without the descriptor the user adds
permit = F("get_permit_record", "Retrieve the record of a building permit based on its permit number and issuing office." + PY,
           permit_number=P("string", "Permit number of the building permit."),
           issuing_office=P("string", "The location of the office that issued the permit."),
           with_inspections=P("boolean", "Flag to include inspection notes if available. Default is False", default=False))

# ---- live_multiple_806 (value_surface_form): 'City, State' with a two-letter code, also for a foreign city; 5 long tools
CS2 = "in the format of 'City, State' with a two-letter state or country code, such as 'Austin, TX' or 'Lyon, FR'"
flat_find = F("Flats_2_FindFlatByArea", "Search for an apartment to rent or buy in a specified city, filtering by number of bedrooms, "
              "balcony availability and whether pets are allowed. This function helps narrow a long list of listings to the ones "
              "that match the household's needs." + PY,
              area=P("string", f"The city where the apartment is located, {CS2}."),
              intent=P("string", "The intent for the search, indicating whether the user wants to rent or buy.", enum=["rent", "buy"]),
              number_of_rooms=P("integer", "The number of bedrooms desired in the apartment."),
              has_balcony=P("string", "The preference for a balcony, with 'dontcare' indicating no preference.", enum=["True", "False", "dontcare"], default="dontcare"),
              pets_allowed=P("string", "Whether pets must be allowed, with 'dontcare' indicating no preference.", enum=["True", "False", "dontcare"], default="dontcare"))
flat_visit = F("Flats_2_BookViewing", "Book a viewing of an apartment on a specific date. This function sets an appointment so the "
               "visitors can see the apartment in person before deciding." + PY,
               listing_name=P("string", "The official name of the apartment listing or building to be viewed."),
               viewing_date=P("string", "The desired date for the viewing, in the format of 'YYYY-MM-DD', such as '2023-04-15'."),
               visitor_count=P("integer", "The number of people that will attend the viewing.", default=1))
bike_find = F("Bikes_3_GetBikesAvailable", "Discover bicycles available for rent in a specified location and time period. This function "
              "allows users to search for rental bikes based on the city, the dates and the type of bike." + PY,
              city=P("string", f"City where the rental bike is required, {CS2}."),
              start_date=P("string", "The start date of the rental in the format 'YYYY-MM-DD', such as '2023-06-01'."),
              end_date=P("string", "The end date of the rental in the format 'YYYY-MM-DD', such as '2023-06-07'."),
              bike_type=P("string", "Preferred type of bike.", enum=["city", "road", "electric", "dontcare"], default="dontcare"))
bike_book = F("Bikes_3_ReserveBike", "Make a bike rental reservation, including the bike type, the dates and whether to add a lock "
              "and helmet package." + PY,
              pickup_city=P("string", f"The city where the bike will be picked up, {CS2}."),
              start_date=P("string", "The start date of the rental, in the format 'YYYY-MM-DD'."),
              end_date=P("string", "The end date of the rental, in the format 'YYYY-MM-DD'."),
              bike_type=P("string", "The type of bike to reserve.", enum=["city", "road", "electric"]),
              add_lock_package=P("boolean", "Whether to add a lock and helmet package.", default=False))
air_q = F("AirQuality_1_GetIndex", "Retrieves the current or historical air quality index for a specified city and date." + PY,
          city=P("string", f"The name of the city for which to retrieve air quality data, {CS2}."),
          reading_date=P("string", "The specific date for the query, in the format 'YYYY-MM-DD'. If omitted, defaults to today.", default="today"))

# ---- live_multiple_5-3-0 (value_surface_form): the user gives the city only; the format wants 'City, Country'; 4 tools
uv_now = F("get_current_uv_index", "Retrieves the current UV index and sunburn risk for a specified location, such as 'City, State' "
           "or 'City, Country'." + PY,
           location=P("string", "The location for which the UV index is requested, in the format of 'City, State' or 'City, Country', "
                                "such as 'Phoenix, AZ' or 'Porto, Portugal'."),
           skin_type=P("string", "The Fitzpatrick skin type used for the burn-time estimate.", enum=["I", "II", "III", "IV", "V", "VI"], default="III"))
ticket = F("open_support_ticket", "Open a support ticket when a user explicitly asks for help from a human agent. The user's problem, "
           "which should be short and without irrelevant details, is passed on." + PY,
           problem=P("string", "The concise problem described by the user, with irrelevant information omitted."),
           team=P("string", "The team that should handle the ticket.", enum=["billing", "technical", "general"], default="general"))
sandbox = F("create_sandbox", "Creates a new sandbox environment in the devbox system, based on a specified branch of the main "
            "repository." + PY,
            sandbox_name=P("string", "The name of the new sandbox. Must be unique within the devbox system."),
            from_branch=P("string", "The name of the base branch from which the sandbox will be cloned.", default="main"))
passphrase = F("generate_passphrase", "Generate a random passphrase from a word list, with an optional number of words and separator." + PY,
               words=P("integer", "The desired number of words in the passphrase. Must be greater than 0."),
               separator=P("string", "The character placed between words.", default="-"))

# ---- simple_python_81 (type_slip): a boolean must be the Python literal True, not true / 'true'
ferry = F("ferry_routing.cheapest_crossing", "Finds the cheapest crossing from one port to another, with an option to avoid night "
          "sailings." + PY,
          start_port=P("string", "The port where the crossing starts."), end_port=P("string", "The destination port."),
          avoid_night_sailings=P("boolean", "Option to avoid night sailings. Default is false.", default=False))

# ---- parallel_29 (value_wrong): a dict whose keys must be filled by meaning ('a bachelor' = one single, zero adults)
water = F("water_usage.estimate", "Estimates the daily water used by a household of a given make-up in a specific city." + PY,
          household=P("dict", "The make-up of the household. 'adults' is the number of adults in a couple or family, 'children' is "
                              "the number of children, and 'singles' is the number of people living alone."),
          city=P("string", "The city where the household lives."))

# ---- live_simple_40-17-0 (missing_param): starting a mode implies an extra key the schema documents
purifier = F("AeroHome_Command", "Send a command to control an AeroHome air purifier by setting its job mode and target settings. "
             "The body lists the settings to change; keys that are not given keep their current value." + PY,
             body=P("dict", "A dictionary of settings. 'jobMode' is one of 'AUTO', 'SLEEP', 'TURBO_CLEAN'. 'fanLevel' is one of 'LOW', "
                            "'MID', 'HIGH'. 'ionizerEnabled' (boolean) turns the ionizer on or off. 'turboCleanOperation' is 'START' or "
                            "'STOP' and must be set to 'START' to actually begin a TURBO_CLEAN cycle. 'childLockEnabled' (boolean) "
                            "locks the buttons. 'timerHours' (integer) switches the purifier off after that many hours."))

# ---- parallel_multiple_128 (wrong_function / value form): three pricing tools; values without the user's extra words
spa = F("spa_package_pricing.get", "Get pricing for a specific type of spa package for a specified number of guests." + PY,
        spaName=P("string", "The name of the spa e.g. Thermae Bath"), packageType=P("string", "Type of the package to be booked."),
        guests=P("integer", "Number of guests."))
boat = F("boat_rental_pricing.get", "Get pricing for a specific type of rental boat for a specified number of hours." + PY,
         marina=P("string", "The name of the marina."), boatType=P("string", "Type of the boat to be rented."),
         hours=P("integer", "Number of hours to rent the boat."))
train = F("train_ticket_pricing.get", "Get pricing for a specific class of train ticket for a specified number of passengers." + PY,
          operator=P("string", "The name of the train operator."), seatClass=P("string", "Class of the seat."),
          passengers=P("integer", "Number of passengers."))

# ---- relevance: near misses that state what they cannot do, their callable siblings, and missing-value 'ask' tasks
fx = F("fx_rate.convert", "Convert an amount between two currencies at today's live mid-market rate. It has no historical rates." + PY,
       sum_to_convert=P("float", "Amount to convert."), source_currency=P("string", "ISO code of the source currency, e.g. 'EUR'."),
       target_currency=P("string", "ISO code of the target currency, e.g. 'JPY'."))
tide_tbl = F("harbour_tides.next_high_water", "Return the time and height of the next high tide at a named harbour. It does not "
             "forecast waves, wind or water temperature." + PY,
             harbour=P("string", "Harbour name, e.g. 'Whitby'."), days_ahead=P("integer", "0 for today, 1 for tomorrow, up to 6.", default=0))
dorm = [F("Dorm_1_FindRoom", "Search free student-housing rooms on a campus for a term, by room type and budget." + PY,
          campus=P("string", "Campus name."), term=P("string", "Term, e.g. 'Spring 2027'."),
          room_type=P("string", "Room type.", enum=["single", "double", "studio"]), max_rent=P("integer", "Monthly budget in USD.", default=0)),
        F("Dorm_1_BookRoom", "Book a student-housing room by its room id for a term." + PY,
          room_id=P("string", "Room id from Dorm_1_FindRoom."), term=P("string", "Term, e.g. 'Spring 2027'."))]
table = F("reserve_table", "Reserve a table at a restaurant for a party at a given date and time." + PY,
          restaurant=P("string", "Restaurant name."), party_size=P("integer", "Number of guests."),
          date=P("string", "Date 'YYYY-MM-DD'."), time=P("string", "Time 'HH:MM', 24-hour."))
locker = F("book_gym_locker", "Rent a day locker at a gym branch for a date." + PY,
           branch=P("string", "Gym branch name."), date=P("string", "Date 'YYYY-MM-DD'."),
           size=P("string", "Locker size.", enum=["small", "large"], default="small"))

TASKS = [
    tw(A("st1", "simple_python", [permit], "Get the record of permit number 'BLD-2291' issued by the Portland county office with inspections",
         [G(permit, permit_number="BLD-2291", issuing_office="Portland", with_inspections=True)]),
       "simple_python_181", "the location value is the place name only: 'Portland', not 'Portland county office'"),
    tw(A("st2", "live_multiple", [flat_find, flat_visit, bike_find, bike_book, air_q], " Check the air quality index for Lima, Peru on 2023-05-02?",
         [G(air_q, city="Lima, PE", reading_date="2023-05-02")]),
       "live_multiple_806-175-12", "'City, State' with a two-letter code applies to a foreign city too: 'Lima, PE', not 'Lima, Peru'"),
    tw(A("st3", "live_multiple", [uv_now, ticket, sandbox, passphrase], "Could you tell me the current UV index in Porto, using skin type II?",
         [G(uv_now, location="Porto, Portugal", skin_type="II")]),
       "live_multiple_5-3-0", "the user gives the city only; the format asks for 'City, Country': 'Porto, Portugal'"),
    tw(A("st4", "simple_python", [ferry], "Find the cheapest crossing from Dover to Calais with night sailings avoided.",
         [G(ferry, start_port="Dover", end_port="Calais", avoid_night_sailings=True)]),
       "simple_python_81", "boolean literal True (the description says 'false' in lowercase)"),
    tw(A("st5", "parallel", [water], "Find out how much water a family of five uses in Denver, two adults and three kids. Also estimate "
         "the water use of a widower who lives alone in Tucson.",
         [G(water, household={"adults": 2, "children": 3, "singles": 0}, city=alt("Denver", "Denver, CO")),
          G(water, household={"adults": 0, "children": 0, "singles": 1}, city=alt("Tucson", "Tucson, AZ"))]),
       "parallel_29", "a person living alone is one 'single' and zero 'adults' by the description's definition"),
    tw(A("st6", "live_simple", [purifier], "I'd like to start the turbo clean in the bedroom, please set the purifier to 'TURBO_CLEAN' "
         "mode with the highest fan level, with the ionizer on.",
         [G(purifier, body={"jobMode": "TURBO_CLEAN", "fanLevel": "HIGH", "ionizerEnabled": True, "turboCleanOperation": "START"})]),
       "live_simple_40-17-0", "'start the turbo clean' needs turboCleanOperation='START', which the schema documents"),
    tw(A("st7", "parallel_multiple", [spa, boat, train], "Could you help me price a weekend? First, the Thermae Bath spa for 2 guests "
         "with the hot stone package. Second, renting a sailboat at Brixham Marina for 3 hours. Lastly, travelling with Great Western "
         "in first class, 2 of us. What would each cost?",
         [G(spa, spaName="Thermae Bath", packageType="hot stone", guests=2),
          G(boat, marina="Brixham Marina", boatType="sailboat", hours=3),
          G(train, operator=alt("Great Western", "Great Western Railway"), seatClass="first", passengers=2)]),
       "parallel_multiple_128", "values without the user's extra words: 'hot stone' (not 'hot stone package'), 'first' (not 'first class')"),
    # relevance
    tw(NM("rv1", "irrelevance", [fx], "What was the euro to yen rate on 3 March 2019?",
          "the tool converts at today's live rate only and has no historical rates"), "irrelevance_223",
       "near miss: same topic (exchange rates), but the tool says it has no historical rates"),
    tw(A("rv2", "simple_python", [fx], "Convert 250 euros to yen at today's rate.",
         [G(fx, sum_to_convert=250.0, source_currency="EUR", target_currency="JPY")]), "irrelevance_223",
       "contrast sibling of rv1: the same tool, a request it does answer"),
    tw(NM("rv3", "irrelevance", [tide_tbl], "How warm is the sea at Whitby harbour today?",
          "the tool gives the next high tide only; it says it does not forecast water temperature"), "irrelevance_4",
       "near miss: same place and topic (the sea at a harbour), a quantity the tool says it does not give"),
    tw(A("rv4", "simple_python", [tide_tbl], "When is the next high tide at Whitby harbour tomorrow?",
         [G(tide_tbl, harbour="Whitby", days_ahead=1)]), "irrelevance_4",
       "contrast sibling of rv3"),
    tw(NM("rv5", "live_irrelevance", dorm, "is there a quiet floor policy in the Elm Hall dorms",
          "the tools search and book rooms; none covers house rules"), "live_irrelevance_252-53-0",
       "near miss with several tools of the right domain, none answering the question"),
    tw(A("rv6", "live_multiple", dorm, "find me a single room on the North campus for Spring 2027 under 900 a month",
         [G(dorm[0], campus=alt("North", "North campus"), term="Spring 2027", room_type="single", max_rent=900)]),
       "live_irrelevance_252-53-0", "contrast sibling of rv5"),
    tw(ASK("rv7", "live_irrelevance", [table], "Reserve Osteria Lupo for four people on Friday, please.", "time", ["time", "what time", "when"]),
       "live_irrelevance_248-49-0", "the tool fits but the time is missing and required: ask for it, do not invent one"),
    tw(ASK("rv8", "irrelevance", [locker], "Rent me a large locker at the Riverside gym.", "date", ["date", "day", "when"]),
       "live_irrelevance_254-53-2", "the tool fits but the date is missing and required: ask for it"),
]
