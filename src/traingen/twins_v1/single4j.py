"""Single-turn twins, batch 4j (2026-11-30): missing_param, unrequested_param and value_wrong parents. A required parameter the
user never states (the faces of a standard die), a query that fixes only a city or one date and must leave every other optional
parameter alone, day-long availability windows plus a 'good reputation' flag, a misspelled city, an enum word that differs from
the user's word, and multi-call requests whose values must be mapped. Same tool counts and schema styles as the parents."""
from ..tasks_v2.helpers import A, F, G, P, alt
from .single4i import PET_FIND, PET_VIEW, PRO_FIND, PRO_VIEW, TUT_FIND, TUT_VIEW

PY = " Note that the provided function is in Python 3 syntax."
DC = "dontcare"
CC = "in the format of 'City, State' or 'City, Country', such as 'Denver, CO' or 'Toronto, Canada'"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- multiple_51: the number of faces of 'standard dice' is required but never stated; the count of dice is optional; 3 tools
dice_odds = F("odds.dice_total", "Calculate the probability of a specific total appearing when throwing several dice." + PY,
              target_total=P("integer", "The total of all dice that you want the probability for."),
              dice_count=P("integer", "The number of dice thrown. Default is 1.", default=1),
              faces=P("integer", "The number of faces of each die."))
spin_odds = F("odds.spinner_color", "Calculate the probability of a specific colour appearing when a spinner is spun several times." + PY,
              target_color=P("string", "The colour that you want the probability for."),
              spins=P("integer", "The number of spins. Default is 1.", default=1))
deck_odds = F("odds.deck_draw", "Calculate the probability of a specific card appearing when drawing from shuffled decks." + PY,
              target_card=P("string", "The card that you want the probability for."),
              decks=P("integer", "The number of decks shuffled together. Default is 1.", default=1))

# ---- parallel_multiple_199: two time conversions and an emissions call whose region and months must come from the sentence; 2 tools
clock_shift = F("clock.shift_time", "Convert a clock time from one time zone to another." + PY,
                time=P("string", "The time to convert, such as '9am'."),
                from_zone=P("string", "The time zone to convert from."), to_zone=P("string", "The time zone to convert to."))
carbon = F("carbon_savings.estimate", "Estimate the potential greenhouse gas emissions saved by switching a home to renewable energy." + PY,
           energy_type=P("string", "The type of renewable energy to switch to, such as 'solar' or 'wind'."),
           months=P("integer", "The number of months the renewable energy is used."),
           region=P("string", "The region of the home. Optional.", default=""))

# ---- live_multiple_61-23-0: 'what is playing in the city today' fixes only the city; every optional filter stays default; 3 tools
get_concerts = F("get_concerts", "Retrieves a list of concerts playing in a specified city and venue on a given date, in a language and "
                 "an entry format. If no date is given, today's concerts are returned." + PY,
                 city=P("string", "The city where the concerts are played."),
                 venue=P("string", "The name of the venue. If not given, all venues are included.", default=""),
                 show_date=P("string", "The date of the concerts, in the format 'YYYY-MM-DD'.", default=""),
                 language=P("string", "The language of the show. If not given, all languages are included.", default=""),
                 entry_format=P("string", "The entry format of the concert.", enum=["General", "Seated", "Standing"], default="General"))
get_sets = F("get_set_times", "Retrieves the set times of a specified artist in a given city and venue." + PY,
             city=P("string", "The city where the artist plays."), artist=P("string", "The name of the artist."),
             show_date=P("string", "The date of the show, in the format 'YYYY-MM-DD'."),
             venue=P("string", "The name of the venue.", default=""), language=P("string", "The language of the show.", default=""),
             entry_format=P("string", "The entry format of the concert.", enum=["General", "Seated", "Standing"], default="General"))
get_artist = F("get_artist_details", "Retrieve the detailed information of a specified artist. The function returns the biography and "
               "the latest releases." + PY,
               artist=P("string", "The name of the artist."), include_reviews=P("boolean", "Whether to include fan reviews.", default=False),
               language=P("string", "The language of the answer.", enum=["English", "Hindi", "Marathi"], default="English"))

