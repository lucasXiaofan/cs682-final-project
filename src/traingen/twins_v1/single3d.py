"""Single-turn twins, batch 3d (2026-11-30): more value_surface_form parents. The user phrases a value in a different surface
form from the schema's: a date in words that must become a timestamp or MM-DD-YYYY, a place with a region name where the
schema wants a country or a bare name, a plural noun where the list wants the singular, a size 'a x b' that must become a list,
a unit per item in a parallel request. Same tool counts and schema styles as the parents; new domains, names and values."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."
CS = "in the format of 'City, State', such as 'Berkeley, CA' or 'Austin, TX'"
CC = "in the format of 'City, State' for the United States or 'City, Country' elsewhere, such as 'Denver, CO' or 'Oslo, Norway'"
DC = "dontcare"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- live_multiple_926-191-14: 'April 8, 2025, 9:15 AM' becomes a timestamp; the district is the bare name; a region id; 2 tools
hm_find = F("get_handymen", "Find handymen based on various criteria such as rating, location, availability and whether they bring "
            "their own tools. Results are returned from the platform's directory." + PY,
            region_id=P("integer", "ID of the region where the handyman works. Example: 1 for Lisbon, 2 for Porto, 3 for Faro, "
                                   "4 for Coimbra, 5 for Braga.", enum=[1, 2, 3, 4, 5]),
            district_name=P("string", "The name of the district where the handyman works. Optional.", default=""),
            skill=P("string", "The main skill of the handyman.", enum=["plumbing", "electrics", "painting", "carpentry"], default="plumbing"),
            available_from=P("string", "The start of the availability period, in the format 'YYYY-MM-DD HH:MM:SS'. Optional.", default=""),
            min_rating=P("float", "The minimum average review rating, on a scale from 1.0 to 5.0. Optional.", default=0.0),
            has_own_tools=P("boolean", "Whether the handyman must bring their own tools. Default is false.", default=False))
hm_view = F("view_handyman_profile", "Retrieve and display the profile of a handyman by their unique identifier." + PY,
            handyman_id=P("integer", "The unique identifier of the handyman."))

# ---- live_multiple_969-210-1: items are singular names and the quantities list aligns with them; the restaurant keeps its address; 2 tools
food_order = F("delivery.order_food", "Place an order on a delivery app, specifying the restaurant and the quantities of the selected "
               "items." + PY,
               outlet=P("string", "The name of the restaurant from which to order food, followed by its address in the format "
                                      "'Name, Street, City, State'."),
               dishes=P("array", "List of selected dish names.", items="string"),
               counts=P("array", "List of counts corresponding to each selected item, aligned by index.", items="integer", default=[]))
food_ride = F("delivery.book_courier", "Book a courier to carry a parcel from a pickup address within a maximum waiting time." + PY,
              pickup=P("string", "The pickup address, in the format 'Address, City, State'."),
              parcel_size=P("string", "The size of the parcel.", enum=["small", "medium", "large"]),
              wait=P("integer", "The maximum time the customer is willing to wait, in minutes."))

# ---- live_parallel_1-0-1: 'Denver, CO and also Seattle': the second city still needs its state; 2 calls of 1 tool
temp = F("get_air_temperature", "Retrieves the current air temperature for a specified city and state." + PY,
         place=P("string", "The place for which to get the temperature, in the format of 'City, State', such as 'San Francisco, CA'."),
         scale=P("string", "The temperature scale of the report.", enum=["celsius", "fahrenheit"], default="fahrenheit"))

# ---- simple_python_383: the hotel name is the name without the word 'hotel'; the room type as written in an enum-less string
room = F("reserve_room", "Reserve a room in a specified hotel." + PY,
         inn_name=P("string", "The name of the hotel."), room_kind=P("string", "The type of room to be reserved."),
         nights=P("integer", "The number of nights to reserve the room for."))

# ---- simple_python_386 / multiple_191: 'July 9, 2025' becomes MM-DD-YYYY; 'sea view' is the view value
stay = F("book_stay", "Book a room in a specific hotel with particular preferences" + PY,
         property_name=P("string", "The name of the hotel."), city=P("string", "The location of the hotel."),
         room_category=P("string", "The type of room preferred."), arrival=P("string", "The starting date of the stay in format MM-DD-YYYY."),
         days=P("integer", "The duration of the stay in days."),
         outlook=P("string", "The preferred view from the room, can be ignored if no preference.", default="No preference"))

# ---- parallel_multiple_43: 'a ft x b ft' becomes a list [a, b]; the shop location is the bare city; the wood is a bare word
furn_info = F("get_furniture_details", "Retrieves details of a piece of furniture, such as its wood and size, from a shop database." + PY,
              shop_location=P("string", "Location of the shop that stocks the piece."), furniture_id=P("integer", "Database ID of the piece."))
furn_price = F("get_furniture_price", "Retrieves the price of a piece of furniture based on size and wood." + PY,
               shop_location=P("string", "Location of the shop that stocks the piece."),
               wood=P("string", "Wood of the piece."), size=P("array", "Dimensions of the piece.", items="integer"))

# ---- live_multiple_454-145-5: 'Edinburgh, Scotland' is written with the country 'UK'; 'no entry fees' = 'True'; 5 tools
poi_find = F("Places_1_FindPlaces", "Retrieves a list of places within a specified city, filtered by entry fee, category and "
             "suitability for children." + PY,
             city=P("string", f"The name of the city or town where places are being searched for, {CC}."),
             free_entry=P("string", "A flag indicating if only places with no entry fee should be listed. 'True' for free, 'False' for "
                                    "paid, or 'dontcare' for no preference.", enum=["True", "False", DC], default=DC),
             kind=P("string", "The category of the place.", enum=["Museum", "Park", "Castle", "Garden", DC], default=DC),
             kid_friendly=P("string", "Indicates whether the place must be suitable for children.", enum=["True", "False", DC], default=DC))
poi_a = F("Taxis_5_HailTaxi", "Hails a taxi to an address for a number of seats." + PY,
          destination=P("string", "The address of the destination."), seats=P("integer", "The number of seats.", enum=[1, 2, 3, 4]))
poi_b = F("Tours_5_BookTour", "Books a guided tour on a date for a number of guests." + PY,
          tour_name=P("string", "The name of the tour."), tour_date=P("string", "The date, in the format 'YYYY-MM-DD'."),
          guests=P("integer", "The number of guests."))
poi_c = F("Tours_5_FindTours", "Finds guided tours in a city." + PY, location=P("string", f"The city, {CC}."),
          theme=P("string", "The theme of the tour.", enum=["History", "Food", "Ghosts", DC], default=DC))
poi_d = F("Passes_5_BuyCityPass", "Buys a city pass for a number of days." + PY,
          city=P("string", f"The city, {CC}."), pass_days=P("integer", "The number of days.", enum=[1, 2, 3]))

# ---- live_simple_88-49-0: 'about 12 ounces' is the enum unit 'ounces' with the amount 12.0; the meal name as the user says it
log_food = F("log_food_item", "Logs a food or drink item with details about the portion size and the meal it is associated with." + PY,
             item_name=P("string", "The name of the food to log."),
             amount=P("float", "The amount of the food item that was consumed, in the specified unit."),
             unit=P("string", "The unit of measure for the portion amount. Choose a unit suitable for the item.",
                            enum=["grams", "ounces", "pieces", "cups", "tablespoons"], default="grams"),
             meal=P("string", "The name of the meal with which the food item is associated."))

# ---- simple_python_395: the reference place keeps its city abbreviation; the radius is the integer 1
dock = F("bike_dock.find_nearest", "Locate the nearest bike-share dock based on a specific location and radius." + PY,
         location=P("string", "The reference location e.g. Central Park, NY"),
         radius=P("integer", "The maximum distance from the location in miles. Default is 1"),
         network=P("string", "The bike-share network. Default is 'public'.", default="public"))

# ---- parallel_151: the unit is derived per item from 'in their respective units'
box = F("geometry.volume_box", "Calculate the volume of a box." + PY,
        length=P("integer", "The length of the box."), width=P("integer", "The width of the box."),
        height=P("integer", "The height of the box."),
        unit=P("string", "The measurement unit for the volume. Defaults to cubic meters", default="cubic meters"))

# ---- parallel_186: one call per item, each with its own duration; 'the Pacific Northwest region' is the region 'Pacific Northwest'
carbon = F("calculate_carbon_savings", "Calculate potential carbon dioxide emissions saved by switching to a cleaner way of travelling." + PY,
           travel_mode=P("string", "Type of the cleaner travel mode."),
           usage_duration=P("integer", "Usage duration in months."),
           region=P("string", "The region where you travel.", default="West"))

# ---- multiple_136: a bare city plus its state; an unspecified kind of rate; 2 tools
rate = F("get_unemployment_rate", "Retrieve the official unemployment rate of a city." + PY,
         city=P("string", "The name of the city."), state=P("string", "The state where the city is located."),
         sector=P("string", "Optional. The sector of the economy. Default ''", default=""),
         year=P("integer", "Optional. The year for the rate data. Defaults to 2024", default=2024))
chess = F("chess_game_winner", "Identify the winner in a chess game based on the moves." + PY,
          players=P("array", "Names of the players in a list.", items="string"),
          moves=P("dict", "An object containing the player name as key and the moves as values."),
          variant=P("string", "Type of chess game. Defaults to 'standard'.", default="standard"))

TASKS = [
    tw(A("st136", "live_multiple", [hm_find, hm_view],
         "Find a handyman who does plumbing in Porto, Boavista district, available on April 8, 2025, 9:15 AM, and who brings their own tools.",
         [G(hm_find, region_id=2, district_name="Boavista", skill="plumbing", available_from="2025-04-08 09:15:00", has_own_tools=True)]),
       "live_multiple_926-191-14", "'April 8, 2025, 9:15 AM' becomes '2025-04-08 09:15:00'; the district is the bare name; Porto is region 2"),
    tw(A("st137", "live_multiple", [food_order, food_ride],
         "Can you place an order at Joe's Pizza, 45 Elm Street, Austin, TX for three margherita pizzas and two garlic breads?",
         [G(food_order, outlet="Joe's Pizza, 45 Elm Street, Austin, TX",
            dishes=alt(["margherita pizza", "garlic bread"], ["margherita pizzas", "garlic breads"], ["pizza", "garlic bread"]),
            counts=[3, 2])]),
       "live_multiple_969-210-1", "items and quantities are two aligned lists: names in the singular, then [3, 2]; the restaurant keeps its address"),
    tw(A("st138", "live_parallel", [temp], "Could you tell me the current air temperature in Denver, CO and also in Seattle?",
         [G(temp, place="Denver, CO", scale=alt("", "fahrenheit")), G(temp, place="Seattle, WA", scale=alt("", "fahrenheit"))]),
       "live_parallel_1-0-1", "two calls; the second city, written without its state, still needs one: 'Seattle, WA'"),
    tw(A("st139", "simple_python", [room], "I would like to reserve a double room for three nights at the Grand Budapest hotel.",
         [G(room, inn_name=alt("Grand Budapest", "The Grand Budapest", "Grand Budapest Hotel", "The Grand Budapest Hotel"),
            room_kind=alt("Double", "double"), nights=3)]),
       "simple_python_383", "the hotel name drops the word 'hotel' as written by the user; 'three nights' is 3"),
    tw(A("st140", "simple_python", [stay], "Book a deluxe room in Hotel Aurora, Reykjavik, with a sea view for 4 days starting from July 9, 2025.",
         [G(stay, property_name="Hotel Aurora", city=alt("Reykjavik", "Reykjavik, Iceland"), room_category=alt("deluxe", "Deluxe"),
            arrival="07-09-2025", days=4, outlook=alt("sea view", "sea"))]),
       "simple_python_386", "'July 9, 2025' becomes the schema's MM-DD-YYYY: '07-09-2025'"),
    tw(A("st141", "parallel", [furn_info, furn_price],
         "What is the average price of a 3 ft x 2 ft oak table in the Leeds shop and a 5 ft x 4 ft pine bookshelf in the Bristol shop?",
         [G(furn_price, shop_location="Leeds", wood="oak", size=[3, 2]), G(furn_price, shop_location="Bristol", wood="pine", size=[5, 4])]),
       "parallel_multiple_43", "'3 ft x 2 ft' becomes the list [3, 2]; the shop value is the bare city name; two calls of the price tool"),
    tw(A("st142", "live_multiple", [poi_find, poi_a, poi_b, poi_c, poi_d],
         "Which parks in Edinburgh, Scotland are good for kids and cost nothing to enter?",
         [G(poi_find, city=alt("Edinburgh, UK", "Edinburgh, United Kingdom"), free_entry="True", kind="Park", kid_friendly="True")]),
       "live_multiple_454-145-5", "'Scotland' is not the country: the location is 'Edinburgh, UK'; 'no entry fees' is the string 'True'"),
    tw(A("st143", "live_simple", [log_food], "I just had a big mug of hot cocoa as my evening snack. Could you log that I drank about 12 ounces of hot cocoa?",
         [G(log_food, item_name="hot cocoa", amount=12.0, unit="ounces", meal=alt("snack", "evening snack"))]),
       "live_simple_88-49-0", "the amount is the float 12.0 with the enum unit 'ounces'; the meal is 'snack'"),
    tw(A("st144", "simple_python", [dock], "Find the nearest bike-share dock within 1 mile of Millennium Park in Chicago.",
         [G(dock, location=alt("Millennium Park, IL", "Millennium Park, Chicago", "Millennium Park, Chicago, IL"), radius=1, network=alt("", "public"))]),
       "simple_python_395", "the location keeps the park and its city; the radius is the integer 1"),
    tw(A("st145", "parallel", [box], "Can you help me work out the volume of three boxes? The first is 2 meters long, 3 meters wide and 4 "
         "meters high. The second is 5 feet long, 6 feet wide and 7 feet high. The third is 10 inches long, 12 inches wide and 14 "
         "inches high. I would like the volume of each box in its own units.",
         [G(box, length=2, width=3, height=4, unit=alt("cubic meters", "m^3", "")),
          G(box, length=5, width=6, height=7, unit=alt("cubic feet", "ft^3")),
          G(box, length=10, width=12, height=14, unit=alt("cubic inches", "in^3"))]),
       "parallel_151", "the unit is derived per call from 'its own units': cubic meters, cubic feet, cubic inches"),
    tw(A("st146", "parallel", [carbon], "How much carbon dioxide would I save by commuting by electric car for 18 months and by bicycle for 6 "
         "months in the Pacific Northwest region of the United States?",
         [G(carbon, travel_mode=alt("electric car", "electric"), usage_duration=18, region=alt("Pacific Northwest", "Pacific Northwest region")),
          G(carbon, travel_mode=alt("bicycle", "bike", "cycling"), usage_duration=6, region=alt("Pacific Northwest", "Pacific Northwest region"))]),
       "parallel_186", "one call per travel mode, each with its own duration; the region is 'Pacific Northwest'"),
    tw(A("st147", "multiple", [rate, chess], "Provide me the official unemployment rate for the manufacturing sector in Detroit in 2019.",
         [G(rate, city="Detroit", state=alt("Michigan", "MI"), sector=alt("manufacturing", "Manufacturing"), year=2019)]),
       "multiple_136", "the state is not in the request: it must be added ('Michigan'); the sector and the year are filled"),
]
