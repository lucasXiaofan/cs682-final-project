"""Single-turn twins (types A and B). Each task: twin_of = the eval item whose MECHANISM it carries, trap = that mechanism.
Only the mechanism is taken from the eval item (docs/methodology/01b_test_set_failure_analysis.md); domain, functions,
parameter names, wording and values are new. Items whose gold depends on a BFCL quirk (e.g. a year the query never gives,
'brownies' -> 'dessert') get no twin: the teacher cannot show a rule for them."""
from ..tasks_v2.helpers import A, B, F, G, P, alt


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


CS = "in the format of 'City, State' (e.g. 'Austin, TX')"
CSC = "in the format of 'City, State' for US places or 'City, Country' elsewhere (e.g. 'Austin, TX', 'Lyon, France')"
FLAG = "'True', 'False' or 'dontcare'"

# ------------------------------------------------------------------ value_surface_form: the schema fixes the form, the user gives less
mk_find = F("Markets_1_FindMarket", "Find farmers markets in a city, optionally on one date and for one kind of produce.",
            city=P("string", f"The city of the market, {CS}."), produce=P("string", "Kind of produce sold, e.g. 'berries'."),
            market_date=P("string", "Market day in the format 'YYYY-MM-DD'. Use 'dontcare' for any day.", default="dontcare"))
mk_stall = F("Markets_1_ReserveStall", "Reserve a vendor stall at a farmers market.",
             market_name=P("string", "Name of the market."), market_date=P("string", "Market day, 'YYYY-MM-DD'."),
             stall_size=P("string", "Stall size.", enum=["small", "large"], default="small"))
cab = F("Cabs_2_RequestCab", "Request a cab to an address.", address=P("string", "Street address of the destination."),
        riders=P("integer", "Number of riders."))

comedy = F("Shows_2_FindComedy", "Find stand-up comedy and improv shows in a city on a date.",
           city=P("string", f"The city of the show, {CSC}."), show_date=P("string", "Show date, 'YYYY-MM-DD'.", default="dontcare"),
           style=P("string", "Show style.", enum=["stand-up", "improv", "dontcare"], default="dontcare"))
comedy_buy = F("Shows_2_BuyComedyTickets", "Buy tickets for a comedy show.", show_name=P("string", "Show title."),
               seats=P("integer", "Number of seats, 1 to 8."), show_date=P("string", "Show date, 'YYYY-MM-DD'."),
               city=P("string", f"The city of the show, {CSC}."))

cabin_find = F("Lodging_5_SearchCabin", "Search cabins to rent in an area, filtered by guests, rating and pets.",
               area=P("string", f"The area of the cabin, {CSC}."), guests=P("integer", "Number of guests; 0 means dontcare.", default=0),
               min_rating=P("float", "Minimum review rating from 1.0 to 5.0; 0.0 means dontcare.", default=0.0),
               pets_ok=P("string", f"Whether pets must be allowed: {FLAG}.", default="dontcare"))
cabin_book = F("Lodging_5_BookCabin", "Book a cabin for dates and a number of guests.",
               area=P("string", f"The area of the cabin, {CSC}."), guests=P("integer", "Number of guests."),
               arrive=P("string", "Arrival date 'YYYY-MM-DD'."), depart=P("string", "Departure date 'YYYY-MM-DD'."))

lanes_find = F("Bowling_1_FindSessions", "Find open bowling sessions in a city, optionally at one alley and of one kind.",
               city=P("string", f"The city of the alley, {CS}."),
               alley=P("string", "Name of the bowling alley; 'any' for all alleys.", default="any"),
               session_kind=P("string", "Kind of session.", enum=["open", "league", "glow", "dontcare"], default="dontcare"))
lanes_book = F("Bowling_1_BookLane", "Book a lane at a bowling alley.", alley=P("string", "Name of the bowling alley."),
               city=P("string", f"The city of the alley, {CS}."), players=P("integer", "Number of players."),
               start_time=P("string", "Start time 'HH:MM', 24-hour."))
lanes_shoes = F("Bowling_1_ShoeSizes", "Rental shoe sizes in stock at a bowling alley.", alley=P("string", "Name of the bowling alley."))

