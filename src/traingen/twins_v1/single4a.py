"""Single-turn twins, batch 4a (2026-11-30): value_surface_form parents (live-style multi-tool schemas). The user words a value
differently from what the schema wants (a dotted date, a date in words, a city without its state or country, a word for an enum
value, 'whenever' for a date). Same number of tools and same schema style (Python-3 note, 'City, State' formats, 'dontcare' enums)
as each parent; new domains, names and values."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."
CS = "in the format of 'City, State', such as 'Austin, TX' or 'Boise, ID'"
CC = "in the format of 'City, State' or 'City, Country', such as 'Tampa, FL', 'Lyon, France' or 'Quito, Ecuador'"
DC = "dontcare"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


def route_pair(pfx, noun):
    """A find/buy pair of tools for a ground route (decoys)."""
    find = F(f"{pfx}_FindRide", f"Search for a {noun} itinerary between two specified cities on a given date." + PY,
             leaving_from=P("string", f"The city to depart from, {CS}."), going_to=P("string", f"The destination city, {CS}."),
             travel_date=P("string", "The date of departure, in the format 'YYYY-MM-DD'."),
             riders=P("integer", "The number of tickets required.", enum=[1, 2, 3, 4, 5], default=1),
             routing=P("string", "The type of route based on the number of stops.", enum=["direct", "one-stop"], default="direct"))
    buy = F(f"{pfx}_BuyTicket", f"Purchase {noun} tickets for a route, date and time." + PY,
            leaving_from=P("string", f"The city of origin, {CS}."), going_to=P("string", f"The destination city, {CS}."),
            travel_date=P("string", "The date of departure, in the format 'YYYY-MM-DD'."),
            departure_time=P("string", "The time of departure, in 24-hour format 'HH:MM'."),
            riders=P("integer", "The number of passengers.", enum=[1, 2, 3, 4, 5], default=1),
            extra_bag=P("boolean", "Whether extra luggage space is required.", default=False))
    return [find, buy]


def stay_pair(pfx, noun, perk):
    """A book/search pair of tools for a place to stay (decoys)."""
    book = F(f"{pfx}_Book", f"Book the selected {noun} for given dates and a number of guests." + PY,
             town=P("string", f"The location of the {noun}, {CS}."), guests=P("integer", "The number of guests in the reservation."),
             arrive_on=P("string", "The first night, in the format 'YYYY-MM-DD'."),
             leave_on=P("string", "The departure day, in the format 'YYYY-MM-DD'."))
    find = F(f"{pfx}_Search", f"Search for a {noun} at a location, with optional filters." + PY,
             town=P("string", f"The location to search, {CC}."),
             **{perk: P("string", f"Whether the {noun} must offer this.", enum=["True", "False", DC], default=DC)},
             guests=P("integer", "The number of guests to accommodate. Use 0 for 'dontcare'.", default=0),
             min_rating=P("float", "The minimum review rating from 1.0 to 5.0. Use 0.0 for 'dontcare'.", default=0.0))
    return [book, find]


def ferry_pair(pfx, noun):
    one = F(f"{pfx}_OneWay", f"Search for one-way {noun} journeys from an origin to a destination on a given date." + PY,
            from_port=P("string", "The port or city to depart from."), to_port=P("string", "The port or city to arrive at."),
            sail_date=P("string", "The date of departure, in the format 'YYYY-MM-DD'."),
            deck=P("string", "The deck class.", enum=["Economy", "Lounge", "Cabin"], default="Economy"),
            passengers=P("integer", "The number of passengers.", default=1))
    rnd = F(f"{pfx}_Return", f"Search for return {noun} journeys based on origin, destination, dates and deck class." + PY,
            from_port=P("string", "The port or city to depart from."), to_port=P("string", "The port or city to arrive at."),
            sail_date=P("string", "The outbound date, in the format 'YYYY-MM-DD'.", default="any"),
            back_date=P("string", "The return date, in the format 'YYYY-MM-DD'.", default="any"),
            deck=P("string", "The deck class.", enum=["Economy", "Lounge", "Cabin"], default="Economy"),
            passengers=P("integer", "The number of passengers.", default=1))
    return [one, rnd]


# ---- live_multiple_299-130-8: a search (not a booking); foreign city keeps its country; 'four people' -> integer; 2 tools
cow_book = F("Coworking_2_BookDesk", "Books a selected desk space for a specified duration and number of members." + PY,
             where_to=P("string", f"The location of the space to book, {CS}."), number_of_members=P("integer", "The number of members in the booking."),
             start_date=P("string", "The first day, in the format 'MM/DD/YYYY'."), end_date=P("string", "The last day, in the format 'MM/DD/YYYY'."))
cow_find = F("Coworking_2_SearchDesk", "Search for a desk space at a specific location, optionally filtering by printer availability, number of "
             "members and review rating." + PY,
             where_to=P("string", f"The destination where the space is searched for, {CC}."),
             has_printer=P("string", "Indicates if the space should have a printer available.", enum=["True", "False", DC], default=DC),
             number_of_members=P("integer", "The number of members. Use 0 to indicate 'dontcare'.", default=0),
             rating=P("float", "The minimum review rating on a scale from 1.0 to 5.0. Use 0.0 to indicate 'dontcare'.", default=0.0))

# ---- live_multiple_401-139-5: a dotted date '2024.3.7' becomes '2024-03-07'; Canadian city; 3 tools
fest_find = F("Festivals_3_FindScreenings", "Find film screenings at festivals happening in a specified city on a given date." + PY,
              genre=P("string", "The kind of film to find. Screenings include documentaries and shorts.", enum=["Documentary", "Shorts"]),
              city=P("string", "The city of the screening, in the format 'City, State' or 'City, Country' (e.g., 'Denver, CO' or 'Cork, Ireland'). "
                               "State names should be abbreviated."),
              date=P("string", "The date of the screening. Use the format 'YYYY-MM-DD'. If not specified, today is used.", default="any"))
fest_pass = F("Festivals_3_BuyPasses", "Purchase passes for a screening on a chosen date in a specified city." + PY,
              film_title=P("string", "The title of the film."), number_of_passes=P("integer", "The quantity of passes, from 1 to 9.", enum=list(range(1, 10))),
              date=P("string", "The date of the screening, formatted as 'YYYY-MM-DD'."),
              city=P("string", "The city of the screening, formatted as 'City, State' (e.g., 'Denver, CO')."))
parcel = F("Parcel_2_SendParcel", "Send a parcel to the specified address with a choice of weight class and speed." + PY,
           destination=P("string", "The exact address, in the format 'Street, City, State, Zip'. For example, '55 Oak St, Reno, NV, 89501'."),
           weight_class=P("integer", "The weight class of the parcel.", enum=[1, 2, 3]),
           speed=P("string", "The delivery speed.", enum=["Economy", "Standard", "Express"]))

# ---- live_multiple_402-139-6: tonight written '2024.11.05'; an irrelevant Milan remark; foreign city -> 'City, Country'; 3 tools
stage_find = F("Stage_5_FindShows", "Find stage performances, such as operas and ballets, happening in a specified city on a given date." + PY,
               show_type=P("string", "The type of performance to find.", enum=["Opera", "Ballet"]),
               city=P("string", "The city of the performance, in the format 'City, State' or 'City, Country' (e.g., 'Denver, CO' or 'Cork, Ireland')."),
               date=P("string", "The date of the performance. Use the format 'YYYY-MM-DD'. If not specified, today is used.", default="any"))
stage_buy = F("Stage_5_BuyTickets", "Purchase tickets for a stage performance on a chosen date in a specified city." + PY,
              title=P("string", "The title of the work."), number_of_tickets=P("integer", "The quantity of tickets, from 1 to 9.", enum=list(range(1, 10))),
              date=P("string", "The date of the performance, formatted as 'YYYY-MM-DD'."),
              city=P("string", "The city of the performance, formatted as 'City, State'."))
valet = F("Valet_2_BookCar", "Book a valet to meet you at the specified address, choosing the number of cars and the service type." + PY,
          address=P("string", "The exact address, in the format 'Street, City, State, Zip'."),
          number_of_cars=P("integer", "The number of cars.", enum=[1, 2, 3, 4]),
          service=P("string", "The service type.", enum=["Basic", "Full", "Premium"]))

# ---- live_multiple_406-140-2: the cab's destination must be 'Street, City' with the state dropped; 3 tools
pod_play = F("Podcasts_3_PlayEpisode", "Plays the specified podcast episode on a selected speaker." + PY,
             show=P("string", "The title of the episode to play."),
             host=P("string", "The name of the host. If not specified, any host is acceptable.", default="dontcare"),
             speaker=P("string", "The speaker where the episode will play.", enum=["Office", "Garage", "Porch"], default="Office"))
pod_find = F("Podcasts_3_LookupShows", "Discover podcast shows matching your taste. Provide the host, topic or year." + PY,
             host=P("string", "The name of the host. Use 'dontcare' if you have no preference.", default="dontcare"),
             topic=P("string", "The topic of the show.", enum=["News", "Comedy", "History", "Science", "dontcare"], default="dontcare"),
             year=P("string", "The year the show began, formatted as 'YYYY'. Use 'dontcare' if you have no preference.", default="dontcare"))
cab6 = F("Cab_6_HailCab", "Books a cab to the specified destination, accommodating the requested number of seats and the cab class." + PY,
         destination=P("string", "The address where the cab should take the passenger, formatted as 'Street, City'. Must follow this format."),
         number_of_seats=P("integer", "The number of seats to reserve in the cab.", default=1),
         cab_class=P("string", "The class of cab preferred by the passenger.", enum=["Pool", "Regular", "Luxury"], default="Regular"))

# ---- live_multiple_433-141-22: a search (not a purchase); the venue name is kept whole, even with 'and'; city + state; 3 tools
lane_book = F("Lanes_1_BookLane", "Book a lane for a bowling session, including the number of players, date and time, and location." + PY,
              session_name=P("string", "The name of the session being booked."), number_of_players=P("integer", "The total number of players."),
              play_date=P("string", "The date of the session, in the format 'YYYY-MM-DD'.", default="any"),
              location=P("string", "The city of the bowling alley, in the format of 'City, State', such as 'Tulsa, OK'."),
              start_time=P("string", "The start time, in 24-hour format 'HH:MM'.", default="19:00"),
              lane_type=P("string", "The lane format.", enum=["standard", "glow", "vip"], default="standard"))
lane_find = F("Lanes_1_FindSessions", "Search for bowling sessions based on location, theme and lane type at specific alleys." + PY,
              location=P("string", "The city where the alley is, in the format of 'City, State', such as 'Tulsa, OK' or 'Austin, TX'."),
              alley_name=P("string", "The name of the alley. If unspecified, all alleys are considered.", default=DC),
              theme=P("string", "The theme of the session. If unspecified, all themes are considered.",
                      enum=["Retro", "Kids", "League", "Karaoke", DC], default=DC),
              lane_type=P("string", "The lane format. If unspecified, all formats are considered.", enum=["standard", "glow", "vip", DC], default=DC))
lane_times = F("Lanes_1_GetOpenTimes", "Retrieves the open start times for a specific session at an alley on a specified date." + PY,
               session_name=P("string", "The name of the session."),
               location=P("string", "The city and state of the alley, in the format of 'City, State', such as 'Tulsa, OK'."),
               play_date=P("string", "The date of the session in the format 'YYYY-MM-DD', for example, '2025-04-15'."),
               alley_name=P("string", "The name of the alley. If not specified, any alley is considered.", default="Any Alley"),
               lane_type=P("string", "The lane format.", enum=["standard", "Glow", "VIP"], default="standard"))

# ---- live_multiple_469-145-20: 'a zoo ... suitable for children' -> category 'Zoo', good_for_kids 'True'; foreign city; 5 tools
spot_find = F("Sightseeing_1_FindSpots", "Retrieves a list of sights within a specified city, filtered by entry fee, category and suitability for "
              "children." + PY,
              town=P("string", f"The name of the city or town where sights are being searched for, {CC}."),
              entry_free=P("string", "A flag indicating if only sights with no entry fee should be listed. Use 'True' for free sights, 'False' "
                                     "for paid sights, or 'dontcare' for no preference.", enum=["True", "False", DC], default=DC),
              sight_type=P("string", "The category of sights to filter by, such as 'Zoo' or 'Aquarium'. The 'dontcare' option includes all categories.",
                         enum=["Zoo", "Aquarium", "Botanic Garden", "Castle", "Museum", "Lookout", "Beach", DC], default=DC),
              child_suitable=P("string", "Indicates whether to filter sights by suitability for children. Options are 'True' for child-friendly "
                                        "sights, 'False' otherwise, or 'dontcare'.", enum=["True", "False", DC], default=DC))

# ---- live_multiple_472-145-23: 'kids friendly' -> good_for_kids 'True', other filters left at dontcare; city + state; 5 tools
outing_find = F("Outings_1_FindOutings", "Retrieves a list of outings within a specified city, filtered by entry fee, kind and suitability "
                "for children." + PY,
                place=P("string", f"The name of the city or town where outings are being searched for, {CC}."),
                fee_free=P("string", "Use 'True' for free outings only, 'False' for paid outings only, or 'dontcare' for no preference.",
                           enum=["True", "False", DC], default=DC),
                kind=P("string", "The kind of outing to filter by, such as 'Railway' or 'Farm'. The 'dontcare' option includes all kinds.",
                       enum=["Railway", "Farm", "Playground", "Planetarium", "Boat Tour", "Historic Site", DC], default=DC),
                kid_friendly=P("string", "Whether to keep only outings suitable for children. Options are 'True' for child-friendly outings, "
                                         "'False' otherwise, or 'dontcare'.", enum=["True", "False", DC], default=DC))

# ---- live_multiple_532-151-8: 'whenever works' is no date: leave date at its default; city + state; 2 tools
cls_find = F("Classes_5_FindClasses", "Find hands-on classes and workshops happening in a specified city on a particular date." + PY,
             subject=P("string", "The subject of the class.", enum=["Pottery", "Baking"]),
             city=P("string", "The city where the class is searched for, in the format of 'City, State' (e.g., 'San Diego, CA'). State has to be abbreviated."),
             date=P("string", "The date of the class, formatted as 'MM/DD/YYYY'. If not specified, all upcoming classes are included.", default=DC))
cls_enroll = F("Classes_5_EnrollClass", "Enroll in a class on a designated date in a selected city." + PY,
               class_name=P("string", "The title of the class."), number_of_seats=P("integer", "The number of seats to enroll."),
               date=P("string", "The scheduled date of the class, in the format 'YYYY-MM-DD'."),
               city=P("string", "The city of the class, formatted as 'City, State' or 'City, Country'."))

# ---- live_multiple_565-155-5: 'chamber music evening ... 21st of June 2025' -> 'Chamber', '2025-06-21'; city + state; 6 tools
rec_find = F("Recitals_3_FindRecitals", "Finds and lists concerts, such as chamber and orchestral recitals, that are scheduled to occur in a "
             "specified city." + PY,
             style=P("string", "The style of the recital.", enum=["Chamber", "Orchestral"]),
             city=P("string", "The name of the city where the recital is, formatted as 'City, State' or 'City' if the city does not have a state."),
             date=P("string", "The date of the recital, formatted as 'YYYY-MM-DD'. If not specified, any date is considered.", default="any"))
rec_buy = F("Recitals_3_BuySeats", "Purchase seats for a specified recital on a particular date in a specified city." + PY,
            performer=P("string", "The name of the ensemble or soloist."), number_of_seats=P("integer", "The total number of seats to reserve.", enum=list(range(1, 10))),
            date=P("string", "The date of the recital, in the format 'YYYY-MM-DD'."),
            city=P("string", "The city where the recital is located, expected in the format of 'City, State', such as 'Denver, CO'."))

# ---- live_multiple_566-155-6: 'something fun to watch' names no enum value: either value is accepted; date stays at default; 6 tools
show_find = F("Shows_3_FindShows", "Finds and lists live shows, such as comedy nights and dance recitals, that are scheduled to occur in a "
              "specified city." + PY,
              style=P("string", "The style of the show.", enum=["Comedy", "Dance"]),
              city=P("string", "The name of the city where the show is, formatted as 'City, State' or 'City' if the city does not have a state."),
              date=P("string", "The date of the show, formatted as 'YYYY-MM-DD'. If not specified, any date is considered.", default="any"))
show_buy = F("Shows_3_BuyTickets", "Purchase tickets for a specified show on a particular date in a specified city." + PY,
             act=P("string", "The name of the act or company."), number_of_tickets=P("integer", "The total number of tickets to reserve.", enum=list(range(1, 10))),
             date=P("string", "The date of the show, in the format 'YYYY-MM-DD'."),
             city=P("string", "The city where the show is located, expected in the format of 'City, State', such as 'Denver, CO'."))

# ---- live_multiple_571-155-11: 'the 14th of November 2025' -> '2025-11-14'; 'dance performance' -> 'Dance'; city + state; 6 tools
perf_find = F("Performances_3_FindPerformances", "Finds and lists performances, such as dance and opera, that are scheduled to occur in a "
              "specified city." + PY,
              kind=P("string", "The kind of performance.", enum=["Dance", "Opera"]),
              city=P("string", "The name of the city where the performance is, formatted as 'City, State' or 'City' if the city does not have a state."),
              date=P("string", "The date of the performance, formatted as 'YYYY-MM-DD'. If not specified, any date is considered.", default="any"))
perf_buy = F("Performances_3_BuyTickets", "Purchase tickets for a specified performance on a particular date in a specified city." + PY,
             work=P("string", "The name of the company or the work."), number_of_tickets=P("integer", "The total number of tickets to reserve.", enum=list(range(1, 10))),
             date=P("string", "The date of the performance, in the format 'YYYY-MM-DD'."),
             city=P("string", "The city where the performance is located, expected in the format of 'City, State', such as 'Denver, CO'."))

# ---- live_multiple_596-158-2: 'a single unit' is the string '1'; city + state; 2 tools
sto_res = F("Storage_4_ReserveUnit", "Reserve units at a selected storage facility for given dates." + PY,
            facility_name=P("string", "The name of the facility."), move_in_date=P("string", "The move-in date, in the format 'YYYY-MM-DD'."),
            months=P("integer", "The length of the rental, in number of months."),
            location=P("string", f"The location of the facility, {CS}."),
            number_of_units=P("string", "The number of units to reserve.", enum=["1", "2", "3", DC], default=DC))
sto_find = F("Storage_4_SearchFacility", "Search for storage facilities based on specified criteria in a desired location." + PY,
             location=P("string", f"The city or town where the facility is located, {CS}."),
             climate_controlled=P("boolean", "Indicates whether the units must be climate controlled. Select 'true' for climate controlled units.", default=False),
             number_of_units=P("string", "The number of units needed. Can be a positive integer or 'dontcare'.", enum=["1", "2", "3", DC], default=DC))

TASKS = [
    tw(A("st200", "live_multiple", [cow_book, cow_find],
         "I'm relocating to Lisbon, Portugal for a few months and need a desk space for four people that has a printer.",
         [G(cow_find, where_to=alt("Lisbon, Portugal", "Lisbon, PT"), has_printer="True", number_of_members=4)]),
       "live_multiple_299-130-8", "a search, not a booking; 'four people' is number_of_members=4; the foreign city keeps its country"),
    tw(A("st201", "live_multiple", [fest_find, fest_pass, parcel],
         "I'd like to catch a documentary screening in Calgary on 2024.3.7, can you look one up?",
         [G(fest_find, genre="Documentary", city=alt("Calgary, AB", "Calgary, Canada"), date="2024-03-07")]),
       "live_multiple_401-139-5", "the dotted date '2024.3.7' is written '2024-03-07'; the Canadian city is written with its province or country"),
    tw(A("st202", "live_multiple", [stage_find, stage_buy, valet],
         "Find me an Opera performance in Vienna for tonight 2024.11.05? I enjoyed the ones at La Scala in Milan.",
         [G(stage_find, show_type="Opera", city=alt("Vienna, Austria", "Vienna, AT"), date="2024-11-05")]),
       "live_multiple_402-139-6", "the dotted date becomes '2024-11-05'; the city asked for is Vienna, not the Milan in the aside"),
    tw(A("st203", "live_multiple", [pod_play, pod_find, cab6], "Can you get me a cab to 4417 Marlow Boulevard, Tacoma, WA .",
         [G(cab6, destination="4417 Marlow Boulevard, Tacoma")]),
       "live_multiple_406-140-2", "the destination must follow 'Street, City', so the state is dropped; the cab tool, not the podcast tools"),
    tw(A("st204", "live_multiple", [lane_book, lane_find, lane_times],
         "Look up what sessions are open in Reno. I'd like to play at Sierra Lanes and Arcade.",
         [G(lane_find, location="Reno, NV", alley_name="Sierra Lanes and Arcade")]),
       "live_multiple_433-141-22", "a search, not a booking; the alley name is kept whole including 'and Arcade'; the city needs its state"),
    tw(A("st205", "live_multiple", ferry_pair("Ferries_4", "ferry") + stay_pair("Cabins_2", "cabin", "has_sauna") + [spot_find],
         "My grandkids are coming to Perth and I want a zoo that small children can enjoy. Paying to get in is fine with me.",
         [G(spot_find, town=alt("Perth, Australia", "Perth, AU"), sight_type="Zoo", child_suitable="True")]),
       "live_multiple_469-145-20", "'small children can enjoy' is child_suitable='True'; 'paying is fine' leaves entry_free at dontcare; the foreign city keeps its country"),
    tw(A("st206", "live_multiple", ferry_pair("Trams_4", "tram") + stay_pair("Hostels_2", "hostel", "has_kitchen") + [outing_find],
         "We're taking our two small kids to Savannah this spring. Can you find kid friendly places to go in that city?",
         [G(outing_find, place="Savannah, GA", kid_friendly="True")]),
       "live_multiple_472-145-23", "'kid friendly' is kid_friendly='True' while the other filters stay at dontcare; the city needs its state"),
    tw(A("st207", "live_multiple", [cls_find, cls_enroll], "Find a pottery class in Santa Fe, whenever works?",
         [G(cls_find, subject="Pottery", city="Santa Fe, NM")]),
       "live_multiple_532-151-8", "'whenever works' is no date: leave date at its default; the capitalised enum 'Pottery'; the city needs its state"),
    tw(A("st208", "live_multiple", route_pair("Coaches_3", "coach") + [rec_find, rec_buy] + stay_pair("Cottages_2", "cottage", "has_fireplace"),
         "Can you look for a chamber music evening in Boston on the 21st of June 2025?",
         [G(rec_find, style="Chamber", city="Boston, MA", date="2025-06-21")]),
       "live_multiple_565-155-5", "the date in words becomes '2025-06-21'; 'chamber music evening' is the enum 'Chamber'; the city needs its state"),
    tw(A("st209", "live_multiple", route_pair("Shuttles_3", "shuttle") + [show_find, show_buy] + stay_pair("Lofts_2", "loft", "has_balcony"),
         "Hi, find me something fun to watch in Tucson ?",
         [G(show_find, style=alt("Comedy", "Dance"), city="Tucson, AZ")]),
       "live_multiple_566-155-6", "no show style or date is named: pick an allowed enum value and leave date at its default; the city needs its state"),
    tw(A("st210", "live_multiple", route_pair("Vans_3", "van") + [perf_find, perf_buy] + stay_pair("Flats_2", "flat", "has_parking"),
         "I've been stuck at my desk all week. Find a dance performance for me on the 14th of November 2025 in Minneapolis? november 2025 is 2025 november",
         [G(perf_find, kind="Dance", city="Minneapolis, MN", date="2025-11-14")]),
       "live_multiple_571-155-11", "the date in words becomes '2025-11-14'; the noise sentence is ignored; the city needs its state"),
    tw(A("st211", "live_multiple", [sto_res, sto_find],
         "I need a storage facility in Omaha that has a single unit available.",
         [G(sto_find, location="Omaha, NE", number_of_units="1")]),
       "live_multiple_596-158-2", "'a single unit' is the string '1'; a search, not a reservation; the city needs its state"),
]