# ---- live_multiple_464-145-15: a misspelled city ('Baltimor') must be corrected to 'Baltimore, MD'; category and two flags; 5 tools
rail_one = F("Rail_4_SearchSingle", "Search for single-leg rail journeys from an origin station to a destination station on a specific "
             "date, with options for seat class and preferred carrier." + PY,
             origin=P("string", "The name or the code of the station to depart from."),
             destination=P("string", "The name or the code of the station to arrive at."),
             departure_date=P("string", "The date of the journey in the format of 'YYYY-MM-DD'."),
             seat_class=P("string", "The seat class.", enum=["Coach", "Business", "First"], default="Coach"),
             tickets=P("integer", "The number of tickets required.", default=1),
             carrier=P("string", "Preferred carrier. Use 'dontcare' for no preference.", enum=["Northline", "Amtrack Express", "Coastal Rail", DC], default=DC))
rail_ret = F("Rail_4_SearchReturn", "Search for return rail journeys based on origin, destination, dates, seat class and other "
             "preferences." + PY,
             origin=P("string", "The name or the code of the station to depart from."),
             destination=P("string", "The name or the code of the station to arrive at."),
             out_date=P("string", "The outbound date in the format 'YYYY-MM-DD'.", default=""),
             back_date=P("string", "The return date in the format 'YYYY-MM-DD'.", default=""),
             seat_class=P("string", "The seat class.", enum=["Coach", "Business", "First"], default="Coach"),
             tickets=P("integer", "The number of tickets required.", default=1),
             carrier=P("string", "Preferred carrier. Use 'dontcare' for no preference.", enum=["Northline", "Amtrack Express", "Coastal Rail", DC], default=DC))
stay_book = F("Stays_6_Reserve", "Reserve the selected apartment for the given dates and number of guests." + PY,
              area=P("string", "The location of the apartment in the format of 'City, State', such as 'Tulsa, OK'."),
              guests=P("integer", "The number of guests in the booking."),
              arrive=P("string", "The first night of the stay, in the format 'YYYY-MM-DD'."),
              leave=P("string", "The day of departure, in the format 'YYYY-MM-DD'."))
stay_find = F("Stays_6_Search", "Search for available apartments at a specified location, optionally filtering by a washer and by the number "
              "of guests." + PY,
              area=P("string", "The location to search, in the format of 'City, State' or 'City, Country'."),
              has_washer=P("string", "Whether the apartment must have a washer.", enum=["True", "False", DC], default=DC),
              guests=P("integer", "The number of guests to sleep.", default=1),
              min_stars=P("string", "The minimum review rating (1-5 stars).", enum=["1", "2", "3", "4", "5", DC], default=DC))
outings = F("Outings_1_FindPlaces", "Retrieves a list of family outing places in a specified town, filtered by entry fee, type of place "
            "and suitability for children." + PY,
            town=P("string", f"The town where outings are searched for, {CC}."),
            entry_free=P("string", "Whether only places with free entry should be listed. 'True' for free, 'False' for paid.", enum=["True", "False", DC], default=DC),
            venue_type=P("string", "The type of the place.", enum=["Zoo", "Aquarium", "Science Center", "Botanical Garden", "Playground", "Planetarium", DC], default=DC),
            family_friendly=P("string", "Whether the place suits children.", enum=["True", "False", DC], default=DC))

# ---- live_multiple_87-38-4: the user's word ('Mongo') is not the enum string ('mongodb'); 5 tools
docs_help = F("shelf_help", "Provides a help guide or assistance information for using the Shelf application." + PY,
              subject=P("string", "The subject for which help is requested.", enum=["setup", "backups", "usage", "troubleshooting"]),
              lang=P("string", "The language of the help content.", enum=["English", "Spanish", "French", "German"], default="English"),
              with_samples=P("boolean", "Whether practical samples should be included.", default=True))
reg_mysql = F("register_mysql_db", "Register a new MySQL database configuration in the environment so that the application can connect "
              "to it." + PY,
              nickname=P("string", "A unique and recognizable name for the database."), host=P("string", "The network address of the server."),
              port=P("integer", "The port the server is listening on."), schema_name=P("string", "The name of the schema to connect to."),
              username=P("string", "The username used to authenticate."), password=P("string", "The password used to authenticate."))
reg_cache = F("register_cache_node", "Registers a new cache node with a managed caching service." + PY,
              nickname=P("string", "A friendly name to identify the node, for example 'session_cache'.", default="local_cache"),
              host=P("string", "The hostname or IP address of the node. Defaults to 'localhost'.", default="localhost"),
              auth_token=P("string", "A unique token for authenticating requests to the node. Keep it secret."))