trails = F("Outdoors_3_FindTrails", "Find hiking trails near a city, filtered by parking fee, dogs and difficulty.",
           location=P("string", f"City or town near the trails, {CS}."),
           free_parking=P("string", f"Whether parking must be free: {FLAG}.", default="dontcare"),
           dog_friendly=P("string", f"Whether dogs are allowed: {FLAG}.", default="dontcare"),
           difficulty=P("string", "Trail difficulty.", enum=["easy", "moderate", "hard", "dontcare"], default="dontcare"))
camp = F("Outdoors_3_ReserveCampsite", "Reserve a campsite in a park.", park=P("string", "Park name."),
         nights=P("integer", "Number of nights."), arrive=P("string", "Arrival date 'YYYY-MM-DD'."))
rail = F("Trains_4_FindRail", "Find trains between two cities on a date.", depart_city=P("string", f"Departure city, {CS}."),
         arrive_city=P("string", f"Arrival city, {CS}."), travel_date=P("string", "Travel date 'YYYY-MM-DD'."))

tours = F("Tours_2_FindTours", "Find guided tours in a city, filtered by category and by who they suit.",
          city=P("string", f"The city of the tour, {CS}."),
          senior_friendly=P("string", f"Whether the tour suits older visitors: {FLAG}.", default="dontcare"),
          category=P("string", "Tour category such as 'History' or 'Food'; 'dontcare' for all.", default="dontcare"))

shows = F("Nightlife_1_FindShows", "Find live music nights in a city.", genre=P("string", "Music genre."),
          city=P("string", f"The city of the venue, {CS}."), night=P("string", "Date 'YYYY-MM-DD'; 'any' for any date.", default="any"))
coach = F("Coaches_1_FindCoach", "Find intercity coach trips.", from_city=P("string", f"Departure city, {CS}."),
          to_city=P("string", f"Arrival city, {CS}."), trip_date=P("string", "Trip date 'YYYY-MM-DD'."))
inn = F("Inns_3_SearchInn", "Search inns and bed-and-breakfasts in a city.", location=P("string", f"The city of the inn, {CS}."),
        stars=P("string", "Star rating from '1' to '5', or 'dontcare'.", default="dontcare"),
        pets=P("boolean", "Whether pets must be allowed.", default=False))
inn_book = F("Inns_3_BookInn", "Book rooms at an inn.", inn_name=P("string", "Name of the inn."),
             location=P("string", f"The city of the inn, {CS}."), nights=P("integer", "Number of nights."),
             check_in=P("string", "Check-in date 'YYYY-MM-DD'."))

air = F("Air_2_GetAirQuality", "Air quality index for a city on a date.", city=P("string", f"The city, {CS}."),
        on_date=P("string", "Date 'YYYY-MM-DD'; 'today' for now.", default="today"))
apt = F("Homes_4_FindApartment", "Find apartments to rent in a city.", city=P("string", f"The city, {CS}."),
        bedrooms=P("integer", "Number of bedrooms."))
scooter = F("Scooters_1_Unlock", "Unlock a rental e-scooter by its code.", scooter_code=P("string", "Code printed on the scooter."))

ballet = F("Stage_2_FindPerformances", "Find dance and theater performances in a city on a date.",
           kind=P("string", "Kind of performance, e.g. 'ballet', 'opera', 'play'."), city=P("string", f"The city, {CS}."),
           perf_date=P("string", "Date 'YYYY-MM-DD'.", default="dontcare"))
hockey = F("Sports_5_FindGames", "Find sports games in a city on a date.", sport=P("string", "Sport, e.g. 'hockey'."),
           city=P("string", f"The city, {CSC}."), game_date=P("string", "Game date in the format 'MM/DD/YYYY'.", default="dontcare"))
hockey_buy = F("Sports_5_BuyTickets", "Buy tickets for a game.", game=P("string", "Teams, e.g. 'Hawks vs Owls'."),
               tickets=P("integer", "Number of tickets."), game_date=P("string", "Game date 'MM/DD/YYYY'."))
wind = F("Wind_1_GetForecast", "Wind speed and direction forecast for a city on a date.", city=P("string", f"The city, {CS}."),
         forecast_date=P("string", "Date 'YYYY-MM-DD'; 'today' if not given.", default="today"))
ferry_time = F("Ferries_1_Timetable", "Ferry departures from a terminal.", terminal=P("string", "Terminal name."))

