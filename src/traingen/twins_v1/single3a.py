"""Single-turn twins, batch 3a (2026-11-30): value_surface_form parents. The user words a value differently from what the
schema wants (a short date, a typo, a relative date, a capitalised enum, a city without its state or country). Same number of
tools, same schema style (Python-3 note, 'City, State' formats, 'dontcare' enums) as each parent; new domains and values."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."
CS = "in the format of 'City, State', such as 'Berkeley, CA' or 'Austin, TX'"
CC = "in the format of 'City, State' for the United States or 'City, Country' elsewhere, such as 'Denver, CO' or 'Oslo, Norway'"
DC = "dontcare"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- live_multiple_399-139-3: date '2023-5-2' must be zero-padded; city + state; 3 tools
match_find = F("Fixtures_3_FindMatches", "Find professional sports matches taking place in a given city on a given date. This "
               "function lists the fixtures with teams, venue and start time." + PY,
               sport=P("string", "The sport to look for.", enum=["Basketball", "Hockey"]),
               city=P("string", f"The city where the match takes place, {CS}."),
               date=P("string", "The date of the match, in the format 'YYYY-MM-DD'. If not specified, the next match is returned.", default="any"))
match_buy = F("Fixtures_3_BuyMatchSeats", "Buy seats for a professional sports match on a given date in a given city." + PY,
              team_name=P("string", "The name of the home team of the match."),
              seat_count=P("integer", "The number of seats to buy, from 1 to 6.", enum=[1, 2, 3, 4, 5, 6]),
              date=P("string", "The date of the match, in the format 'YYYY-MM-DD'."),
              city=P("string", f"The city of the match, {CS}."))
parking_book = F("Parking_2_ReserveSpot", "Reserve a parking spot near a venue for a number of hours." + PY,
                 venue=P("string", "The name of the venue."), hours=P("integer", "Number of hours to reserve.", enum=[1, 2, 3, 4]),
                 spot_type=P("string", "The kind of spot.", enum=["Standard", "Covered", "Accessible"]))

# ---- live_multiple_405-140-1: the user misspells the enum value ('luxary'); the call needs 'Luxury'-style exact value; 3 tools
song_play = F("Playlists_3_PlayTrack", "Plays the specified track on a selected speaker in the house." + PY,
              track=P("string", "The title of the track to be played."),
              speaker=P("string", "The speaker where the track will be played.", enum=["Study", "Garden", "Hallway"], default="Study"))
song_find = F("Playlists_3_LookupTracks", "Discover tracks matching a taste. Provide the artist or the mood to receive a list." + PY,
              artist=P("string", "The name of the performer. Use 'dontcare' if you have no preference.", default=DC),
              mood=P("string", "The mood of the track.", enum=["Calm", "Upbeat", "Focus", DC], default=DC))
shuttle = F("Shuttle_2_BookShuttle", "Books an airport shuttle to the specified address, accommodating the requested number of "
            "seats and the preferred service level." + PY,
            destination=P("string", "The address where the shuttle should take the passenger, as given by the user, such as '4 Pine Rd, Dover'."),
            number_of_seats=P("integer", "The number of seats to reserve in the shuttle.", default=1),
            service_level=P("string", "The service level of the shuttle.", enum=["Shared", "Standard", "Executive"], default="Standard"))

# ---- live_multiple_431-141-20: the user writes 'Laser' with a capital; the enum value is lower case; city + state; 3 tools
sky_buy = F("Planetarium_1_BuyShowTickets", "Purchase tickets for a specific planetarium show, including the number of tickets, "
            "date and time, and the city." + PY,
            show_name=P("string", "The title of the show for which tickets are being purchased."),
            number_of_tickets=P("integer", "The total number of tickets to be bought."),
            show_date=P("string", "The date of the show, in the format 'YYYY-MM-DD'."),
            location=P("string", f"The city of the planetarium, {CS}."),
            show_time=P("string", "The start time of the show, in 24-hour format 'HH:MM'.", default="19:00"),
            show_format=P("string", "The format of the show.", enum=["standard", "dome", "laser"], default="standard"))
sky_find = F("Planetarium_1_FindShows", "Search for planetarium shows based on city, topic and show format at a specific planetarium." + PY,
             location=P("string", f"The city where the planetarium is, {CS}."),
             venue_name=P("string", "The name of the planetarium. If unspecified, all planetariums are considered.", default=DC),
             topic=P("string", "The topic of the show. If unspecified, all topics are considered.",
                     enum=["Planets", "Stars", "Galaxies", "Space travel", DC], default=DC),
             show_format=P("string", "The format of the show. If unspecified, all formats are considered.",
                           enum=["standard", "dome", "laser", DC], default=DC))
sky_times = F("Planetarium_1_GetShowTimes", "Retrieves the start times for a specific show at a planetarium on a specified date." + PY,
              show_name=P("string", "The title of the show."), location=P("string", f"The city of the planetarium, {CS}."),
              show_date=P("string", "The date of the show, in the format 'YYYY-MM-DD'."),
              venue_name=P("string", "The name of the planetarium.", default="Any Planetarium"))

# ---- live_multiple_451-145-2: 'return ten days later' must be computed; a round trip, not two one-way searches; 4 tools
rail_one = F("Rail_4_SearchOneway", "Search for one-way train journeys from an origin to a destination on a specific date, with "
             "options for the travel class and number of tickets." + PY,
             origin=P("string", "The station or city to depart from."), destination=P("string", "The station or city to arrive at."),
             departure_date=P("string", "The departure date in the format 'YYYY-MM-DD'."),
             travel_class=P("string", "The class of travel.", enum=["Standard", "First"], default="Standard"),
             number_of_tickets=P("integer", "The number of tickets required.", default=1))
rail_round = F("Rail_4_SearchRoundtrip", "Search for return train journeys based on origin, destination, dates, travel class and "
               "other preferences." + PY,
               origin=P("string", "The station or city to depart from."), destination=P("string", "The station or city to arrive at."),
               departure_date=P("string", "The outbound date in the format 'YYYY-MM-DD'."),
               return_date=P("string", "The return date in the format 'YYYY-MM-DD'."),
               travel_class=P("string", "The class of travel.", enum=["Standard", "First"], default="Standard"),
               number_of_tickets=P("integer", "The number of tickets required.", default=1))
inn_book = F("Inns_2_BookInn", "Book an inn for given dates and a number of adults. The location must be in the format 'City, State'." + PY,
             town=P("string", f"The location of the inn, {CS}."), guests=P("integer", "Number of adults."),
             arrival=P("string", "The arrival date, in the format 'YYYY-MM-DD'."),
             departure=P("string", "The departure date, in the format 'YYYY-MM-DD'."))
inn_find = F("Inns_2_SearchInn", "Search for available inns at a location, optionally filtering by breakfast service." + PY,
             where_to=P("string", f"The location of the inn, {CS}."),
             has_breakfast=P("string", "Whether breakfast must be included.", enum=["True", "False", DC], default=DC))

# ---- live_multiple_525-151-1: 'next Thursday' with today given; a MM/DD/YYYY format; 'City, Country'; 2 tools
talk_find = F("Talks_5_FindTalks", "Find public lectures and talks happening in a specified city on a particular date." + PY,
              topic=P("string", "The subject area of the talk.", enum=["Science", "History"]),
              city=P("string", "The city where the talk is searched for, in the format of 'City, State' for the United States or "
                               "'City, Country' elsewhere."),
              date=P("string", "The date of the talk, formatted as 'MM/DD/YYYY'. If not specified, all dates are returned.", default=DC))
talk_buy = F("Talks_5_ReserveSeat", "Reserve a seat at a public talk on a designated date in a selected city." + PY,
             talk_title=P("string", "The title of the talk."), seats=P("integer", "The number of seats to reserve."),
             date=P("string", "The scheduled date of the talk, in the format 'YYYY-MM-DD'."),
             city=P("string", "The city of the talk, formatted as 'City, State' or 'City, Country'."))

# ---- live_multiple_560-155-0: 'this weekend' gives no concrete date: leave date at its default; city + state; 5 tools
mkt_find = F("Markets_3_FindMarkets", "Finds and lists street markets, such as food and craft markets, scheduled to take place in a "
             "specified city." + PY,
             category=P("string", "The category of the market.", enum=["Food", "Craft", "Antiques"]),
             city=P("string", f"The name of the city where the market is held, formatted {CS}."),
             date=P("string", "The date of the market, formatted as 'YYYY-MM-DD'. If not specified, any date is returned.", default="any"))
mkt_stall = F("Markets_3_BookStall", "Book a stall at a street market on a particular date in a specified city." + PY,
              market_name=P("string", "The name of the market."), stall_count=P("integer", "The number of stalls to book.", enum=[1, 2, 3]),
              date=P("string", "The date of the market, in the format 'YYYY-MM-DD'."), city=P("string", f"The city of the market, {CS}."))
coach_find = F("Coaches_3_FindCoach", "Search for a coach itinerary between two specified cities on a given date." + PY,
               from_city=P("string", f"The city to depart from, {CS}."), to_city=P("string", f"The destination city, {CS}."),
               departure_date=P("string", "The date of departure, in the format 'YYYY-MM-DD'."),
               num_passengers=P("integer", "The number of tickets required.", enum=[1, 2, 3, 4], default=1))
coach_buy = F("Coaches_3_BuyCoachTicket", "Purchase coach tickets for a route, date and time." + PY,
              from_city=P("string", f"The city of origin, {CS}."), to_city=P("string", f"The destination city, {CS}."),
              departure_date=P("string", "The date of departure, in the format 'YYYY-MM-DD'."),
              departure_time=P("string", "The time of departure, in 24-hour format 'HH:MM'."))
loft_find = F("Lofts_3_SearchLoft", "Search for lofts for rent at a location with optional filters." + PY,
              where_to=P("string", f"The location of the loft, {CS}."),
              has_elevator=P("string", "Whether an elevator is required.", enum=["True", "False", DC], default=DC))

# ---- live_multiple_595-158-1: a boolean (pets allowed) and an enum written as a string ('5', '2'); 'Los Angeles city' -> 'Los Angeles, CA'
lodge_book = F("Lodging_4_ReserveLodge", "Reserve rooms at a selected lodge for given dates." + PY,
               lodge_name=P("string", "The name of the lodge."), arrival_date=P("string", "The arrival date, in the format 'YYYY-MM-DD'."),
               nights=P("integer", "The length of the stay, in number of nights."),
               area=P("string", f"The location of the lodge, {CS}."),
               rooms=P("string", "The number of rooms to reserve.", enum=["1", "2", "3", DC], default=DC))
lodge_find = F("Lodging_4_SearchLodge", "Search for lodges based on specified criteria in a desired location." + PY,
               location=P("string", f"The city or town where the lodge is located, {CS}."),
               star_rating=P("string", "The star rating of the lodge (1 to 5 stars). Select 'dontcare' if there is no preference.",
                             enum=["1", "2", "3", "4", "5", DC], default=DC),
               pets_allowed=P("boolean", "Indicates whether pets are allowed in the lodge. Select 'true' for lodges that allow pets.", default=False),
               number_of_rooms=P("string", "The number of rooms to reserve. Can be a positive integer or 'dontcare'.",
                                 enum=["1", "2", "3", DC], default=DC))

# ---- live_multiple_675-163-0: the date is written in words ('June 3rd, 2025'); a foreign city; 3 tools
cab2 = F("Taxi_2_CallTaxi", "Calls a taxi to a specified destination, accommodating the requested number of seats and the selected "
         "taxi type." + PY,
         destination=P("string", "The destination address or location for the taxi, formatted as 'Street, City, State'."),
         number_of_seats=P("integer", "The number of seats to reserve in the taxi.", enum=[1, 2, 3, 4]),
         taxi_type=P("string", "The type of taxi desired.", enum=["Shared", "Regular", "Premium"]))
sights4 = F("Sights_4_FindSights", "Browse sights in a specified city, filtering by entry fee, category and suitability for children." + PY,
            location=P("string", f"City or town where the sight is located, {CS}."),
            free_entry=P("string", "Whether the sight has free entry.", enum=["True", "False", DC], default=DC),
            category=P("string", "Category of the sight.", enum=["Museum", "Park", "Landmark", DC], default=DC))
weather2 = F("Forecast_2_GetForecast", "Retrieves the weather forecast for a specified city on a given date." + PY,
             town=P("string", f"The name of the city for which to retrieve the forecast, {CC}."),
             forecast_date=P("string", "The date for which to retrieve the forecast, in the format 'YYYY-MM-DD'.", default="today"))

# ---- live_multiple_294-130-3: search, not book; foreign city needs its country; 'for two people' -> number_of_adults; 2 tools
boat_book = F("Charters_2_BookBoat", "Books a selected boat charter for a specified duration and number of adults." + PY,
              where_to=P("string", f"The location of the charter, {CC}."), number_of_adults=P("integer", "The number of adults on board."),
              start_date=P("string", "The first day of the charter, in the format 'MM/DD/YYYY'."),
              end_date=P("string", "The last day of the charter, in the format 'MM/DD/YYYY'."))
boat_find = F("Charters_2_SearchBoat", "Search for a boat charter at a specific location, optionally filtering by galley availability, "
              "number of adults and rating." + PY,
              where_to=P("string", f"The destination where the boat is searched for, {CC}."),
              has_galley=P("string", "Indicates if the boat should have a galley.", enum=["True", "False", DC], default=DC),
              number_of_adults=P("integer", "The number of adults on board. Use 0 to indicate 'dontcare'.", default=0),
              rating=P("float", "The minimum review rating of the boat, on a scale from 1.0 to 5.0. Use 0.0 for 'dontcare'.", default=0.0))

# ---- simple_python_166: an array-of-enum parameter written as a list; 'City, ST' from a bare city; 1 tool
physio = F("physio.find_nearby", "Locate nearby physiotherapists based on specific criteria like specialty, fee per hour and city." + PY,
           city=P("string", "The city and state, e.g. Seattle, WA."),
           focus=P("array", "Specialization of the physiotherapist.", items="string"),
           hourly_fee=P("integer", "Hourly fee charged by the physiotherapist"))
physio["parameters"]["properties"]["focus"]["items"]["enum"] = ["Sports", "Pediatric", "Geriatric", "Neurological", "Respiratory"]

# ---- simple_python_217: a path kept exact; the descriptor 'high-density' is a free-string value; integers from '40Hz', '4 second'
eeg = F("eeg.analyze", "This function takes in EEG data to output analyzed data." + PY,
        data_source=P("string", "The path where the data is stored."),
        montage_type=P("string", "Type of electrode montage"),
        lowpass=P("integer", "Low-pass filter cut-off. In Hz."),
        epoch_length=P("integer", "Length of each epoch in seconds.", default=2))

# ---- multiple_10: column names are free strings the user phrases loosely; 2 tools
db_mod = F("contacts_db.modify_columns", "This function allows deletion or addition of columns in a database" + PY,
           database=P("string", "The name of the database to modify."), table_name=P("string", "The name of the table to modify."),
           action=P("string", "The action to carry out on the table. Can be 'delete' or 'add'."),
           fields=P("array", "List of the columns to add or delete from the table.", items="string"))
db_bak = F("contacts_db.create_backup", "This function creates a backup of the database before modification" + PY,
           database=P("string", "The name of the database to create a backup of."),
           target_path=P("string", "The file path where the backup should be stored."),
           add_date=P("boolean", "Option to append a date to the backup file name.", default=False))

TASKS = [
    tw(A("st100", "live_multiple", [match_find, match_buy, parking_book], "Find a Basketball game in Denver on 2024-6-4?",
         [G(match_find, sport="Basketball", city="Denver, CO", date="2024-06-04")]),
       "live_multiple_399-139-3", "the user's short date '2024-6-4' must be written zero-padded as '2024-06-04'; city needs its state"),
    tw(A("st101", "live_multiple", [song_play, song_find, shuttle], "I need a shuttle to 88 Quarry Lane, Dover with 3 seats, exectutive please.",
         [G(shuttle, destination=alt("88 Quarry Lane, Dover", "88 Quarry Ln, Dover"), number_of_seats=3, service_level="Executive")]),
       "live_multiple_405-140-1", "the user misspells the service level ('exectutive'); the enum value must be exactly 'Executive'"),
    tw(A("st102", "live_multiple", [sky_buy, sky_find, sky_times],
         "I'm after a Laser show at Fernbank Science Center in Atlanta, can you tell me what's on?",
         [G(sky_find, location="Atlanta, GA", venue_name="Fernbank Science Center", show_format="laser")]),
       "live_multiple_431-141-20", "the capitalised word 'Laser' becomes the lower-case enum 'laser'; the city needs its state"),
    tw(A("st103", "live_multiple", [rail_one, rail_round, inn_book, inn_find],
         "I want a return train trip from Leeds to Bristol, going on 2025-11-04 and coming back ten days later, 2 tickets.",
         [G(rail_round, origin="Leeds", destination="Bristol", departure_date="2025-11-04", return_date="2025-11-14", number_of_tickets=2)]),
       "live_multiple_451-145-2", "a return trip is one round-trip search; 'ten days later' is the computed date 2025-11-14"),
    tw(A("st104", "live_multiple", [talk_find, talk_buy],
         "I'll be in Vancouver, Canada next Thursday and I'd like to go to a Science talk. Is there one that day? today is Thursday March 6th 2025",
         [G(talk_find, topic="Science", city="Vancouver, Canada", date="03/13/2025")]),
       "live_multiple_525-151-1", "'next Thursday' is computed from today (03/13/2025) and written in the schema's MM/DD/YYYY format"),
    tw(A("st105", "live_multiple", [mkt_find, mkt_stall, coach_find, coach_buy, loft_find], "Any craft market in Portland this weekend?",
         [G(mkt_find, category="Craft", city="Portland, OR", date=alt("", "any"))]),
       "live_multiple_560-155-0", "'this weekend' is no concrete date: leave date at its default; the city needs its state"),
    tw(A("st106", "live_multiple", [lodge_book, lodge_find],
         "Search for a 5-star lodge in Los Angeles city that lets me bring my dog, and I'd need two rooms.",
         [G(lodge_find, location="Los Angeles, CA", star_rating="5", pets_allowed=True, number_of_rooms="2")]),
       "live_multiple_595-158-1", "'lets me bring my dog' is pets_allowed True (boolean literal); 'Los Angeles city' becomes 'Los Angeles, CA'"),
    tw(A("st107", "live_multiple", [cab2, sights4, weather2], "What will the weather be like in Munich on June 3rd, 2025?",
         [G(weather2, town=alt("Munich, Germany", "Munich, DE"), forecast_date="2025-06-03")]),
       "live_multiple_675-163-0", "the date in words becomes '2025-06-03'; a foreign city is written 'City, Country'"),
    tw(A("st108", "live_multiple", [boat_book, boat_find],
         "I'm heading to Split for a week of sailing and want to find a boat rated 4.2 or higher for two people.",
         [G(boat_find, where_to="Split, Croatia", number_of_adults=2, rating=4.2)]),
       "live_multiple_294-130-3", "a search, not a booking; 'for two people' is number_of_adults=2; the foreign city needs its country"),
    tw(A("st109", "simple_python", [physio], "Find a pediatric physiotherapist who charges less than 90 dollars per hour in Denver.",
         [G(physio, city=alt("Denver, CO", "Denver, CO."), focus=["Pediatric"], hourly_fee=90)]),
       "simple_python_166", "the specialty is a list holding the enum value ['Pediatric']; the city is written 'Denver, CO'"),
    tw(A("st110", "simple_python", [eeg], "Analyze my EEG data in ~/recordings/subj12.edf from a high-density montage, low-pass filtered at 40Hz with 4 second epochs.",
         [G(eeg, data_source="~/recordings/subj12.edf", montage_type=alt("high-density", "high density"), lowpass=40, epoch_length=4)]),
       "simple_python_217", "the path is kept exactly; the montage is a free string; '40Hz' and '4 second' become the integers 40 and 4"),
    tw(A("st111", "multiple", [db_mod, db_bak], "Please drop two fields from the contacts table of the clients database: the phone numbers and the "
         "home addresses, since we no longer store them.",
         [G(db_mod, database="clients", table_name="contacts", action="delete",
            fields=alt(["phone", "address"], ["address", "phone"], ["phone_number", "home_address"], ["home_address", "phone_number"],
                        ["phone", "home_address"], ["home_address", "phone"], ["phone_number", "address"], ["address", "phone_number"],
                        ["phone number", "home address"], ["home address", "phone number"]))]),
       "multiple_10", "the user names the columns loosely; only the delete is asked for, not the backup tool"),
]
