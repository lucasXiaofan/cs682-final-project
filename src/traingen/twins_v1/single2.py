"""Single-turn twins, batch 2 (2026-11-29): the error types batch 1 did not cover (type_slip in multi-tool live tasks,
malformed_call_syntax, too_few_calls, missing_param, prose_instead_of_call, multi_list_format, wrong_function,
empty_after_thinking) and more value_surface_form, the largest type (70 train_source parents). Rule 7 of 02: the parent's
number of tools, schema style ('Note that the provided function is in Python 3 syntax.', live-style long descriptions,
'dontcare' enums) and kind of request; new domain, names and values."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."
CS = "in the format of 'City, State', such as 'Berkeley, CA' or 'Austin, TX'"
DC = "dontcare"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- live_simple_182-107-0 (value_surface_form): district and ward names without the 'District' / 'Ward' word the user adds
tutor = F("find_home_tutors", "Find home tutors registered on the platform for a subject in a given city district and ward, "
          "filtered by minimum review score." + PY,
          subject_id=P("integer", "Subject identifier. 1 for mathematics, 2 for piano, 3 for English, 4 for chemistry."),
          city_id=P("integer", "City identifier. 1 for Hanoi, 2 for Da Nang, 3 for Ho Chi Minh City."),
          district_name=P("string", "The name of the district, such as 'Ba Dinh' or 'Cau Giay'.", default=""),
          ward_name=P("string", "The name of the ward, such as 'Kim Ma' or 'Dich Vong'.", default=""),
          min_score=P("float", "Minimum average review score from 1.0 to 5.0.", default=0.0))

# ---- live_multiple_467-145-18 (value_surface_form): the user gives the city only; 'City, State' is required; 5 tools
coach_one = F("Coaches_2_FindOnewayCoach", "Search for one-way intercity coach trips between two cities on a date." + PY,
              from_city=P("string", f"The city of departure, {CS}."), to_city=P("string", f"The destination city, {CS}."),
              travel_date=P("string", "The date of travel, in the format 'YYYY-MM-DD'."),
              seats=P("integer", "Number of seats to search for.", default=1))
coach_ret = F("Coaches_2_FindReturnCoach", "Search for return coach trips between two cities with an outbound and a return date." + PY,
              from_city=P("string", f"The city of departure, {CS}."), to_city=P("string", f"The destination city, {CS}."),
              out_date=P("string", "Outbound date 'YYYY-MM-DD'."), back_date=P("string", "Return date 'YYYY-MM-DD'."),
              seats=P("integer", "Number of seats.", default=1))
cabin_book = F("Lodges_4_ReserveCabin", "Reserve a cabin or lodge for a stay, given its name, the dates and the number of guests." + PY,
               lodge_name=P("string", "Name of the lodge."), arrive=P("string", "Arrival date 'YYYY-MM-DD'."),
               depart=P("string", "Departure date 'YYYY-MM-DD'."), guests=P("integer", "Number of guests."))
cabin_find = F("Lodges_4_SearchCabin", "Search lodges and cabins available in a city, with optional filters." + PY,
               city=P("string", f"City of the stay, {CS}."), has_fireplace=P("string", "Fireplace wanted.", enum=["True", "False", DC], default=DC),
               guests=P("integer", "Number of guests.", default=1))
sights = F("Sights_2_FindPlaces", "Browse places to visit in a city, such as museums, parks, monuments and historic houses, with "
           "filters for entry fee, category and whether the place suits children." + PY,
           city=P("string", f"The city or town where the place is, {CS}."),
           no_fee=P("string", "Whether entry is free. 'True' for free places, 'False' for places that charge, 'dontcare' for any.",
                    enum=["True", "False", DC], default=DC),
           kind=P("string", "Category of place.", enum=["Museum", "Park", "Monument", "Historic House", "Garden", DC], default=DC),
           kid_friendly=P("string", "Whether the place suits children.", enum=["True", "False", DC], default=DC))

# ---- live_multiple_676-163-1 (value_surface_form): a computed date must be zero-padded 'YYYY-MM-DD'; 3 tools
cab = F("Cabs_3_RequestCab", "Request a cab to a destination with a number of seats and a ride class." + PY,
        drop_off=P("string", "Full street address of the destination."), seats=P("integer", "Number of seats.", default=1),
        ride_class=P("string", "Class of the ride.", enum=["Shared", "Regular", "Luxury"], default="Regular"))
sights3 = F("Sights_3_ListAttractions", "List attractions in a city by category." + PY,
            city=P("string", f"City {CS}."), category=P("string", "Category.", enum=["Museum", "Park", DC], default=DC))
pollen = F("Pollen_1_GetForecast", "Get the pollen forecast for a city on a date." + PY,
           city=P("string", f"Name of the city, {CS}."),
           forecast_day=P("string", "The date of the forecast, in the format 'YYYY-MM-DD'. Defaults to today.", default="today"))

# ---- live_multiple_300-130-9 (value_surface_form): a foreign city needs 'City, Country'; 2 tools
villa_book = F("Villas_1_BookVilla", "Book a holiday villa for a group on given dates." + PY,
               villa_name=P("string", "Name of the villa."), guests=P("integer", "Number of guests."),
               check_in=P("string", "Check-in date 'YYYY-MM-DD'."), check_out=P("string", "Check-out date 'YYYY-MM-DD'."))
villa_find = F("Villas_1_FindVilla", "Search holiday villas in a destination, with an optional pool filter, guest count and minimum "
               "rating." + PY,
               destination=P("string", "The destination, in the format 'City, State' for the United States or 'City, Country' "
                                       "elsewhere, such as 'Sedona, AZ' or 'Seville, Spain'."),
               has_pool=P("string", "Whether a private pool is required.", enum=["True", "False", DC], default=DC),
               guests=P("integer", "Number of guests.", default=1),
               min_rating=P("float", "Minimum review rating, 1.0 to 5.0.", default=3.0))

# ---- live_multiple_287-129-2 (value_surface_form + type): 'City, State' from a city the user names with its state
clinic_find = F("Clinics_4_FindPractitioner", "Find a health practitioner of a given specialty in a city, optionally one who "
                "takes insurance." + PY,
                city=P("string", f"City where the practitioner works, {CS}."),
                specialty=P("string", "Specialty.", enum=["Physiotherapist", "Dietitian", "Speech Therapist", "Chiropractor"]),
                takes_insurance=P("boolean", "Whether the practitioner must accept insurance.", default=False))
clinic_book = F("Clinics_4_BookVisit", "Book a visit with a named practitioner at a date and time." + PY,
                practitioner=P("string", "Practitioner name."), visit_date=P("string", "Date 'YYYY-MM-DD'."),
                visit_time=P("string", "Time 'HH:MM'."))
shows = F("Shows_2_FindShows", "Find theatre shows in a city." + PY, city=P("string", f"City {CS}."),
          genre=P("string", "Genre.", enum=["Musical", "Drama", "Comedy", DC], default=DC))

# ---- live_multiple_743-168-5 (type_slip): a boolean must be the Python literal True; 5 tools
pay_req = F("Wallet_1_AskForMoney", "Send a request for money to a contact." + PY,
            contact=P("string", "Name of the contact."), amount=P("float", "Amount in USD."),
            hidden=P("boolean", "Whether the request is hidden from the public feed.", default=False))
pay_send = F("Wallet_1_SendMoney", "Send money to a contact from a chosen funding source, with an option to hide the transfer from "
             "the public activity feed." + PY,
             funding_source=P("string", "The source of the money.", enum=["wallet balance", "debit card", "credit card"]),
             amount=P("float", "The amount of money to send, in USD."),
             contact=P("string", "The name of the contact receiving the money."),
             hidden=P("boolean", "If true, the transfer is not shown on the public activity feed.", default=False))
bus_find = F("Buses_1_FindBus", "Find intercity buses between two cities on a date." + PY,
             origin=P("string", f"Origin {CS}."), destination=P("string", f"Destination {CS}."), day=P("string", "Date 'YYYY-MM-DD'."))
bus_buy = F("Buses_1_BuyTicket", "Buy bus tickets for a trip." + PY,
            origin=P("string", f"Origin {CS}."), destination=P("string", f"Destination {CS}."), day=P("string", "Date 'YYYY-MM-DD'."),
            riders=P("integer", "Number of riders.", default=1))
sky = F("Sky_1_GetConditions", "Get sky and weather conditions for a city." + PY, city=P("string", f"City {CS}."),
        day=P("string", "Date 'YYYY-MM-DD'.", default="today"))

# ---- simple_python_81 / live_multiple_894 (type_slip): two booleans, both literal True
transcode = F("media_tools.convert_video", "Converts a video file to another container format, optionally keeping the subtitle "
              "tracks and normalising the audio volume." + PY,
              file_name=P("string", "The name of the video file."), target_format=P("string", "Target container, e.g. 'mkv' or 'mp4'."),
              keep_subtitles=P("boolean", "Keep subtitle tracks. Default is false.", default=False),
              normalise_audio=P("boolean", "Normalise the audio volume. Default is false.", default=False))

# ---- live_multiple_813-176-4 (malformed_call_syntax): plain call syntax, a time converted to 24-hour; 2 tools
timer_list = F("Reminders_1_ListReminders", "List the user's daily reminders." + PY,
               user_id=P("integer", "User id.", default=1), include_off=P("boolean", "Include switched-off reminders.", default=False))
timer_add = F("Reminders_1_CreateReminder", "Create a new daily reminder at a time with a label." + PY,
              reminder_time=P("string", "The time of the reminder in 24-hour format 'HH:MM'."),
              reminder_label=P("string", "The label shown with the reminder.", default="Reminder"))

# ---- multiple_31 (malformed_call_syntax): plain call to the one matching tool among 3 geometry tools
tri = F("geometry_triangle.measure", "Calculate the area and perimeter of a right triangle from its two legs." + PY,
        leg_a=P("integer", "The first leg of the right triangle."), leg_b=P("integer", "The second leg of the right triangle."))
hexa = F("geometry_hexagon.measure", "Calculate the area and perimeter of a regular hexagon from its side." + PY,
         side=P("integer", "The side of the hexagon."))
ell = F("geometry_ellipse.measure", "Calculate the area of an ellipse from its two semi-axes." + PY,
        semi_major=P("integer", "Semi-major axis."), semi_minor=P("integer", "Semi-minor axis."))

# ---- parallel_104 (too_few_calls): 'both with and without' = two calls of the one tool
window = F("compute_window_heat_loss", "Calculate the heat lost through a window over one hour given the indoor and outdoor "
           "temperatures, the window area and whether a storm pane is fitted." + PY,
           indoor_temp=P("integer", "Indoor temperature in Celsius."), outdoor_temp=P("integer", "Outdoor temperature in Celsius."),
           area=P("float", "The window area in square metres."),
           storm_pane=P("boolean", "Whether a storm pane is fitted. Default is True.", default=True))

# ---- live_parallel_9-5-0 (too_few_calls): '8 and 16 GB' = two calls
gpu = F("get_gpu_rental_rate", "Retrieve the hourly price of a rented GPU server with the given memory and number of GPUs in a "
        "region." + PY,
        vram_gb=P("integer", "GPU memory per card in GB, e.g. 8, 16, 24."),
        gpus=P("string", "Number of GPUs.", enum=["one", "two", "four"]),
        region=P("string", "The data-centre region.", default="eu-west"),
        billing=P("string", "Billing model.", enum=["on-demand", "spot"], default="on-demand"))

# ---- simple_python_214 (missing_param): 'over the next two weeks' must become the optional days_ahead=14
gigs = F("gig_finder.upcoming", "Find upcoming live music gigs in a city for a genre within a time window." + PY,
         city=P("string", "The city to search in."), genre=P("string", "The music genre."),
         days_ahead=P("integer", "The number of days from today to include. Default is 7.", default=7))

# ---- live_simple_246-128-0 (prose_instead_of_call): all required values are given; call, do not ask for a time of day
ferry_book = F("book_ferry", "Books a ferry crossing from a departure port at a given date. The departure date must be in "
               "'DD/MM/YYYY' format." + PY,
               departure_port=P("string", "The port of departure, in the format 'Port, Country', such as 'Dover, UK'."),
               departure_date=P("string", "The departure date in 'DD/MM/YYYY' format, such as '01/06/2024'."),
               vehicle=P("string", "Vehicle taken on board.", enum=["none", "car", "camper", "bicycle"], default="none"))

# ---- live_multiple_421-141-10 (prose_instead_of_call): a vague request still has every required value; call with the rest default
film_buy = F("Cinema_1_BuyTickets", "Buy cinema tickets for a film at a cinema, date and time." + PY,
             film=P("string", "Film title."), cinema=P("string", "Cinema name."), tickets=P("integer", "Number of tickets."),
             show_date=P("string", "Date 'YYYY-MM-DD'."), show_time=P("string", "Time 'HH:MM'."))
film_find = F("Cinema_1_SearchFilms", "Search films showing in a city, optionally at a cinema, by genre and screening format." + PY,
              city=P("string", f"The city where the cinema is, {CS}."),
              cinema=P("string", "Name of a cinema, or 'dontcare'.", default=DC),
              genre=P("string", "Film genre.", enum=["Animation", "Drama", "Comedy", "Horror", "Documentary", DC], default=DC),
              screening=P("string", "Screening format.", enum=["regular", "3d", "imax", DC], default=DC))
film_times = F("Cinema_1_GetShowtimes", "Get the showtimes of a film at a cinema on a date." + PY,
               film=P("string", "Film title."), city=P("string", f"City {CS}."), show_date=P("string", "Date 'YYYY-MM-DD'."))

# ---- live_parallel_11-7-0 (multi_list_format): several calls in ONE list, each with its own unit
log_drink = F("log_meal_item", "Record one food or drink item in the nutrition diary." + PY,
              item_name=P("string", "Name of the food or drink."), amount=P("float", "Amount eaten or drunk."),
              unit=P("string", "Unit of the amount, e.g. 'piece', 'cup', 'slice', 'gram'."),
              meal=P("string", "Meal of the day.", enum=["breakfast", "lunch", "dinner", "snack"], default="snack"))

# ---- parallel_multiple_114 (wrong_function): four items, two per tool, interleaved in the request
quilt = F("quilt.order_custom", "Order a custom quilt of a pattern in a fabric and size." + PY,
          pattern=P("string", "Quilt pattern."), fabric=P("string", "Fabric."), size_cm=P("integer", "Width in centimetres."))
mural = F("mural.order_custom", "Order a custom wall mural of a theme in a main colour and size." + PY,
          theme=P("string", "Mural theme."), main_colour=P("string", "Main colour."), size_cm=P("integer", "Width in centimetres."))

TASKS = [
    tw(A("st8", "live_simple", [tutor], "Find a piano tutor in Hanoi, Tay Ho District, Quang An Ward, with a review score of 4.7 or more.",
         [G(tutor, subject_id=2, city_id=1, district_name="Tay Ho", ward_name="Quang An", min_score=4.7)]),
       "live_simple_182-107-0", "district and ward values are the bare names ('Tay Ho'), without the words 'District' / 'Ward'"),
    tw(A("st9", "live_multiple", [coach_one, coach_ret, cabin_book, cabin_find, sights],
         "Can you find me a historic house to visit in Savannah that is fine for kids, but charges an entry fee?",
         [G(sights, city="Savannah, GA", no_fee="False", kind="Historic House", kid_friendly="True")]),
       "live_multiple_467-145-18", "the user gives the city only; the schema needs 'City, State': 'Savannah, GA'; 'charges a fee' = no_fee 'False'"),
    tw(A("st10", "live_multiple", [cab, sights3, pollen], "How bad will the pollen be in Portland, OR tomorrow? today is 2024.3.8",
         [G(pollen, city="Portland, OR", forecast_day="2024-03-09")]),
       "live_multiple_676-163-1", "the computed date must be zero-padded: '2024-03-09', not '2024-3-9'"),
    tw(A("st11", "live_multiple", [villa_book, villa_find], "I need a villa rated above 4.3 for 6 people in Lisbon.",
         [G(villa_find, destination="Lisbon, Portugal", guests=6, min_rating=4.3)]),
       "live_multiple_300-130-9", "a foreign city needs 'City, Country': 'Lisbon, Portugal'"),
    tw(A("st12", "live_multiple", [shows, clinic_book, clinic_find],
         "I'm in Boulder, CO, and I'm looking for a dietitian. Find one for me, ideally one who takes my insurance?",
         [G(clinic_find, city="Boulder, CO", specialty="Dietitian", takes_insurance=alt(True, ""))]),
       "live_multiple_287-129-2", "boolean literal True (not 'true'); the specialty is the enum value 'Dietitian'"),
    tw(A("st13", "live_multiple", [pay_req, pay_send, bus_find, bus_buy, sky],
         "Send $75 to Ingrid from my wallet balance, and I'd rather the transfer stay hidden from the feed.",
         [G(pay_send, funding_source="wallet balance", amount=75.0, contact="Ingrid", hidden=True)]),
       "live_multiple_743-168-5", "boolean literal True (the description says 'If true'); 5 tools, two of them wallet tools"),
    tw(A("st14", "simple_python", [transcode], "Convert lecture_week3.avi to mkv, keeping the subtitles and with the audio normalised.",
         [G(transcode, file_name="lecture_week3.avi", target_format="mkv", keep_subtitles=True, normalise_audio=True)]),
       "simple_python_81", "two booleans, both the Python literal True (descriptions say 'false' in lowercase)"),
    tw(A("st15", "live_multiple", [timer_list, timer_add], "Could you set up a reminder at quarter to seven in the evening labelled Feed the cat?",
         [G(timer_add, reminder_time="18:45", reminder_label="Feed the cat")]),
       "live_multiple_813-176-4", "a plain call, not a quoted string in a list; 'quarter to seven in the evening' = '18:45'"),
    tw(A("st16", "multiple", [hexa, tri, ell], "What are the area and perimeter of a right triangle with legs of 9 and 12 units?",
         [G(tri, leg_a=9, leg_b=12)]),
       "multiple_31", "a plain call to the one fitting tool among three, not a quoted string"),
    tw(A("st17", "parallel", [window], "A window of 1.8 square metres separates a 21 degree room from a 3 degree night outside. "
         "Work out the hourly heat loss with the storm pane fitted. Then work out the heat loss for the same window without it, so I "
         "can see what the pane saves.",
         [G(window, indoor_temp=21, outdoor_temp=3, area=1.8, storm_pane=alt(True, "")),
          G(window, indoor_temp=21, outdoor_temp=3, area=1.8, storm_pane=False)]),
       "parallel_104", "'with ... then without' = two calls of the one tool, storm_pane True and False"),
    tw(A("st18", "live_parallel", [gpu], "what's the hourly rate for an 8 and a 16 gb gpu server with two gpus?",
         [G(gpu, vram_gb=8, gpus="two"), G(gpu, vram_gb=16, gpus="two")]),
       "live_parallel_9-5-0", "'an 8 and a 16 gb' = two calls; 'two gpus' is the enum value 'two'"),
    tw(A("st19", "simple_python", [gigs], "Search for jazz gigs in Leeds over the next two weeks.",
         [G(gigs, city="Leeds", genre=alt("jazz", "Jazz"), days_ahead=14)]),
       "simple_python_214", "'over the next two weeks' must be passed as the optional days_ahead=14 (the default is 7)"),
    tw(A("st20", "live_simple", [ferry_book], "Can you book a ferry for me leaving Dover on the 2nd of April, 2025?",
         [G(ferry_book, departure_port="Dover, UK", departure_date="02/04/2025")]),
       "live_simple_246-128-0", "every required value is given: call (date as '02/04/2025'), do not ask for a time of day"),
    tw(A("st21", "live_multiple", [film_buy, film_find, film_times], "I feel like catching a film in palo alto. Can you help with that?",
         [G(film_find, city="Palo Alto, CA")]),
       "live_multiple_421-141-10", "a vague request still fills every required value: search with the defaults, do not ask"),
    tw(A("st22", "live_parallel", [log_drink], "This morning I had 3 rye crackers and a mug of green tea. Later I had a bowl of lentil "
         "soup and 40 grams of almonds",
         [G(log_drink, item_name="rye crackers", amount=3.0, unit=alt("piece", "cracker", "crackers")),
          G(log_drink, item_name="green tea", amount=1.0, unit=alt("mug", "cup")),
          G(log_drink, item_name="lentil soup", amount=1.0, unit="bowl"),
          G(log_drink, item_name="almonds", amount=40.0, unit=alt("gram", "grams", "g"))]),
       "live_parallel_11-7-0", "four calls in ONE list, not one list per line"),
    tw(A("st23", "parallel_multiple", [quilt, mural], "Could you order a log cabin quilt in linen that is 150 cm wide, then a mural "
         "of a forest with green as the main colour that is 300 cm wide, followed by a star pattern quilt in cotton that is 120 cm "
         "wide, and finally a mural of the sea with blue as the main colour that is 250 cm wide?",
         [G(quilt, pattern="log cabin", fabric="linen", size_cm=150), G(mural, theme="forest", main_colour="green", size_cm=300),
          G(quilt, pattern="star", fabric="cotton", size_cm=120), G(mural, theme="sea", main_colour="blue", size_cm=250)]),
       "parallel_multiple_114", "four items, two per tool and interleaved: each item goes to its own tool"),
    tw(A("st24", "live_multiple", [film_buy, film_find, film_times], "Are there any cartoon films in 3D showing in Fremont?",
         [G(film_find, city="Fremont, CA", genre="Animation", screening="3d")]),
       "live_multiple_411-141-0", "short request, answer with a call: 'cartoon' = 'Animation', '3D' = '3d', city as 'Fremont, CA'"),
]