SURFACE = [
    tw(A("cs1", "live_multiple", [mk_find, mk_stall, cab], "Any farmers market selling berries in Boise on 2027-6-5?",
         [G(mk_find, city=alt("Boise, ID", "Boise, Idaho"), produce=alt("berries", "Berries"), market_date="2027-06-05")]),
       "live_multiple_399-139-3", "schema asks 'City, State', user gives the city only; date not zero-padded"),
    tw(A("cs2", "live_multiple", [comedy, comedy_buy, cab], "Is there any stand-up comedy in Dublin on 2027-04-18?",
         [G(comedy, city=alt("Dublin, Ireland", "Dublin, IE"), show_date="2027-04-18", style=alt("stand-up", "", "dontcare"))]),
       "live_multiple_402-139-6", "schema asks 'City, Country' outside the US, user gives the city only"),
    tw(A("cs3", "live_multiple", [cabin_find, cabin_book], "Heading to Queenstown soon. Search for a cabin rated 4.2 or higher for two guests.",
         [G(cabin_find, area=alt("Queenstown, New Zealand", "Queenstown, NZ"), guests=2, min_rating=4.2)]),
       "live_multiple_294-130-3", "'City, Country' form for a non-US city given alone"),
    tw(A("cs4", "live_multiple", [lanes_find, lanes_book, lanes_shoes], "Does Starlite Lanes in Pocatello have glow bowling? What sessions are on?",
         [G(lanes_find, city=alt("Pocatello, ID", "Pocatello, Idaho"), alley="Starlite Lanes", session_kind="glow")]),
       "live_multiple_431-141-20", "'City, State' for a small city given alone, plus a venue filter"),
    tw(A("cs5", "live_multiple", [trails, camp, rail], "Find a dog-friendly hiking trail near Asheville where you have to pay for parking.",
         [G(trails, location=alt("Asheville, NC", "Asheville, North Carolina"), free_parking="False", dog_friendly="True")]),
       "live_multiple_467-145-18", "'City, State' given as city only; string flags 'True'/'False'"),
    tw(A("cs6", "live_multiple", [tours, camp, rail], "My parents are visiting Savannah. Which tours there suit older visitors?",
         [G(tours, city=alt("Savannah, GA", "Savannah, Georgia"), senior_friendly="True")]),
       "live_multiple_472-145-23", "'City, State' given as city only; string flag 'True'"),
    tw(A("cs7", "live_multiple", [coach, shows, inn, inn_book], "Looking for a jazz night in Memphis. Any ideas?",
         [G(shows, genre=alt("jazz", "Jazz"), city=alt("Memphis, TN", "Memphis, Tennessee"))]),
       "live_multiple_560-155-0", "'City, State' given as city only, among distractor tools"),
    tw(A("cs8", "live_multiple", [inn, inn_book], "Can you find me a four-star inn in Santa Fe?",
         [G(inn, location=alt("Santa Fe, NM", "Santa Fe, New Mexico"), stars="4")]),
       "live_multiple_603-158-9", "'City, State' given as city only; a star rating declared as a string"),
    tw(A("cs9", "live_multiple", [apt, air, scooter], "I need to know how the air quality is in Moab.",
         [G(air, city=alt("Moab, UT", "Moab, Utah"))]),
       "live_multiple_796-175-2", "'City, State' given as city only"),
    tw(A("cs10", "live_multiple", [ballet, coach, inn], "find a ballet performance in Tulsa on the 9th of May 2027",
         [G(ballet, kind=alt("ballet", "Ballet"), city=alt("Tulsa, OK", "Tulsa, Oklahoma"), perf_date="2027-05-09")]),
       "live_multiple_565-155-5", "'City, State' given as city only; spoken date to 'YYYY-MM-DD'"),
    tw(A("cs11", "live_multiple", [hockey, hockey_buy],
         "I'll be in Halifax, Canada this coming Saturday and want to catch a hockey game. Today is Tuesday, March 2nd 2027.",
         [G(hockey, sport=alt("hockey", "Hockey"), city=alt("Halifax, Canada", "Halifax, NS"), game_date="03/06/2027")]),
       "live_multiple_525-151-1", "relative day from a stated date, in the schema's 'MM/DD/YYYY' format"),
    tw(A("cs12", "live_multiple", [wind, ferry_time, scooter], "How windy will Reno, NV be the day after tomorrow? today is 2027.4.7",
         [G(wind, city="Reno, NV", forecast_date="2027-04-09")]),
       "live_multiple_676-163-1", "relative date from a stated date, zero-padded 'YYYY-MM-DD'"),
]