dict_default = F("dict_tools.set_default", "Adds a default value to a dictionary if the specified key does not exist." + PY,
                 mapping=P("dict", "The dictionary to which the default value should be added."), key=P("string", "The key to be set."),
                 default_value=P("string", "The value to set for the key if it does not exist."))
list_dbs = F("list_databases", "Retrieves a list of databases registered in the environment, filtered by the database kind if "
             "specified." + PY,
             kind=P("string", "The kind of database to list. If omitted, databases of all kinds are listed.",
                    enum=["all", "mysql", "postgres", "mongodb", "redis"], default="all"))

# ---- parallel_multiple_166: four calls across three tools; a percent becomes a decimal; array of information types; a detail flag
peak_info = F("peak_information", "Retrieve the basic information such as height and prominence of a mountain peak." + PY,
              peak_name=P("string", "The name of the peak."), information=P("array", "The types of information you want about the peak.", items="string"))
savings = F("savings.project_balance", "Calculate the projected balance of a savings deposit given the amount, the yearly rate and "
            "the number of years." + PY,
            deposit=P("integer", "The amount of money deposited."),
            yearly_rate=P("float", "The expected yearly interest rate, as a decimal."),
            years=P("integer", "The number of years the deposit is kept."),
            compounding=P("boolean", "Optional. True if the calculation should take compounding into account. Default is false.", default=False))
patent_fetch = F("patent_case.fetch", "Fetch detailed patent case information from the database." + PY,
                 patent_id=P("string", "The ID of the patent case."), details=P("boolean", "True if the detailed information is needed."))

# ---- parallel_multiple_94: four calls over list tools; the filter condition string and the sorted order must be mapped
order_items = F("order_items", "Sort the elements of a list in ascending or descending order." + PY,
                elements=P("array", "The list of elements to sort.", items="string"),
                direction=P("string", "The order of the sort: 'asc' for ascending order, or 'desc' for descending order.", default="asc"))
add_up = F("add_up", "Add all elements of a numeric list." + PY, elements=P("array", "The list of numeric elements to add.", items="integer"))
keep_items = F("keep_items", "Filter the elements of a list based on a given condition." + PY,
               elements=P("array", "The list of elements to filter.", items="string"), rule=P("string", "The condition to filter the elements on."))

