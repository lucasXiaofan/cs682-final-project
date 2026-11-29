"""Functions for the v4 single-turn tasks (Claude Code). New names; leak-checked against all of BFCL V4 by validate_tasks.
Near-miss tools (NM_*) are shared by a near-miss abstain task (new_b) and its contrastive sibling call task (new_a)."""
from ..tasks_v2.helpers import F, P

# -------------------------------------------------------------- near miss, single tool (irrelevance) + simple_python sibling
kraut = F("sauerkraut_salt_grams", "Grams of salt to add to shredded cabbage for a sauerkraut batch.",
          cabbage_kg=P("float", "Weight of the shredded cabbage in kilograms."),
          salt_pct=P("float", "Salt as a percent of the cabbage weight.", default=2.0))
rope = F("rope_breaking_load_kn", "Minimum breaking load in kilonewtons of a new rope of a given diameter and fiber.",
         diameter_mm=P("float", "Rope diameter in millimeters."),
         fiber=P("string", "Rope fiber.", enum=["nylon", "polyester", "dyneema"]))

# -------------------------------------------------------------- near miss, several tools (live_irrelevance) + live_multiple sibling
bike_dock = F("bikeshare.dock_availability", "Free bikes and empty docks at a bike-share station right now.",
              station=P("string", "Station name."))
bike_start = F("bikeshare.start_rental", "Unlocks a bike at a bike-share station and starts a rental.",
               station=P("string", "Station name."), bike_type=P("string", "Bike type.", enum=["classic", "electric"]))
wx_hourly = F("weather.hourly_forecast", "Hour-by-hour forecast for a city for the next 24 hours.", city=P("string", "City name."))

mus_tix = F("museum.buy_tickets", "Buys timed-entry tickets for a museum visit.",
            museum=P("string", "Museum name."), date=P("string", "Visit date YYYY-MM-DD."),
            adults=P("integer", "Number of adult tickets."), children=P("integer", "Number of child tickets.", default=0))
mus_hours = F("museum.opening_hours", "Opening hours of a museum for the coming week.", museum=P("string", "Museum name."))
garage = F("parking.find_garage", "Parking garages near a place, with hourly rates.", near=P("string", "Address or landmark."))

rx_status = F("pharmacy.refill_status", "Status of a prescription refill order.", rx_number=P("string", "Prescription number."))
rx_move = F("pharmacy.transfer_prescription", "Moves a prescription to another store of the chain.",
            rx_number=P("string", "Prescription number."), to_store=P("string", "Store name or street."))
rx_hours = F("pharmacy.store_locator", "Pharmacy stores near a zip code.", zip_code=P("string", "Five-digit zip code."))

k_timer = F("kitchen.start_timer", "Starts a named kitchen timer.", minutes=P("integer", "Timer length in minutes."),
            label=P("string", "Name shown on the timer.", default="timer"))
k_scale = F("recipes.scale_recipe", "Rescales a saved recipe to a number of servings.",
            recipe_name=P("string", "Name of the saved recipe."), servings=P("integer", "Servings wanted."))
k_list = F("groceries.add_to_list", "Adds an item to the shared grocery list.", item=P("string", "Item name."),
           quantity=P("integer", "How many.", default=1))

cs_reserve = F("carshare.reserve_vehicle", "Reserves a car-share vehicle for a start time and a number of hours.",
               vehicle_type=P("string", "Vehicle type.", enum=["compact", "sedan", "van"]),
               start=P("string", "Start as YYYY-MM-DD HH:MM."), hours=P("integer", "Reservation length in hours."))
cs_end = F("carshare.end_trip", "Ends an active car-share trip.", trip_id=P("string", "Trip id."))
fuel_near = F("fuel.nearest_stations", "Fuel stations close to a location, with prices.", location=P("string", "Address or area."))

sch_lunch = F("school.lunch_menu", "Lunch menu at a school on a date.", school=P("string", "School name."),
              date=P("string", "Date YYYY-MM-DD."))
sch_absent = F("school.report_absence", "Reports a student absent for a day.", student_name=P("string", "Student's first name."),
               date=P("string", "Date YYYY-MM-DD."), reason=P("string", "Short reason."))
bus_eta = F("transit.route_eta", "Minutes until the next bus of a route at a stop.", route=P("string", "Route number."),
            stop=P("string", "Stop name."))