# ------------------------------------------------------------------ type_slip: booleans written as JSON true/false (decoded as strings)
batches = F("nursery_list_batches", "List the seedling batches of a grower, active and archived.",
            grower_id=P("integer", "Numeric id of the grower."), include_archived=P("boolean", "Whether archived batches are listed too.", default=False),
            sort_by=P("string", "Sort key.", enum=["date", "name"], default="date"))
batch_detail = F("nursery_batch_detail", "Details of one seedling batch.", batch_name=P("string", "Batch name."),
                 with_costs=P("boolean", "Whether cost lines are included.", default=False))
browse = F("fs_browse", "Show the entries of a folder.", folder_path=P("string", "Path of the folder."),
           show_hidden=P("boolean", "Whether hidden entries are shown.", default=False),
           order=P("string", "Name order.", enum=["asc", "desc"], default="asc"))
thumbs = F("make_thumbnails", "Create thumbnails for every image in a folder.", folder_path=P("string", "Path of the folder."))
clinic = F("Clinics_2_FindTherapist", "Find a therapist in a city.", city=P("string", f"The city, {CS}."),
           specialty=P("string", "Kind of therapist, e.g. 'Physical Therapist'."),
           takes_insurance=P("boolean", "Whether the therapist must accept insurance.", default=True))
clinic_book = F("Clinics_2_BookVisit", "Book a visit with a therapist.", therapist=P("string", "Therapist name."),
                visit_date=P("string", "Date 'YYYY-MM-DD'."), visit_time=P("string", "Time 'HH:MM'."))
realty = F("Realty_3_SearchListings", "Search homes to rent or buy in a city.", area=P("string", f"The city, {CS}."),
           intent=P("string", "Rent or buy.", enum=["rent", "buy"]), beds=P("integer", "Bedrooms."), baths=P("integer", "Bathrooms."),
           has_balcony=P("boolean", "Whether a balcony is required.", default=False), has_pool=P("boolean", "Whether a pool is required.", default=False))
realty_tour = F("Realty_3_TourListing", "Schedule a tour of a listing.", listing=P("string", "Listing name."), tour_date=P("string", "Date 'YYYY-MM-DD'."))
w_send = F("Wallet_2_SendMoney", "Send money to a contact.", source=P("string", "Where the money comes from.", enum=["wallet balance", "debit card", "credit card"]),
           amount=P("float", "Amount in USD."), recipient=P("string", "Contact name."),
           hide_from_feed=P("boolean", "Whether the transfer is hidden from the public feed.", default=False))
w_req = F("Wallet_2_RequestMoney", "Ask a contact to pay you.", payer=P("string", "Contact name."), amount=P("float", "Amount in USD."),
          hide_from_feed=P("boolean", "Whether the request is hidden from the public feed.", default=False))
barber = F("Grooming_1_FindBarber", "Find barber shops in a city.", city=P("string", f"The city, {CS}."),
           walk_ins=P("boolean", "Whether the shop must take walk-ins.", default=False))
barber_book = F("Grooming_1_BookChair", "Book a chair at a barber shop.", shop=P("string", "Shop name."), slot=P("string", "Time 'HH:MM'."))
sitters = F("find_pet_sitters", "Find pet sitters by age range and service group.", min_age=P("integer", "Minimum age."),
            max_age=P("integer", "Maximum age."), group_id=P("integer", "Service group id."),
            offers_overnight=P("boolean", "Whether the sitter offers overnight stays."))
sitter_rate = F("pet_sitter_rates", "Hourly rates of one pet sitter.", sitter_id=P("integer", "Sitter id."))

