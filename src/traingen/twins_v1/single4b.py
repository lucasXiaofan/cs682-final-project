"""Single-turn twins, batch 4b (2026-11-30): value_surface_form parents (live-style hotel/weather/payment schemas). The user words a
value differently from what the schema wants (a star word for an enum string, a misspelled state, a slashed date, a country code,
'my bank' for a payment method, a non-English city). Same number of tools and same schema style as each parent; new domains."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."
CS = "in the format of 'City, State', such as 'Austin, TX' or 'Boise, ID'"
DC = "dontcare"
STARS = ["1", "2", "3", "4", "5", DC]
ROOMS = ["1", "2", "3", DC]


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- live_multiple_602-158-8: 'Nairobi, Kenya' country place; '4-star' is the string '4'; a search, not a reservation; 2 tools
spa_res = F("Spas_4_ReserveSpa", "Reserve rooms at a selected spa resort for given dates." + PY,
            venue_name=P("string", "The name of the spa resort."), check_in_date=P("string", "The check-in date, in the format 'YYYY-MM-DD'."),
            stay_length=P("integer", "The length of the stay, in number of days."),
            location=P("string", f"The city or town where the resort is located, {CS}."),
            number_of_rooms=P("string", "The number of rooms to reserve.", enum=ROOMS, default=DC))
spa_find = F("Spas_4_SearchSpa", "Search for spa resorts based on specified criteria in a desired location." + PY,
             location=P("string", f"The city or town where the resort is located, {CS}."),
             star_rating=P("string", "The star rating of the resort (1 to 5 stars). Select 'dontcare' if there is no preference.", enum=STARS, default=DC),
             pool_access=P("boolean", "Indicates whether the resort must have a pool. Select 'true' for resorts with a pool.", default=False),
             number_of_rooms=P("string", "The number of rooms to reserve. Can be a positive integer or 'dontcare'.", enum=ROOMS, default=DC))

# ---- live_multiple_603-158-9: 'five-star' in words is the string '5'; city + state; 2 tools
gym_join = F("Gyms_4_JoinGym", "Start a membership at a selected gym for given dates." + PY,
             gym_name=P("string", "The name of the gym."), start_date=P("string", "The first day, in the format 'YYYY-MM-DD'."),
             months=P("integer", "The length of the membership, in number of months."),
             location=P("string", f"The city or town where the gym is located, {CS}."),
             number_of_classes=P("string", "The number of weekly classes to include.", enum=ROOMS, default=DC))
gym_find = F("Gyms_4_SearchGym", "Search for gyms based on specified criteria in a desired location." + PY,
             location=P("string", f"The city or town where the gym is located, {CS}."),
             star_rating=P("string", "The star rating of the gym (1 to 5 stars). Select 'dontcare' if there is no preference.", enum=STARS, default=DC),
             has_pool=P("boolean", "Indicates whether the gym must have a pool. Select 'true' for gyms with a pool.", default=False),
             number_of_classes=P("string", "The number of weekly classes wanted. Can be a positive integer or 'dontcare'.", enum=ROOMS, default=DC))

# ---- live_multiple_604-158-10: the state is misspelled ('minnesotta'); it must be written 'Duluth, MN'; 2 tools
camp_res = F("Camps_4_ReserveSite", "Reserve sites at a selected campground for given dates." + PY,
             campground_name=P("string", "The name of the campground."), arrival_date=P("string", "The arrival date, in the format 'YYYY-MM-DD'."),
             nights=P("integer", "The length of the stay, in number of nights."),
             location=P("string", f"The city or town where the campground is located, {CS}."),
             number_of_sites=P("string", "The number of sites to reserve.", enum=ROOMS, default=DC))
camp_find = F("Camps_4_SearchCamp", "Search for campgrounds based on specified criteria in a desired location." + PY,
              location=P("string", f"The city or town where the campground is located, {CS}."),
              star_rating=P("string", "The star rating of the campground (1 to 5 stars). Select 'dontcare' if there is no preference.", enum=STARS, default=DC),
              rv_hookups=P("boolean", "Indicates whether RV hookups are required. Select 'true' for campgrounds with hookups.", default=False),
              number_of_sites=P("string", "The number of sites wanted. Can be a positive integer or 'dontcare'.", enum=ROOMS, default=DC))

# ---- live_multiple_606-158-12: a foreign city; '5-star' string; 'allows pets' boolean True; 'three' -> '3'; 2 tools
chalet_res = F("Chalets_4_ReserveChalet", "Reserve rooms at a selected chalet for given dates." + PY,
               chalet_name=P("string", "The name of the chalet."), check_in_date=P("string", "The check-in date, in the format 'YYYY-MM-DD'."),
               stay_length=P("integer", "The length of the stay, in number of days."),
               location=P("string", f"The city or town where the chalet is located, {CS}."),
               number_of_rooms=P("string", "The number of rooms to reserve.", enum=ROOMS, default=DC))
chalet_find = F("Chalets_4_SearchChalet", "Search for chalets based on specified criteria in a desired location." + PY,
                location=P("string", f"The city or town where the chalet is located, {CS}."),
                star_rating=P("string", "The star rating of the chalet (1 to 5 stars). Select 'dontcare' if there is no preference.", enum=STARS, default=DC),
                pets_allowed=P("boolean", "Indicates whether pets are allowed. Select 'true' for chalets that allow pets.", default=False),
                number_of_rooms=P("string", "The number of rooms wanted. Can be a positive integer or 'dontcare'.", enum=ROOMS, default=DC))

# ---- live_multiple_678-163-3: the slashed date '2025/11/7' becomes '2025-11-07'; city + state; 3 tools
bike_res = F("Bikes_2_ReserveBike", "Reserves a bike for a specified pick-up address, accommodating the requested number of helmets and the "
             "bike type." + PY,
             pickup=P("string", "The pick-up address, formatted as 'Street, City, State, Zip'."),
             helmets=P("integer", "The number of helmets to include.", enum=[1, 2, 3, 4]),
             bike_type=P("string", "The type of bike desired.", enum=["City", "Road", "Electric"]))
exh_find = F("Museums_1_FindExhibits", "Browse exhibits in a specified city, filtering by entry fee, theme and suitability for children." + PY,
             location=P("string", f"City or town where the exhibit is located, {CS}."),
             free_entry=P("string", "Flag indicating whether the exhibit has free entry.", enum=["True", "False", DC], default=DC),
             theme=P("string", "Theme of the exhibit.", enum=["Art", "Science", "History", DC], default=DC),
             good_for_kids=P("string", "Flag indicating whether the exhibit is suitable for children.", enum=["True", "False", DC], default=DC))
tide_get = F("Tides_1_GetTides", "Retrieves the tide times and heights for a specified coastal city on a given date." + PY,
             harbor=P("string", "The name of the coastal city for which to retrieve tide data, such as 'Portland, ME'."),
             on_date=P("string", "The date for which to retrieve the tides, in the format 'YYYY-MM-DD'. If not specified, the current date is used.", default="today"))

# ---- live_multiple_679-163-4: 'the 3rd of april 2026' becomes '2026-04-03'; a foreign city; 3 tools
scoot_res = F("Scooters_2_RentScooter", "Rents a scooter for a specified pick-up address, accommodating the requested number of riders and the "
              "scooter class." + PY,
              pickup=P("string", "The pick-up address, formatted as 'Street, City, State, Zip'."),
              riders=P("integer", "The number of riders.", enum=[1, 2]),
              scooter_class=P("string", "The class of scooter desired.", enum=["Eco", "Standard", "Sport"]))
park_find = F("Parks_1_FindParks", "Browse parks in a specified city, filtering by entry fee, features and suitability for dogs." + PY,
              location=P("string", f"City or town where the park is located, {CS}."),
              free_entry=P("string", "Flag indicating whether the park has free entry.", enum=["True", "False", DC], default=DC),
              feature=P("string", "Main feature of the park.", enum=["Lake", "Forest", "Garden", DC], default=DC),
              dogs_allowed=P("string", "Flag indicating whether dogs are allowed.", enum=["True", "False", DC], default=DC))
aqi_get = F("AirQuality_1_GetAqi", "Retrieves the air quality index for a specified city on a given date." + PY,
            town=P("string", "The name of the city for which to retrieve air quality data, such as 'New York, NY'."),
            on_date=P("string", "The date for which to retrieve the index, in the format 'YYYY-MM-DD'. If not specified, the current date is used.", default="today"))

# ---- live_multiple_681-163-6: 'Auckland, New Zealand' is written with its country; 3 tools
taxi3 = F("Taxi_3_CallTaxi", "Calls a taxi to a specified address, accommodating the requested number of seats and the taxi type." + PY,
          address=P("string", "The destination address, formatted as 'Street, City, State, Zip'."),
          seats=P("integer", "The number of seats to reserve.", enum=[1, 2, 3, 4]),
          taxi_type=P("string", "The type of taxi desired.", enum=["Shared", "Regular", "Premium"]))
trail_find = F("Hikes_1_FindTrails", "Browse trails in a specified city, filtering by entry fee, difficulty and suitability for dogs." + PY,
               location=P("string", f"City or town near the trail, {CS}."),
               free_entry=P("string", "Flag indicating whether the trail has free entry.", enum=["True", "False", DC], default=DC),
               difficulty=P("string", "Difficulty of the trail.", enum=["Easy", "Moderate", "Hard", DC], default=DC),
               dogs_allowed=P("string", "Flag indicating whether dogs are allowed.", enum=["True", "False", DC], default=DC))
surf_get = F("Surf_1_GetConditions", "Retrieves the wind and wave conditions for a specified coastal city on a given date." + PY,
             coast_city=P("string", "The name of the coastal city for which to retrieve conditions, such as 'San Diego, CA'."),
             for_date=P("string", "The date for which to retrieve the conditions, in the format 'YYYY-MM-DD'. If not specified, the current date is used.", default="today"))

# ---- live_multiple_740-168-2: 'send ... from my bank' is MakePayment with 'bank transfer'; "Arjun's account" is 'Arjun'; 5 tools
tab_req = F("Tab_1_RequestRepayment", "Initiates a repayment request from a specified contact or account." + PY,
            payer=P("string", "The name or identifier of the contact or account asked to pay."),
            amount=P("float", "The monetary value to be requested in USD."),
            hidden=P("boolean", "Indicates if the request should be hidden from the shared feed.", default=False))
tab_send = F("Tab_1_SendFunds", "This function allows a user to send money to a friend or contact." + PY,
             funding_source=P("string", "The source of money used for the transfer.", enum=["wallet balance", "bank transfer", "visa card"]),
             amount=P("float", "The amount of money to send, specified in USD."),
             recipient=P("string", "The name or account identifier of the contact who receives the money."),
             hidden=P("boolean", "Whether the transfer is hidden from the shared feed (true) or visible (false).", default=False))
ferry_book = F("Ferry_1_BookSailing", "Reserve seats for a ferry sailing by providing travel details." + PY,
               _from=P("string", f"Departure port city, {CS}."), to=P("string", f"Arrival port city, {CS}."),
               sail_date=P("string", "Date of the sailing, in the format of 'MM/DD/YYYY'."),
               departure_time=P("string", "Time of departure, in 24-hour format 'HH:MM'."),
               number_of_adults=P("integer", "Number of adults to reserve seats for."),
               flex_fare=P("boolean", "Whether to add a flexible fare to the reservation.", default=False))
ferry_find = F("Ferry_1_FindSailings", "Finds available ferry sailings to a specified destination on a given date." + PY,
               _from=P("string", f"Departure port city, {CS}."), to=P("string", f"Arrival port city, {CS}."),
               sail_date=P("string", "Date of the sailing, in the format 'MM/DD/YYYY' (e.g., '04/25/2025')."),
               number_of_adults=P("integer", "Number of adults to reserve seats for.", default=1))
wind_get = F("Wind_1_GetWind", "Retrieve the current or historical wind conditions for a specified city." + PY,
             place=P("string", "The name of the city, in the format 'City, State'."),
             day=P("string", "The date for the wind report, in the format 'YYYY-MM-DD'.", default="today"))

# ---- live_multiple_796-175-2: only a city is named: city + state, date left at its default; 5 tools
shop_find = F("Shops_2_FindShopByArea", "Search for a retail unit to rent or buy in a specified city, filtered by size and features." + PY,
              area=P("string", f"The city where the unit is located, {CS}."),
              intent=P("string", "Whether the user wants to rent or buy the unit.", enum=["rent", "buy"]),
              floor_area=P("integer", "The desired floor area in square metres."),
              frontage=P("integer", "The desired street frontage in metres."),
              has_loading_dock=P("string", "Preference for a loading dock.", enum=["True", "False", DC], default=DC),
              has_parking=P("string", "Preference for parking.", enum=["True", "False", DC], default=DC))
shop_view = F("Shops_2_ScheduleViewing", "Schedule a viewing of a retail unit on a specific date." + PY,
              property_name=P("string", "The official name of the unit or building to be viewed."),
              view_date=P("string", "The desired date for the viewing, in the format of 'YYYY-MM-DD'."),
              visitor_count=P("integer", "The number of people attending.", default=1),
              step_free=P("boolean", "Whether the visitor requires step-free access.", default=False))
scoot_avail = F("Scooters_3_GetAvailable", "Discover scooters available for rent in a specified location and period." + PY,
                city=P("string", f"City where the scooter is required, {CS}."),
                start_date=P("string", "The start date of the rental, in the format 'YYYY-MM-DD'."),
                pickup_time=P("string", "The time of day of pick-up, in 24-hour format 'HH:MM'."),
                end_date=P("string", "The end date of the rental, in the format 'YYYY-MM-DD'."),
                model=P("string", "Preferred scooter model.", enum=["Step", "Cruiser", "Cargo", DC], default=DC))
scoot_res = F("Scooters_3_Reserve", "Make a scooter reservation, selecting the model and the insurance." + PY,
              pickup_location=P("string", f"The location of pick-up, {CS}."),
              start_date=P("string", "The start date of the rental, in the format 'YYYY-MM-DD'."),
              pickup_time=P("string", "The pick-up time on the start date, in 24-hour format 'HH:MM'."),
              end_date=P("string", "The end date of the rental, in the format 'YYYY-MM-DD'."),
              model=P("string", "The model to reserve.", enum=["Step", "Cruiser", "Cargo"]),
              add_insurance=P("boolean", "Whether to purchase additional insurance for the rental."))
pollen_get = F("Pollen_1_GetPollen", "Retrieves the current or historical pollen levels for a specified city." + PY,
               town_name=P("string", "The name of the city for which to retrieve pollen data, in the format of 'City, State'."),
               day=P("string", "The date for the pollen query, in the format 'YYYY-MM-DD'. If omitted, today is used.", default="today"))

# ---- live_multiple_801-175-7: 'right now' leaves date at its default; 'Lima, Peru' needs its country; 5 tools
office_find = F("Offices_2_FindOfficeByArea", "Search for an office to rent or buy in a specified city, filtered by size and features." + PY,
                area=P("string", f"The city where the office is located, {CS}."),
                intent=P("string", "Whether the user wants to rent or buy the office.", enum=["rent", "buy"]),
                desks=P("integer", "The number of desks needed."),
                meeting_rooms=P("integer", "The number of meeting rooms needed."),
                has_lift=P("string", "Preference for a lift.", enum=["True", "False", DC], default=DC),
                has_parking=P("string", "Preference for parking.", enum=["True", "False", DC], default=DC))
office_tour = F("Offices_2_ScheduleTour", "Schedule a tour of an office on a specific date." + PY,
                property_name=P("string", "The official name of the office or building to be toured."),
                tour_date=P("string", "The desired date for the tour, in the format of 'YYYY-MM-DD'."),
                visitor_count=P("integer", "The number of people attending.", default=1),
                step_free=P("boolean", "Whether the visitor requires step-free access.", default=False))
bike_avail = F("Bikes_3_GetAvailable", "Discover bikes available for rent in a specified location and period." + PY,
               city=P("string", f"City where the bike is required, {CS}."),
               start_date=P("string", "The start date of the rental, in the format 'YYYY-MM-DD'."),
               pickup_time=P("string", "The time of day of pick-up, in 24-hour format 'HH:MM'."),
               end_date=P("string", "The end date of the rental, in the format 'YYYY-MM-DD'."),
               style=P("string", "Preferred bike style.", enum=["Commuter", "Mountain", "Tandem", DC], default=DC))
bike_hold = F("Bikes_3_Hold", "Make a bike reservation, selecting the style and the insurance." + PY,
              pickup_location=P("string", f"The location of pick-up, {CS}."),
              start_date=P("string", "The start date of the rental, in the format 'YYYY-MM-DD'."),
              pickup_time=P("string", "The pick-up time on the start date, in 24-hour format 'HH:MM'."),
              end_date=P("string", "The end date of the rental, in the format 'YYYY-MM-DD'."),
              style=P("string", "The style to reserve.", enum=["Commuter", "Mountain", "Tandem"]),
              add_insurance=P("boolean", "Whether to purchase additional insurance for the rental."))
uv_get = F("UV_1_GetUvIndex", "Retrieves the current or historical ultraviolet index for a specified city." + PY,
           location_name=P("string", "The name of the city for which to retrieve the index, in the format of 'City, State' or 'City, Country'."),
           query_date=P("string", "The date for the query, in the format 'YYYY-MM-DD'. If omitted, today is used.", default="today"))

# ---- live_parallel_0-0-0: a non-English request names two cities; the calls use their English names with the country; 1 tool
air_now = F("read_air_index", "Retrieves the current air quality index for a specified city." + PY,
            location=P("string", "The location for which to get the air quality, in the format of 'City, State' for the US or 'City, Country' elsewhere, "
                                 "such as 'Denver, CO' or 'Lyon, France'."),
            standard=P("string", "The index standard to report in.", enum=["us", "eu"], default="us"))

# ---- live_simple_117-73-0: the command word is not part of the value: only the text to flip is passed
flip = F("flip_value", "Flips the given input, returning its mirror image or opposite." + PY,
         input_value=P("string", "The value to be flipped. Can be a string, boolean, or number."))

TASKS = [
    tw(A("st212", "live_multiple", [spa_res, spa_find], "Find a 4-star spa resort in Marrakech, Morocco.",
         [G(spa_find, location=alt("Marrakech, MA", "Marrakech, Morocco"), star_rating="4")]),
       "live_multiple_602-158-8", "a search, not a reservation; '4-star' is the string '4'; the foreign city is written with its country"),
    tw(A("st213", "live_multiple", [gym_join, gym_find], "Can you find me a five-star gym in Phoenix?",
         [G(gym_find, location="Phoenix, AZ", star_rating="5")]),
       "live_multiple_603-158-9", "'five-star' in words is the string '5'; the city needs its state"),
    tw(A("st214", "live_multiple", [camp_res, camp_find], "Search for a campground in Duluth in minnesotta for my upcoming trip?",
         [G(camp_find, location="Duluth, MN")]),
       "live_multiple_604-158-10", "the misspelled state 'minnesotta' is written as the abbreviation 'MN'; no other filter is asked for"),
    tw(A("st215", "live_multiple", [chalet_res, chalet_find],
         "Search for a 5-star chalet in Zermatt, Switzerland that allows pets and has three rooms available?",
         [G(chalet_find, location=alt("Zermatt, Switzerland", "Zermatt, CH"), star_rating="5", pets_allowed=True, number_of_rooms="3")]),
       "live_multiple_606-158-12", "'allows pets' is the boolean True; '5-star' and 'three rooms' are the strings '5' and '3'; the foreign city keeps its country"),
    tw(A("st216", "live_multiple", [bike_res, exh_find, tide_get], "Hey, what are the tide times going to be in Savannah on 2025/11/7?",
         [G(tide_get, harbor="Savannah, GA", on_date="2025-11-07")]),
       "live_multiple_678-163-3", "the slashed date '2025/11/7' is written '2025-11-07'; the city needs its state"),
    tw(A("st217", "live_multiple", [scoot_res, park_find, aqi_get],
         "Could you tell me the air quality in Nairobi, Kenya on the 3rd of april 2026? today is 2026.11.30",
         [G(aqi_get, town=alt("Nairobi, KE", "Nairobi, Kenya"), on_date="2026-04-03")]),
       "live_multiple_679-163-4", "the date in words is '2026-04-03' (not derived from today); the foreign city is written with its country"),
    tw(A("st218", "live_multiple", [taxi3, trail_find, surf_get],
         "Can you tell me if it's going to be windy in Auckland, New Zealand on 2026-02-09?",
         [G(surf_get, coast_city=alt("Auckland, NZ", "Auckland, New Zealand"), for_date="2026-02-09")]),
       "live_multiple_681-163-6", "the conditions tool, not the taxi or trail tools; the foreign city is written with its country"),
    tw(A("st219", "live_multiple", [tab_req, tab_send, ferry_book, ferry_find, wind_get],
         "Please send $85 to Arjun's account from my bank and keep it hidden from the feed?",
         [G(tab_send, funding_source="bank transfer", amount=85.0, recipient="Arjun", hidden=True)]),
       "live_multiple_740-168-2", "sending, not requesting; 'from my bank' is the enum 'bank transfer'; 'Arjun's account' is the name 'Arjun'; 'hidden' is True"),
    tw(A("st220", "live_multiple", [shop_find, shop_view, scoot_avail, scoot_res, pollen_get], "I need to know the pollen level in Sedona.",
         [G(pollen_get, town_name="Sedona, AZ")]),
       "live_multiple_796-175-2", "only a city is named: it needs its state, and date stays at its default"),
    tw(A("st221", "live_multiple", [office_find, office_tour, bike_avail, bike_hold, uv_get], "What's the UV index right now in Lima, Peru?",
         [G(uv_get, location_name=alt("Lima, PE", "Lima, Peru"))]),
       "live_multiple_801-175-7", "'right now' is no date: leave date at its default; the foreign city is written with its country"),
    tw(A("st222", "live_parallel", [air_now], "札幌と福岡の現在の大気質はどうですか？",
         [G(air_now, location=alt("Sapporo, Japan", "Sapporo, JP")), G(air_now, location=alt("Fukuoka, Japan", "Fukuoka, JP"))]),
       "live_parallel_0-0-0", "a non-English request: the city names are written in English with their country, one call per city"),
    tw(A("st223", "live_simple", [flip], "Flip good morning",
         [G(flip, input_value="good morning")]),
       "live_simple_117-73-0", "the command word 'Flip' is not part of the value: only 'good morning' is passed"),
]