# -------------------------------------------------------------- ask: a fitting tool, a required value missing from the request
paint = F("paint_liters_needed", "Liters of wall paint for a wall area and number of coats.",
          wall_area_m2=P("float", "Total wall area in square meters."), coats=P("integer", "Number of coats.", default=2))
tipsplit = F("bill_split_with_tip", "Each person's share of a restaurant bill including tip.",
             bill_total=P("float", "Bill before tip."), people=P("integer", "Number of people."),
             tip_pct=P("float", "Tip in percent.", default=15.0))
seeds = F("raised_bed_plant_count", "How many plants fit in a rectangular raised bed at a spacing.",
          bed_length_m=P("float", "Bed length in meters."), bed_width_m=P("float", "Bed width in meters."),
          spacing_cm=P("float", "Distance between plants in centimeters."))

fs_list = F("files.list_directory", "Lists the files in a folder of the user's drive.", path=P("string", "Folder path."))
fs_usage = F("files.folder_size", "Total size of a folder in megabytes.", path=P("string", "Folder path."))
fl_status = F("flights.live_status", "Departure status and gate of a flight on a date.",
              flight_number=P("string", "Flight number such as BA117."), date=P("string", "Date YYYY-MM-DD."))
ht_search = F("hotels.search_rooms", "Available hotel rooms in a city.", city=P("string", "City."),
              check_in=P("string", "Check-in date YYYY-MM-DD."), nights=P("integer", "Number of nights."))
groom = F("petcare.book_grooming", "Books a grooming appointment for a pet.", pet_name=P("string", "Pet's name."),
          service=P("string", "Service.", enum=["bath", "haircut", "nail trim"]), date=P("string", "Date YYYY-MM-DD."))
petfood = F("petcare.reorder_food", "Reorders a pet food product.", product=P("string", "Product name."),
            bag_kg=P("float", "Bag size in kilograms."))
bk_transfer = F("banking.transfer_funds", "Moves money between two of the user's accounts.",
                source_account=P("string", "Account to take the money from."), target_account=P("string", "Account to put it in."),
                sum_usd=P("float", "Amount in dollars."))
bk_balance = F("banking.account_balance", "Current balance of one of the user's accounts.", account=P("string", "Account name."))
ride_req = F("rides.request_ride", "Requests a ride from a pickup point to a destination.",
             pickup=P("string", "Pickup address."), dropoff=P("string", "Destination."), seats=P("integer", "Seats.", default=1))
ride_fare = F("rides.fare_estimate", "Estimated fare between two places.", pickup=P("string", "Pickup address."),
              dropoff=P("string", "Destination."))
hvac = F("climate.set_zone_temperature", "Sets the target temperature of one heating zone.", zone=P("string", "Zone name."),
         celsius=P("float", "Target in Celsius."))
lamps = F("lighting.switch_room", "Turns all lights of a room on or off.", room=P("string", "Room."), on=P("boolean", "On or off."))
lib_hold = F("library.place_hold", "Places a hold on a library title.", title=P("string", "Book title."),
             card_number=P("string", "Library card number."))
lib_due = F("library.due_dates", "Due dates of the books on a library card.", card_number=P("string", "Library card number."))
rest_book = F("dining.reserve_table", "Reserves a restaurant table.", restaurant=P("string", "Restaurant."),
              date=P("string", "Date YYYY-MM-DD."), time=P("string", "Time HH:MM."), party_size=P("integer", "Guests."))
rest_menu = F("dining.menu", "Today's menu of a restaurant.", restaurant=P("string", "Restaurant."))
pkg_track = F("parcels.track_package", "Tracking events of a parcel.", tracking_number=P("string", "Tracking number."),
              carrier=P("string", "Carrier.", enum=["ups", "fedex", "dhl", "usps"]))
pkg_redirect = F("parcels.redirect_package", "Sends a parcel to a different address.", tracking_number=P("string", "Tracking number."),
                 address=P("string", "New address."))
gym_book = F("fitness.book_class", "Books a spot in a gym class.", class_name=P("string", "Class."),
             date=P("string", "Date YYYY-MM-DD."), time=P("string", "Start time HH:MM."))
gym_cancel = F("fitness.cancel_booking", "Cancels a gym class booking.", booking_id=P("string", "Booking reference."))