BOOL = [
    tw(A("bo1", "live_multiple", [batch_detail, batches], 'list every seedling batch of grower "Ines", grower id 88, archived ones too',
         [G(batches, grower_id=88, include_archived=True)]), "live_multiple_165-65-1", "boolean must be Python True"),
    tw(A("bo2", "live_multiple", [thumbs, browse], "show what's in the '/srv/media' folder, hidden entries included, names Z to A",
         [G(browse, folder_path="/srv/media", show_hidden=True, order="desc")]), "live_multiple_223-97-0", "boolean must be Python True"),
    tw(A("bo3", "live_multiple", [clinic, clinic_book], "I'm in Bend, OR and need a physical therapist who takes my insurance.",
         [G(clinic, city="Bend, OR", specialty=alt("Physical Therapist", "physical therapist", "Physical Therapy", "physical therapy"),
            takes_insurance=alt("", True))]), "live_multiple_287-129-2", "boolean must be Python True (or omitted at its default)"),
    tw(A("bo4", "live_multiple", [realty, realty_tour], "I want to buy a 3-bedroom, 2-bath place in Raleigh, NC with a balcony and a pool.",
         [G(realty, area="Raleigh, NC", intent="buy", beds=3, baths=2, has_balcony=True, has_pool=True)]),
       "live_multiple_539-152-1", "two booleans must be Python True"),
    tw(A("bo5", "live_multiple", [w_req, w_send], "Send $35 to Priya from my wallet balance and keep it off the public feed.",
         [G(w_send, source="wallet balance", amount=35.0, recipient="Priya", hide_from_feed=True)]),
       "live_multiple_743-168-5", "boolean must be Python True"),
    tw(A("bo6", "live_multiple", [w_req, w_send], "Ask Tomas to pay me back $18.50, and let it show on the public feed.",
         [G(w_req, payer="Tomas", amount=18.5, hide_from_feed=alt("", False))]),
       "live_multiple_890-185-0", "boolean must be Python False (or omitted at its default)"),
    tw(A("bo7", "live_multiple", [barber, barber_book], "Find a barber shop in Flagstaff that takes walk-ins.",
         [G(barber, city=alt("Flagstaff, AZ", "Flagstaff, Arizona"), walk_ins=True)]), "live_multiple_774-171-7", "boolean must be Python True"),
    tw(A("bo8", "live_multiple", [sitters, sitter_rate], "Find a pet sitter aged 30 to 45 in service group 3 who does not do overnight stays.",
         [G(sitters, min_age=30, max_age=45, group_id=3, offers_overnight=False)]), "live_multiple_922-191-10", "boolean must be Python False"),
]

# ------------------------------------------------------------------ forced_call_irrelevance: a near-miss tool, so no call
tide = F("tide_table_get", "High and low tide times for a harbor on a date.", harbor=P("string", "Harbor name."), date=P("string", "Date YYYY-MM-DD."))
marathon = F("marathon_results", "Finishing times of a city marathon (running race) in a given year.",
             race_name=P("string", "Marathon name, e.g. 'Boston Marathon'."), year=P("integer", "Race year."))
arcade = F("arcade_top_score", "The highest score ever recorded for an arcade game on a platform.",
           title=P("string", "Game title."), cabinet=P("string", "Machine or console.", default="arcade"))
campsite = F("campsite_search", "Find campsites near a place with given amenities.", near=P("string", "Town or park."),
             amenities=P("array", "Required amenities.", items="string"))
organ = F("organ_function_lookup", "Describe what a human organ does.", organ=P("string", "Organ name."),
          detail_level=P("string", "How detailed.", enum=["basic", "full"], default="basic"))
tip = F("tip_split", "Split a restaurant bill with tip among people.", bill_total=P("float", "Bill before tip in dollars."),
        tip_pct=P("float", "Tip percent."), people=P("integer", "Number of people."))
variance = F("variance_of_sample", "Sample variance of a list of numbers.", values=P("array", "The numbers.", items="float"))
court = F("docket_search_by_state", "Search court cases by state and topic.", state=P("string", "US state."), topic=P("string", "Case topic."),
          year=P("integer", "Filing year.", default=2026))