TASKS = [
    tw(A("st310", "multiple", [dice_odds, spin_odds, deck_odds], "Work out the chance that three standard dice add up to 12.",
         [G(dice_odds, target_total=12, dice_count=3, faces=6)]),
       "multiple_51", "the required faces (6) is implied by 'standard dice'; the count of dice is 3; the other tools are distractors"),
    tw(A("st311", "parallel_multiple", [clock_shift, carbon],
         "I have two requests. First, I am in Chicago and it is 9am here. I have a call with a client in Sydney and another "
         "one in Berlin. Tell me the local time in each of those cities at the moment it is 9am in Chicago. Second, I am thinking of moving "
         "my house in Oregon to wind power and I want to know the greenhouse gas emissions I could save. I would use it for 18 months.",
         [G(clock_shift, time=alt("9am", "9:00 AM", "09:00", "9 AM", "9:00am"), from_zone=alt("Chicago", "America/Chicago"),
            to_zone=alt("Sydney", "Australia/Sydney")),
          G(clock_shift, time=alt("9am", "9:00 AM", "09:00", "9 AM", "9:00am"), from_zone=alt("Chicago", "America/Chicago"),
            to_zone=alt("Berlin", "Europe/Berlin")),
          G(carbon, energy_type=alt("wind", "wind power"), months=18, region=alt("Oregon", "OR"))]),
       "parallel_multiple_199", "two conversions from the same source zone plus an emissions call with energy_type 'wind', months 18 and a region"),
    tw(A("st312", "live_multiple", [get_concerts, get_sets, get_artist], "what concerts are playing in Pune today?",
         [G(get_concerts, city="Pune")]),
       "live_multiple_61-23-0", "only the city is stated: 'today' is not turned into a date and no optional filter is invented"),
    tw(A("st313", "live_multiple", [PET_FIND, PET_VIEW], "I'm looking for a pet sitter who can start on July 8, 2027, at 07:30.",
         [G(PET_FIND, available_from="2027-07-08 07:30:00")]),
       "live_multiple_916-191-4", "only a start date and time: formatted 'YYYY-MM-DD HH:mm:ss'; no end, no region, no service, no flag is set"),
    tw(A("st314", "live_multiple", [TUT_FIND, TUT_VIEW],
         "I'm looking for a chemistry tutor in Lisbon, in the Alvalade district, available on the 11th of October, 2027. I would like "
         "ones with a good reputation, please.",
         [G(TUT_FIND, region_id=1, district="Alvalade", available_from="2027-10-11 00:00:00", available_to="2027-10-11 23:59:59",
            service_id=3, is_top_rated=True)]),
       "live_multiple_934-191-22", "'good reputation' is the is_top_rated flag; a single day is a 00:00:00 to 23:59:59 window; 'Lisbon' is region 1"),
    tw(A("st315", "live_multiple", [rail_one, rail_ret, stay_book, stay_find, outings],
         "Please look for an aquarium in Baltimor that is good for children and charges nothing to get in?",
         [G(outings, town="Baltimore, MD", entry_free="True", venue_type="Aquarium", family_friendly="True")]),
       "live_multiple_464-145-15", "the misspelled 'Baltimor' becomes 'Baltimore, MD'; 'no entry fee' is the string 'True'; 5 tools"),
    tw(A("st316", "live_multiple", [dict_default, reg_cache, reg_mysql, docs_help, list_dbs], "Show me every Mongo database we have.",
         [G(list_dbs, kind="mongodb")]),
       "live_multiple_87-38-4", "the user's word 'Mongo' maps to the enum string 'mongodb'; no register or help tool applies"),
    tw(A("st317", "live_multiple", [PRO_FIND, PRO_VIEW],
         "Looking for a repair professional who can work in the Montenegro district, Faro, on May 5, 2027 at 3:30 p.m. Tiling.",
         [G(PRO_FIND, region_id=4, district="Montenegro", available_from="2027-05-05 15:30:00", service_id=15)]),
       "live_multiple_923-191-11", "'3:30 p.m.' is 15:30:00, 'Faro' is region 4 and 'Tiling' is service_id 15; nothing else is set"),
    tw(A("st318", "parallel_multiple", [savings, peak_info, patent_fetch],
         "I have four things to ask. First, I would like to know the height and prominence of Mount Rainier. "
         "Second, I am considering putting $8000 into a savings account with an expected yearly rate of 4%. I plan to keep it for 6 "
         "years and I want the balance it would reach, with compounding counted. Third, pull the full record of "
         "the patent case with the ID 'PT88213'. Finally, tell me where Mount Hood is and the year of its "
         "first ascent.",
         [G(peak_info, peak_name="Mount Rainier", information=alt(["Height", "Prominence"], ["Prominence", "Height"])),
          G(savings, deposit=8000, yearly_rate=0.04, years=6, compounding=True),
          G(patent_fetch, patent_id="PT88213", details=True),
          G(peak_info, peak_name="Mount Hood", information=alt(["Location", "First Ascent Year"], ["Location", "First Ascent"],
                                                                ["First Ascent Year", "Location"]))]),
       "parallel_multiple_166", "four calls over three tools: 4% becomes 0.04, a repeated tool with an array of info types, flags set to true"),
    tw(A("st319", "parallel_multiple", [order_items, add_up, keep_items],
         "I have the fruits ['pear', 'fig', 'plum', 'kiwi', 'mango']. Start with 'order_items' to put them in descending order. Next, run "
         "'keep_items' on the same fruits and keep only those whose name begins with the letter 'p'. Then take the numbers "
         "[4, 8, 15, 16, 23] and use 'add_up' to get their total. Finally, call 'order_items' once more on the names ['delta', "
         "'alpha', 'charlie', 'bravo'] in ascending order.",
         [G(order_items, elements=alt(["pear", "fig", "plum", "kiwi", "mango"], ["plum", "pear", "mango", "kiwi", "fig"]),
            direction=alt("desc", "descending")),
          G(keep_items, elements=["pear", "fig", "plum", "kiwi", "mango"], rule=alt("startswith(p)", "startwith(p)", "starts_with(p)")),
          G(add_up, elements=[4, 8, 15, 16, 23]),
          G(order_items, elements=alt(["delta", "alpha", "charlie", "bravo"], ["alpha", "bravo", "charlie", "delta"]), direction=alt("asc", ""))]),
       "parallel_multiple_94", "four calls in order of the sentence: direction 'desc', a filter rule 'startswith(p)', a plain sum, an ascending sort of words"),
]
