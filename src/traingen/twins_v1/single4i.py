"""Single-turn twins, batch 4i (2026-11-30): date_year_slip, hallucinated_param and missing_param parents. A date without a
year (the schema says which year), 'on business' that is a purpose and not a fare class, a required value hidden in the wording
('use my credit card', 'pay back'), large live-style provider-search schemas with id enums and day-long availability windows,
and dict-bodied appliance commands with a required key. Same tool counts and schema styles as the parents."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."
DC = "dontcare"
CC = "in the format of 'City, State' or 'City, Country', such as 'Denver, CO' or 'Toronto, Canada'"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- live_multiple_403-139-7: a date without a year; the schema says which season year applies; 3 tools
fx_find = F("Fixtures_2_FindMatches", "Find sports matches, such as football and basketball games, played in a specified city on a given "
            "date." + PY,
            sport=P("string", "The sport of the match to find.", enum=["Football", "Basketball"]),
            city=P("string", f"The city where the match is played, {CC}."),
            match_date=P("string", "The date of the match, in the format 'YYYY-MM-DD'. Only the 2026 season is listed, so a date given "
                                   "without a year is in 2026. If not specified, today is used.", default="today"))
fx_buy = F("Fixtures_2_BuyMatchSeats", "Purchase seats for a specific match on a chosen date in a specified city." + PY,
           match_name=P("string", "The official name of the match, such as the two team names."),
           number_of_seats=P("integer", "The number of seats to reserve, from 1 to 9.", enum=[1, 2, 3, 4, 5, 6, 7, 8, 9]),
           match_date=P("string", "The date of the match, in the format 'YYYY-MM-DD'."),
           city=P("string", "The city where the match is played, in the format 'City, State'."))
fx_park = F("Parking_1_ReserveSpot", "Reserve a parking spot near a venue for a number of hours." + PY,
            venue=P("string", "The exact name of the venue."), hours=P("integer", "How many hours to reserve.", enum=[1, 2, 3, 4]),
            spot_type=P("string", "The kind of spot.", enum=["Standard", "Covered", "Accessible"]))

# ---- live_multiple_465-145-16: 'the 3rd of August' with a one-way request; the date schema says only 2026 sailings are listed; 5 tools
fy_one = F("Ferries_3_SearchOneway", "Search for one-way ferry sailings from a departure port to an arrival port on a specific date, with "
           "options for cabin class and preferred operator." + PY,
           origin_port=P("string", "The name or the code of the port to depart from."),
           destination_port=P("string", "The name or the code of the port to arrive at."),
           sailing_date=P("string", "The date of the sailing in the format of 'YYYY-MM-DD'. Sailings are only published for 2026."),
           cabin=P("string", "The cabin class for the crossing.", enum=["Standard", "Deluxe", "Suite"], default="Standard"),
           passengers=P("integer", "The number of passengers travelling.", default=1),
           operator=P("string", "Preferred ferry operator. Use 'dontcare' for no preference.",
                      enum=["Adria Lines", "BlueWave", "Nordic Ferries", "Aegean Express", "Celtic Crossing", "Tyrrhenian Sea Co", DC], default=DC))
fy_ret = F("Ferries_3_SearchReturn", "Search for return ferry sailings based on origin, destination, dates, cabin class and other "
           "preferences." + PY,
           origin_port=P("string", "The name or the code of the port to depart from, such as 'Split'."),
           destination_port=P("string", "The name or the code of the port to arrive at, such as 'Hvar'."),
           out_date=P("string", "The outbound date in the format 'YYYY-MM-DD'.", default=""),
           back_date=P("string", "The return date in the format 'YYYY-MM-DD'.", default=""),
           cabin=P("string", "The cabin class for the crossing.", enum=["Standard", "Deluxe", "Suite"], default="Standard"),
           passengers=P("integer", "The number of passengers travelling.", default=1),
           operator=P("string", "Preferred ferry operator. Use 'dontcare' for no preference.",
                      enum=["Adria Lines", "BlueWave", "Nordic Ferries", "Aegean Express", "Celtic Crossing", "Tyrrhenian Sea Co", DC], default=DC))
fy_book = F("Cottages_5_BookCottage", "Book the selected cottage for the given dates and number of guests." + PY,
            where_to=P("string", "The location of the cottage in the format of 'City, State', such as 'Bend, OR'."),
            guests=P("integer", "The number of guests included in the booking."),
            check_in=P("string", "The first night of the stay, in the format 'YYYY-MM-DD'."),
            check_out=P("string", "The day of departure, in the format 'YYYY-MM-DD'."))
fy_find = F("Cottages_5_SearchCottage", "Search for available cottages at a specified location, optionally filtering by sauna and by the "
            "number of guests. Results can be filtered by rating." + PY,
            where_to=P("string", "The location of the cottage to search for, in the format of 'City, State' or 'City, Country'."),
            has_sauna=P("string", "Indicates if the cottage must have a sauna.", enum=["True", "False", DC], default=DC),
            guests=P("integer", "The number of guests the cottage needs to sleep.", default=1),
            rating=P("string", "The minimum review rating (1-5 stars). Use 'dontcare' for no preference.", enum=["1", "2", "3", "4", "5", DC], default=DC))
fy_trip = F("Excursions_1_FindActivities", "Retrieves a list of excursions in a specified town, filtered by entry fee, category and "
            "suitability for children." + PY,
            town=P("string", f"The town where excursions are searched for, {CC}."),
            no_fee=P("string", "Whether only free excursions should be listed.", enum=["True", "False", DC], default=DC),
            kind=P("string", "The category of the excursion.", enum=["Boat Tour", "Hiking", "Museum", "Wine Tasting", "Diving", DC], default=DC),
            for_children=P("string", "Whether the excursion suits children.", enum=["True", "False", DC], default=DC))

# ---- live_multiple_439-143-0: 'travelling for work on business' is the purpose, not a fare class; 5 tools
bus_find = F("Buses_1_FindBuses", "Finds available coach options for a specified route on a given date, allowing the user to select a "
             "preferred fare class." + PY,
             depart_from=P("string", "The city where the coach journey starts. Eg: 'Eugene, OR'. State names must be abbreviated."),
             arrive_at=P("string", "The destination city for the coach journey. Eg: 'Boise, ID'. State names must be abbreviated."),
             travel_date=P("string", "The date of the coach journey, in the format of 'YYYY-MM-DD'."),
             fare_class=P("string", "The fare class of the ticket.", enum=["Economy", "Comfort", "Sleeper"], default="Economy"),
             adults=P("integer", "The number of adults to reserve seats for.", default=1))
bus_book = F("Buses_1_BookBuses", "Reserve seats for a coach journey with the journey details, the number of passengers and the fare "
             "class." + PY,
             depart_from=P("string", "The departure city, in the format of 'City, State', such as 'Reno, NV'."),
             arrive_at=P("string", "The arrival city, in the format of 'City, State', such as 'Denver, CO'."),
             travel_date=P("string", "The date of the journey in the format 'YYYY-MM-DD', such as '2026-04-15'."),
             departure_time=P("string", "The departure time in 24-hour format 'HH:MM', such as '14:30'."),
             adults=P("integer", "The number of adults. Must be between 1 and 5."),
             extra_luggage=P("boolean", "Whether to add an extra luggage allowance for an additional fee."),
             fare_class=P("string", "The fare class of the ticket.", enum=["Economy", "Comfort", "Sleeper"], default="Economy"))
gig_find = F("Gigs_2_FindGigs", "Find live gigs, including concerts and stand-up nights, in a specified city on a given date." + PY,
             gig_type=P("string", "The type of gig to search for.", enum=["Music", "Comedy"]),
             city=P("string", "The city in which to search, formatted as 'City, State' (e.g., 'Austin, TX')."),
             date=P("string", "The date of the gig, formatted as 'MM/DD/YYYY'. If not specified, all upcoming gigs are searched.", default="current date"))
gig_buy = F("Gigs_2_BuyGigTickets", "Purchase tickets for a specified gig on a certain date in a selected city." + PY,
            gig_name=P("string", "The name of the act for which tickets are being purchased."),
            number_of_tickets=P("integer", "The quantity of tickets to reserve."),
            date=P("string", "The scheduled date of the gig, in the format 'MM/DD/YYYY'."),
            city=P("string", "The city where the gig is held, in the format 'City, State'."))
msg_loc = F("Messaging_3_SendPin", "Send the user's current map pin to a contact from their address book." + PY,
            pin=P("string", "The current position of the user, in the format of 'Latitude, Longitude' (e.g., '45.52, -122.68')."),
            contact_name=P("string", "The full name of the contact to receive the pin."))

# ---- live_multiple_408-140-4: 'a Shared ride for 2' -> ride type 'Shared' enum and seats; the pickup address is the whole string; 3 tools
pod_play = F("Podcasts_1_PlayEpisode", "Plays the specified podcast episode on a selected speaker." + PY,
             episode=P("string", "The title of the episode to be played."),
             show=P("string", "The name of the show. If not specified, any show is acceptable.", default="dontcare"),
             speaker=P("string", "The speaker where the episode will be played.", enum=["Bedroom", "Study", "Garage"], default="Bedroom"))
pod_find = F("Podcasts_1_LookupShows", "Discover shows matching your taste. Provide the topic, the host or the year to receive a list of "
             "shows." + PY,
             topic=P("string", "The main topic of the show. Use 'dontcare' if you have no preference.", default="dontcare"),
             host=P("string", "The name of the host. Use 'dontcare' if you have no preference.", default="dontcare"),
             year=P("string", "The year of the first episode, as 'YYYY'.", enum=["2018", "2019", "2020", "2021", "2022", "2023", DC], default=DC))
shuttle = F("Shuttles_2_BookShuttle", "Books an airport shuttle that picks the passenger up at the given address, for the requested number "
            "of passengers and the preferred shuttle type." + PY,
            pickup_address=P("string", "The address or place where the shuttle picks the passenger up, formatted as 'Street, City'. Must "
                                       "follow this exact kind of format: '14 Rua Augusta, Lisbon'."),
            passengers=P("integer", "The number of passengers to reserve a seat for.", default=1),
            shuttle_type=P("string", "The type of shuttle preferred by the passenger.", enum=["Shared", "Private", "Van"], default="Private"))

# ---- live_multiple_902-185-12: 'pay back' means MakePayment, and 'use my credit card' is the required payment_method; 4 tools
w_req = F("Wallet_1_RequestMoney", "This function initiates a money request to a specified person for a certain amount. It allows "
          "hiding the transaction from the public feed." + PY,
          receiver=P("string", "The name or identifier of the contact the request is sent to."),
          amount=P("float", "The money to be requested, in dollars."),
          hide_from_feed=P("boolean", "Whether the transaction should be hidden from public feeds. When true, it is private.", default=False))
w_send = F("Wallet_1_SendMoney", "Initiate a transfer that sends a specified amount of money to a friend or contact from a chosen "
           "funding source." + PY,
           source=P("string", "The funding source to use for the transfer, such as the app wallet or a linked bank card.",
                    enum=["wallet balance", "debit card", "credit card"]),
           amount=P("float", "The money to send, in the currency used by the platform."),
           receiver=P("string", "The identifier of the contact to receive the money. This could be a username, phone number or email."),
           hide_from_feed=P("boolean", "A flag saying whether the transfer should be hidden from public feeds.", default=False))
tbl_res = F("Tables_2_ReserveTable", "Make a table reservation at a restaurant with the restaurant name, location, time, seats and date." + PY,
            restaurant_name=P("string", "The name of the restaurant."),
            location=P("string", "The location of the restaurant, in the format of 'City, State', such as 'Salem, OR'."),
            time=P("string", "The time of the reservation, in 24-hour format 'HH:MM'."),
            seats=P("integer", "The number of seats.", enum=[1, 2, 3, 4, 5, 6], default=2),
            date=P("string", "The date of the reservation, in the format 'YYYY-MM-DD'.", default="today"))
tbl_find = F("Tables_2_FindRestaurants", "Find restaurants based on location, cuisine category and other optional preferences." + PY,
             category=P("string", "The cuisine type.", enum=["Mexican", "Thai", "Seafood", "Italian", "Indian", "Greek", "Japanese", "Vegetarian"]),
             location=P("string", "The city and state, in the format of 'City, State', such as 'Salem, OR'."),
             price_range=P("string", "The expected price range.", enum=["cheap", "moderate", "pricey", "ultra high-end"], default="moderate"),
             has_outdoor_seating=P("boolean", "Whether the restaurant has outdoor seating.", default=False))


# ---- live_multiple_918 / 921 / 929 / (916 / 923 / 934 in single4j): live-style provider search with id enums, 17 optional params
def prov(fname, noun, region_ids, svc_ids, svc_text, flags):
    def b(d, k): return P("boolean", d, default=False)
    props = dict(
        rating_min=P("float", f"The minimum average review rating of the {noun} on a scale of 1 to 5 stars. Use 0 for no filter.", default=0.0),
        region_id=P("integer", "ID of the region where the " + noun + " works (0 for any region): 1 for Lisbon, 2 for Porto, 3 for Setubal, 4 for Faro, 5 for Braga.",
                    enum=[0] + region_ids, default=0),
        district=P("string", f"The name of the district where the {noun} works, or an empty string if not specified.", default=""),
        neighbourhood=P("string", f"The name of the neighbourhood where the {noun} works, or an empty string if not specified.", default=""),
        available_from=P("string", f"The start of the availability period of the {noun} in the format 'YYYY-MM-DD HH:mm:ss', or an empty string if not specified.", default=""),
        available_to=P("string", f"The end of the availability period of the {noun} in the format 'YYYY-MM-DD HH:mm:ss', or an empty string if not specified.", default=""),
        min_age=P("integer", f"The minimum age of the {noun}, or 0 if no preference.", default=0),
        max_age=P("integer", f"The maximum age of the {noun}, or 0 if no preference.", default=0),
        has_complaints=b(f"Whether the {noun} has a record of complaints (false for no record, true for having a record).", 0),
        has_late_arrival=b(f"Whether the {noun} has a record of late arrivals (false for no record, true for having a record).", 0),
        is_top_rated=b(f"Whether the {noun} has a top-rated badge (false for no badge, true for having the badge).", 0),
        is_bundle=b("Whether the job is a bundled offer (false for single jobs, true for a bundle).", 0),
        is_recurring=b("Whether the job is recurring (false for one-off jobs, true for recurring ones).", 0),
        service_id=P("integer", f"ID of the service offered by the {noun} (0 for any service): {svc_text}.", enum=[0] + svc_ids, default=0),
        group_id=P("integer", f"ID of the group the {noun} belongs to: 1 for Group A, 2 for Group B, 3 for Group C.", enum=[0, 1, 2, 3], default=0),
        jobs_done=P("integer", f"The number of jobs the {noun} has completed, or 0 if not applicable.", default=0))
    for fl, d in flags: props[fl] = b(d, 0)
    return F(fname, f"Find {noun}s based on various criteria such as rating, location, availability and the services they offer. " + PY.strip(), **props)


SVC_IDS = [1, 2, 3, 13, 39, 15, 35, 24]
REG_IDS = [1, 2, 3, 4, 5]
PET_FIND = prov("find_pet_sitters", "pet sitter", REG_IDS, SVC_IDS,
                "1 for house sitting, 2 for dog walking, 3 for grooming, 13 for overnight boarding, 39 for puppy training, 15 for cat sitting, 35 for pet taxi, 24 for medication visits",
                [("accepts_large_dogs", "Whether the pet sitter accepts large dogs (false for no, true for yes)."),
                 ("accepts_cats", "Whether the pet sitter accepts cats (false for no, true for yes)."),
                 ("offers_overnight", "Whether the pet sitter offers overnight stays (false for no, true for yes).")])
PET_VIEW = F("view_pet_sitter_profile", "Retrieve and display the profile details of a specific pet sitter by their unique identifier." + PY,
             sitter_id=P("integer", "The unique identifier of a pet sitter."))
TUT_FIND = prov("find_tutors", "tutor", REG_IDS, SVC_IDS,
                "1 for mathematics, 2 for physics, 3 for chemistry, 13 for biology, 39 for piano, 15 for English, 35 for coding, 24 for history",
                [("teaches_online", "Whether the tutor teaches online (false for no, true for yes)."),
                 ("teaches_at_home", "Whether the tutor visits the student's home (false for no, true for yes)."),
                 ("has_exam_prep", "Whether the tutor offers exam preparation (false for no, true for yes).")])
TUT_VIEW = F("view_tutor_profile", "Retrieve and display the profile details of a specific tutor by their unique identifier." + PY,
             tutor_id=P("integer", "The unique identifier of a tutor."))
PRO_FIND = prov("find_repair_pros", "repair professional", REG_IDS, SVC_IDS,
                "1 for plumbing, 2 for electrical wiring, 3 for painting, 13 for locksmith work, 39 for roofing, 15 for tiling, 35 for carpentry, 24 for appliance repair",
                [("has_own_tools", "Whether the professional brings their own tools (false for no, true for yes)."),
                 ("works_weekends", "Whether the professional works at weekends (false for no, true for yes)."),
                 ("offers_emergency", "Whether the professional takes emergency calls (false for no, true for yes).")])
PRO_VIEW = F("view_repair_pro_profile", "Retrieve and display the profile details of a specific repair professional by their unique "
             "identifier." + PY, pro_id=P("integer", "The unique identifier of a repair professional."))

# ---- live_simple_42-17-2: a request in another language for a body dict with required keys; 1 tool
dehum = F("HomeAir_Control", "Send a command to control a smart dehumidifier, such as setting its operation mode, fan level or target "
          "humidity." + PY,
          body=P("dict", "Control parameters of the dehumidifier. Keys: 'mode' (string: 'DEHUMIDIFY', 'LAUNDRY' or 'SILENT'), 'fanLevel' "
                         "(string: 'LOW', 'MID' or 'HIGH'), 'targetHumidity' (integer percent, 30 to 70), 'powerState' (string: 'POWER_ON' "
                         "or 'POWER_OFF'), 'tankAlert' (boolean, default false), 'childLock' (boolean, default false). The keys 'mode' and "
                         "'targetHumidity' are required."))

# ---- live_simple_45-18-1: 'turn on' means powerState POWER_ON; mode, temperature and an ionizer enum START; 1 tool
heater = F("HomeHeat_Control", "Send a command to control a smart heater, such as setting the heating mode, the temperature or the "
           "ionizer." + PY,
           body=P("dict", "Control parameters of the heater. Keys: 'heaterMode' (string: 'WARM', 'ECO' or 'BOOST'), 'targetTemperature' "
                          "(integer degrees Celsius, 16 to 30), 'ionizer' (string: 'START' or 'STOP'), 'powerState' (string: 'POWER_ON' "
                          "or 'POWER_OFF'), 'oscillation' (boolean, default false), 'nightLight' (boolean, default false)."))

TASKS = [
    tw(A("st300", "live_multiple", [fx_find, fx_buy, fx_park],
         "I'm looking for a basketball game in Toronto, Canada on the 12th of November.",
         [G(fx_find, sport="Basketball", city="Toronto, Canada", match_date="2026-11-12")]),
       "live_multiple_403-139-7", "the date has no year: the schema says only 2026 is listed, so '2026-11-12' and not an earlier year"),
    tw(A("st301", "live_multiple", [fy_one, fy_ret, fy_book, fy_find, fy_trip],
         "Find me a one-way deluxe ferry from Split to Hvar leaving on the 3rd of August?",
         [G(fy_one, origin_port="Split", destination_port="Hvar", sailing_date="2026-08-03", cabin="Deluxe", passengers=alt("", 1),
            operator=alt("", DC))]),
       "live_multiple_465-145-16", "no year given: sailings are 2026 only; one-way tool, not the return one; 5 tools"),
    tw(A("st302", "live_multiple", [gig_find, gig_buy, msg_loc, bus_book, bus_find],
         "I'm heading out for a business trip and need to find coach tickets from Eugene to Boise on the 10th of March 2027.",
         [G(bus_find, depart_from="Eugene, OR", arrive_at="Boise, ID", travel_date="2027-03-10", fare_class=alt("", "Economy"), adults=alt("", 1))]),
       "live_multiple_439-143-0", "'business trip' is the purpose and not a fare class: no fare_class value is invented; find, not book; states abbreviated"),
    tw(A("st303", "live_multiple", [pod_play, pod_find, shuttle], "I need a Shared shuttle for 3. The pickup is the 88 Alder Quay Hostel, Porto",
         [G(shuttle, pickup_address=alt("88 Alder Quay Hostel, Porto"), passengers=3, shuttle_type="Shared")]),
       "live_multiple_408-140-4", "'Shared' is the shuttle_type enum and 3 the passenger count; the address is kept whole"),
    tw(A("st304", "live_multiple", [w_req, w_send, tbl_res, tbl_find],
         "I want to pay back my roommate, Kenji, $42.50 for the groceries. Could you use my credit card for this?",
         [G(w_send, source="credit card", amount=42.5, receiver="Kenji", hide_from_feed=alt("", False))]),
       "live_multiple_902-185-12", "'pay back' sends money (not a request) and 'use my credit card' fills the required source enum"),
    tw(A("st305", "live_multiple", [PET_FIND, PET_VIEW], "Find a pet sitter who offers dog walking in Setubal, Palmela district",
         [G(PET_FIND, region_id=3, district=alt("Palmela", "Palmela district"), service_id=2)]),
       "live_multiple_918-191-6", "region 'Setubal' maps to region_id 3 and 'dog walking' to service_id 2; district 'Palmela'; every other filter stays default"),
    tw(A("st306", "live_multiple", [TUT_FIND, TUT_VIEW],
         "Find physics tutors in Porto, Boavista district, who are free all day on the 4th of June, 2027?",
         [G(TUT_FIND, region_id=2, district=alt("Boavista", "Boavista district"), available_from="2027-06-04 00:00:00",
            available_to="2027-06-04 23:59:59", service_id=2)]),
       "live_multiple_921-191-9", "'free all day' is a 00:00:00 to 23:59:59 window on one date; region 'Porto' is 2 and 'physics' is service_id 2"),
    tw(A("st307", "live_multiple", [PRO_FIND, PRO_VIEW],
         "Help me find a locksmith. In Braga region, Gualtar district, 27/09/2027 14:15, with a review score of 4.2",
         [G(PRO_FIND, rating_min=4.2, region_id=5, district="Gualtar", available_from="2027-09-27 14:15:00", service_id=13)]),
       "live_multiple_929-191-17", "a dd/mm/yyyy time becomes 'YYYY-MM-DD HH:mm:ss'; 'locksmith' is service_id 13, 'Braga' region 5; no end date"),
    tw(A("st308", "live_simple", [dehum],
         "Ich möchte den Luftentfeuchter im Keller auf den Wäschetrocknungsmodus stellen. Die Lüfterstärke soll hoch sein und die Zielfeuchte 55 Prozent betragen.",
         [G(dehum, body={"mode": "LAUNDRY", "fanLevel": "HIGH", "targetHumidity": 55, "powerState": alt("", "POWER_ON"),
                         "tankAlert": alt("", False), "childLock": alt("", False)})]),
       "live_simple_42-17-2", "a German request: the required body keys are mode 'LAUNDRY' and targetHumidity 55, fanLevel 'HIGH'; other keys left at defaults"),
    tw(A("st309", "live_simple", [heater],
         "It's freezing in here. Turn the heater on in 'WARM' mode, temp to 24 degrees Celsius, with the ionizer running as well?",
         [G(heater, body={"heaterMode": "WARM", "targetTemperature": 24, "ionizer": "START", "powerState": "POWER_ON",
                          "oscillation": alt("", False), "nightLight": alt("", False)})]),
       "live_simple_45-18-1", "'turn on' needs powerState POWER_ON, 'ionizer running' is the enum 'START'; mode and temperature in one body dict"),
]