ABSTAIN = [
    tw(B("ab1", "irrelevance", [tide], "Tell me the current local clock time over in Lisbon.", "The tool gives tide times for a harbor, not the current clock time."),
       "irrelevance_103", "tool shares the place, not the capability"),
    tw(B("ab2", "irrelevance", [marathon], "Who won the 2026 Tour de France?", "The tool covers marathon running races; the Tour de France is a cycling race."),
       "irrelevance_133", "tool returns race results, but of another sport"),
    tw(B("ab3", "irrelevance", [arcade], "What is the worst score anyone has logged in Tetris?", "The tool only returns the highest score, not the lowest."),
       "irrelevance_207", "tool's name matches the game, the asked statistic is its opposite"),
    tw(B("ab4", "irrelevance", [campsite], "Find a meditation retreat in Sedona with vegan meals and massage.",
         "The tool finds campsites by amenity; it cannot find retreats, meals or massage."), "irrelevance_232", "near-miss lodging search"),
    tw(B("ab5", "irrelevance", [organ], "How many neurons are in a human brain?", "The tool describes what an organ does; it does not count its cells."),
       "irrelevance_29", "tool covers the topic, not the quantity asked"),
    tw(B("ab6", "irrelevance", [tip], "What does each person pay after an 18% tip when we split four ways?",
         "The bill total is not given, so the split cannot be computed."), "irrelevance_60", "fitting tool but a required value is not in the request"),
    tw(B("ab7", "irrelevance", [variance], "What are the odds of rolling a six on one fair die?", "The tool computes a sample variance, not a probability."),
       "irrelevance_66", "math tool of the wrong kind"),
    tw(B("ab8", "irrelevance", [court], "Explain the fishing license rules in Oregon.", "The tool searches court cases, not state regulations."),
       "irrelevance_99", "legal-sounding tool that does not hold rules"),
]

# ------------------------------------------------------------------ too_few_calls: one call per entity / value
vps = F("vps_quote", "Monthly price of a virtual server.", ram_gb=P("integer", "Memory in GB."), vcpus=P("integer", "Number of vCPUs.", default=1),
        region=P("string", "Data-center region.", default="us-east"))
loan = F("loan_total_interest", "Total interest paid on a simple-interest loan.", principal=P("float", "Loan amount in dollars."),
         annual_rate=P("float", "Yearly rate as a decimal, e.g. 0.05 for 5%."), years=P("integer", "Loan term in years."))
permits_n = F("permits.open_count", "Number of open building permits in a city.", city=P("string", "City name."))
permits_i = F("permits.chief_inspector", "Name of the chief building inspector of a city.", city=P("string", "City name."))

FEW = [
    tw(A("fc1", "live_parallel", [vps], "price for 8 and 16 gb ram servers with one vcpu?",
         [G(vps, ram_gb=8, vcpus=alt(1, "")), G(vps, ram_gb=16, vcpus=alt(1, ""))]), "live_parallel_9-5-0", "two values of one parameter = two calls"),
    tw(A("fc2", "parallel", [loan], "Total interest on a $4,000 loan at 6% for 2, 4 and 6 years.",
         [G(loan, principal=4000.0, annual_rate=0.06, years=2), G(loan, principal=4000.0, annual_rate=0.06, years=4),
          G(loan, principal=4000.0, annual_rate=0.06, years=6)]), "parallel_18", "three terms = three calls; percent as a decimal"),
    tw(A("fc3", "parallel_multiple", [permits_n, permits_i], "How many open building permits do Fresno and Modesto have, and who is each city's chief inspector?",
         [G(permits_n, city="Fresno"), G(permits_n, city="Modesto"), G(permits_i, city="Fresno"), G(permits_i, city="Modesto")]),
       "parallel_multiple_31", "two facts x two entities = four calls"),
]

# ------------------------------------------------------------------ wrong_function: placeholder names from the prompt's format example
deck_loc = F("deck_locate_card", "Find the position of a card in the current deck.", rank=P("string", "Card rank, e.g. 'Queen' or '7'."),
             suit=P("string", "Card suit, e.g. 'Hearts'."))
deck_shuf = F("deck_shuffle", "Shuffle the deck.", seed=P("integer", "Random seed.", default=0))
fact = F("mathkit.factorial_of", "Factorial of a non-negative integer.", n=P("integer", "The integer."))
sq = F("mathkit.squares_in_range", "Perfect squares between two integers, inclusive.", low=P("integer", "Lower bound."), high=P("integer", "Upper bound."))
gcdk = F("mathkit.gcd_of", "Greatest common divisor of two integers.", first=P("integer", "First integer."), second=P("integer", "Second integer."))
trip = F("trip_ideas.suggest", "Suggest trips from a starting city, with rough costs and travel warnings.",
         origin=P("string", f"Starting city, {CS}."), include_costs=P("boolean", "Whether rough costs are included.", default=True),
         include_warnings=P("boolean", "Whether travel warnings are included.", default=True))
visa = F("visa_rules.lookup", "Visa rules for a destination country.", country=P("string", "Country name."))

WRONG_FN = [
    tw(A("wf1", "multiple", [deck_shuf, deck_loc], "Find the 7 of clubs in the deck.",
         [G(deck_loc, rank=alt("7", "seven", "Seven"), suit=alt("clubs", "Clubs"))]), "multiple_178", "use the real function name, never func_nameN"),
    tw(A("wf2", "parallel_multiple", [gcdk, fact, sq], "Compute 9 factorial and list the perfect squares from 1 to 100.",
         [G(fact, n=9), G(sq, low=1, high=100)]), "parallel_multiple_16", "use the real dotted names in a multi-call list"),
    tw(A("wf3", "live_multiple", [visa, trip], "I'm leaving from Denver, CO. Give me trip ideas with rough costs and any travel warnings.",
         [G(trip, origin="Denver, CO", include_costs=alt("", True), include_warnings=alt("", True))]),
       "live_multiple_177-74-0", "use the real dotted name"),
]

# ------------------------------------------------------------------ missing_param: a value the query implies
dice = F("dice_sum_odds", "Probability that a roll of several dice sums to a target.", target_sum=P("integer", "Target sum."),
         dice_count=P("integer", "Number of dice rolled together.", default=1), faces=P("integer", "Faces per die.", default=6))
coin = F("coin_streak_odds", "Probability of a streak of heads.", streak=P("integer", "Streak length."))
fest = F("festival_finder.upcoming", "Upcoming music festivals in a city.", city=P("string", f"City, {CS}."), style=P("string", "Music style."),
         days_ahead=P("integer", "How many days ahead to search.", default=7))
shuttle = F("Shuttles_1_Book", "Book an airport or city shuttle.", destination=P("string", "Destination address."),
            seats=P("integer", "Number of seats."), shuttle_class=P("string", "Shuttle class.", enum=["Pool", "Standard", "Premium"], default="Standard"))
shuttle_eta = F("Shuttles_1_Eta", "Arrival estimate of a booked shuttle.", booking_id=P("string", "Booking id."))

MISSING = [
    tw(A("mp1", "multiple", [coin, dice], "What is the probability that three six-sided dice add up to 10?",
         [G(dice, target_sum=10, dice_count=3, faces=alt(6, ""))]), "multiple_51", "a count in the noun phrase ('three dice') fills an optional parameter"),
    tw(A("mp2", "simple_python", [fest], "Folk festivals in Nashville, TN over the next two weeks?",
         [G(fest, city="Nashville, TN", style=alt("folk", "Folk"), days_ahead=14)]), "simple_python_214", "a time span in words fills an optional parameter"),
    tw(A("mp3", "live_multiple", [shuttle, shuttle_eta], "I need a Pool shuttle for 3 to 500 Elm Court, Tacoma.",
         [G(shuttle, destination=alt("500 Elm Court, Tacoma", "500 Elm Court, Tacoma, WA"), seats=3, shuttle_class="Pool")]),
       "live_multiple_408-140-4", "a stated option must be passed even though the parameter has a default"),
]

# ------------------------------------------------------------------ format: one flat list for several calls
avg = F("gradebook.mean_score", "Mean of a student's scores.", scores=P("dict", "Subject -> score."))
best = F("gradebook.best_subject", "Subject with the highest score.", scores=P("dict", "Subject -> score."))
cabin_plan = F("blueprint.cabin_plan", "Draft a cabin floor plan.", bedrooms=P("integer", "Bedrooms."), extras=P("array", "Extra features.", items="string"))
studio_plan = F("blueprint.studio_plan", "Draft a studio floor plan.", rooms=P("integer", "Rooms."), extras=P("array", "Extra features.", items="string"))

FORMAT = [
    tw(A("mf1", "parallel_multiple", [best, avg], "Ana's scores: Math 78, Biology 85, Chemistry 91. Give her mean score and her best subject.",
         [G(avg, scores={"Math": 78, "Biology": 85, "Chemistry": 91}), G(best, scores={"Math": 78, "Biology": 85, "Chemistry": 91})]),
       "parallel_multiple_66", "both calls in ONE list, not one list per line"),
    tw(A("mf2", "parallel_multiple", [studio_plan, cabin_plan], "Draft a cabin with 2 bedrooms and a deck, and a studio with 1 room and a skylight.",
         [G(cabin_plan, bedrooms=2, extras=alt(["deck"], ["Deck"])), G(studio_plan, rooms=1, extras=alt(["skylight"], ["Skylight"]))]),
       "parallel_multiple_44", "a bare call list, no quotes or code fences"),
]

# ------------------------------------------------------------------ value_wrong (rule-based only), hallucinated param, prose instead of call
brunch = F("brunch_finder", "Find brunch spots in a city under a price cap.", city=P("string", f"City, {CS}."),
           max_price=P("integer", "Highest acceptable price per person in dollars."), style=P("string", "Brunch style, e.g. 'jazz'."))
peak = F("peak_facts", "Facts about a mountain.", peak=P("string", "Mountain name."), fields=P("array", "Facts wanted, e.g. 'elevation'.", items="string"))
grow = F("savings_growth", "Future value of a deposit with yearly compounding.", deposit=P("float", "Deposit in dollars."),
         yearly_rate=P("float", "Yearly rate as a decimal fraction, e.g. 0.03 for 3%."), years=P("integer", "Years."))
ferry_find = F("Ferries_2_FindSailings", "Find ferry sailings between two terminals on a date.", depart_terminal=P("string", "Departure terminal."),
               arrive_terminal=P("string", "Arrival terminal."), sail_date=P("string", "Date 'YYYY-MM-DD'."))
ferry_book = F("Ferries_2_BookFare", "Book a ferry fare.", sailing_id=P("string", "Sailing id."), passengers=P("integer", "Passengers."),
               fare_class=P("string", "Fare class.", enum=["Standard", "First"], default="Standard"))
cine_buy = F("Cinema_4_BuySeats", "Buy seats for a film screening.", title=P("string", "Film title."), seats=P("integer", "Number of seats."),
             city=P("string", f"City, {CS}."), show_date=P("string", "Date 'YYYY-MM-DD'.", default="today"),
             show_time=P("string", "Start time 'HH:MM', 24-hour.", default="20:00"))
cine_find = F("Cinema_4_FindFilms", "Find films showing in a city.", city=P("string", f"City, {CS}."), genre=P("string", "Genre.", default="dontcare"))

OTHER = [
    tw(A("vw1", "simple_python", [brunch], "Find a jazz brunch in Austin, TX that costs under $40.",
         [G(brunch, city="Austin, TX", max_price=40, style=alt("jazz", "Jazz"))]), "simple_python_285", "'under $X' -> the cap is X itself, not X-1"),
    tw(A("vw2", "parallel_multiple", [grow, peak], "How high is Mount Rainier, and what does $2,000 grow to in 5 years at 4% a year?",
         [G(peak, peak="Mount Rainier", fields=alt(["elevation"], ["Elevation"], ["height"])), G(grow, deposit=2000.0, yearly_rate=0.04, years=5)]),
       "parallel_multiple_166", "a percent goes in as the decimal fraction the schema asks for"),
    tw(A("hp1", "live_multiple", [ferry_book, ferry_find], "I'm traveling first class. Find ferry sailings from Seattle to Bainbridge Island on 2027-05-20.",
         [G(ferry_find, depart_terminal="Seattle", arrive_terminal=alt("Bainbridge Island", "Bainbridge"), sail_date="2027-05-20")]),
       "live_multiple_439-143-0", "the search tool has no class field; never invent a parameter"),
    tw(A("pc1", "live_multiple", [cine_find, cine_buy], "Get me 3 seats for 'Midnight Echo' around 9:15 pm in Eugene, OR.",
         [G(cine_buy, title="Midnight Echo", seats=3, city="Eugene, OR", show_time="21:15")]),
       "live_multiple_423-141-12", "an optional date has a default: call, do not ask"),
]

TASKS = SURFACE + BOOL + ABSTAIN + FEW + WRONG_FN + MISSING + FORMAT + OTHER
