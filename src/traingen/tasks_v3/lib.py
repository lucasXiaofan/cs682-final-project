"""Function library for the v3 single-turn tasks (types A and B). Written by Claude Code; new domains, no function shared
with tasks_v2. Names and parameter sets are checked against all of BFCL V4 by validate_tasks (leak check).
"""
from ..tasks_v2.helpers import F, P

# ================================================================================================ utility / science (non-live)
bread = F("bread_hydration_percent", "Dough hydration as a percent of flour weight.",
          flour_g=P("float", "Flour in grams."),
          water_g=P("float", "Water in grams."),
          milk_g=P("float", "Milk in grams, counted at 87% water.", default=0.0))
bmr = F("basal_metabolic_rate", "Resting daily energy need (Mifflin-St Jeor) in kcal.",
        weight_kg=P("float", "Body weight in kilograms."),
        height_cm=P("float", "Height in centimeters."),
        age_years=P("integer", "Age in years."),
        sex=P("string", "Sex used by the formula.", enum=["female", "male"]))
pace = F("running_pace_split", "Pace per kilometer for a running distance and finish time.",
         distance_km=P("float", "Race distance in kilometers."),
         finish_time=P("string", "Finish time as H:MM:SS or MM:SS."))
gearratio = F("gear_inches", "Gear inches of a bicycle drivetrain.",
              chainring=P("integer", "Front chainring teeth."),
              sprocket=P("integer", "Rear sprocket teeth."),
              wheel_diameter_in=P("float", "Wheel diameter in inches.", default=27.0))
concrete = F("concrete_bags_needed", "Number of premix concrete bags for a rectangular slab.",
             length_m=P("float", "Slab length in meters."),
             width_m=P("float", "Slab width in meters."),
             depth_cm=P("float", "Slab depth in centimeters."),
             bag_kg=P("integer", "Bag size in kilograms.", enum=[20, 25, 40], default=25))
pool = F("pool_chlorine_dose", "Grams of chlorine granules to raise a pool's free chlorine level.",
         volume_liters=P("float", "Pool volume in liters."),
         current_ppm=P("float", "Current free chlorine in ppm."),
         target_ppm=P("float", "Target free chlorine in ppm."),
         product_strength_pct=P("float", "Available chlorine of the product, percent.", default=65.0))
cookie = F("baking_time_adjust", "Adjusted oven time when changing the baking temperature.",
           original_minutes=P("integer", "Time at the recipe temperature."),
           original_temp_c=P("integer", "Recipe temperature in Celsius."),
           new_temp_c=P("integer", "Temperature you will bake at."))
fuel = F("trip_fuel_cost", "Fuel cost of a road trip.",
         distance_km=P("float", "Total distance in kilometers."),
         consumption_l_per_100km=P("float", "Car consumption in liters per 100 km."),
         price_per_liter=P("float", "Fuel price per liter."))
battery = F("battery_runtime_hours", "Runtime of a device on a battery pack.",
            capacity_wh=P("float", "Battery capacity in watt-hours."),
            load_watts=P("float", "Average device load in watts."),
            inverter_efficiency=P("float", "Efficiency between 0 and 1.", default=0.9))
plantwater = F("houseplant_water_ml", "Water per week for a potted houseplant.",
               pot_diameter_cm=P("integer", "Pot diameter in centimeters."),
               light=P("string", "Light the plant gets.", enum=["low", "medium", "bright"]),
               succulent=P("boolean", "Whether the plant is a succulent.", default=False))
bpm = F("tempo_delay_ms", "Delay time in milliseconds for a note value at a tempo.",
        bpm=P("integer", "Tempo in beats per minute."),
        note=P("string", "Note value.", enum=["1/4", "1/8", "1/8 dotted", "1/16"], default="1/4"))
sunscreen = F("uv_burn_minutes", "Minutes until sunburn for a skin type at a UV index.",
              uv_index=P("integer", "UV index."),
              skin_type=P("integer", "Fitzpatrick skin type 1 to 6."),
              spf=P("integer", "Sunscreen SPF; 0 means none.", default=0))
fertilizer = F("lawn_fertilizer_kg", "Kilograms of fertilizer for a lawn at a nitrogen rate.",
               lawn_m2=P("float", "Lawn area in square meters."),
               nitrogen_pct=P("float", "Nitrogen content of the product in percent."),
               rate_g_n_per_m2=P("float", "Grams of nitrogen per square meter.", default=4.0))
loanrate = F("mortgage_monthly_payment", "Monthly payment of a fixed-rate mortgage.",
             principal=P("float", "Loan amount."),
             annual_rate_pct=P("float", "Annual interest rate in percent."),
             years=P("integer", "Loan term in years."))
tip = F("split_bill_with_tip", "Each person's share of a bill including tip.",
        bill=P("float", "Bill before tip."),
        people=P("integer", "Number of people splitting."),
        tip_pct=P("float", "Tip in percent.", default=15.0))
snow = F("snow_load_kpa", "Roof snow load from snow depth and snow type.",
         depth_cm=P("float", "Snow depth in centimeters."),
         snow_type=P("string", "Kind of snow.", enum=["fresh", "settled", "wet"]))
aquadose = F("aquarium_dechlorinator_ml", "Dechlorinator needed for a water change.",
             water_liters=P("float", "Liters of new tap water."),
             ml_per_40l=P("float", "Product dose in ml per 40 liters.", default=5.0))
pixels = F("print_size_at_dpi", "Largest print size in centimeters for an image at a print resolution.",
           width_px=P("integer", "Image width in pixels."),
           height_px=P("integer", "Image height in pixels."),
           dpi=P("integer", "Print resolution in dots per inch.", default=300))
rope = F("climbing_rope_fall_factor", "Fall factor of a lead fall.",
         fall_length_m=P("float", "Length of the fall in meters."),
         rope_out_m=P("float", "Rope paid out between climber and belayer in meters."))
candle = F("candle_wax_and_oil", "Wax and fragrance oil for a batch of candles.",
           jars=P("integer", "Number of jars."),
           jar_ml=P("integer", "Volume of one jar in ml."),
           fragrance_pct=P("float", "Fragrance load in percent.", default=8.0))
hive = F("beehive_sugar_syrup", "Sugar and water for a batch of bee feeding syrup.",
         liters=P("float", "Liters of syrup wanted."),
         ratio=P("string", "Sugar to water ratio by weight.", enum=["1:1", "2:1"]))
compost = F("compost_cn_ratio", "Carbon to nitrogen ratio of a compost mix.",
            browns_kg=P("float", "Kilograms of brown material."),
            greens_kg=P("float", "Kilograms of green material."))
dice = F("dice_probability", "Probability of rolling at least a target sum with some dice.",
         dice=P("integer", "Number of dice."),
         sides=P("integer", "Sides per die."),
         target=P("integer", "Minimum total."))
timezone = F("meeting_time_convert", "Converts a meeting time from one time zone to another.",
             time=P("string", "Time HH:MM, 24h."),
             date=P("string", "Date YYYY-MM-DD."),
             from_zone=P("string", "IANA zone, e.g. 'Europe/Oslo'."),
             to_zone=P("string", "IANA zone of the other attendee."))
yarn = F("yarn_skeins_needed", "Skeins of yarn for a knitting project.",
         project=P("string", "Project type.", enum=["hat", "scarf", "sweater", "blanket"]),
         yarn_weight=P("string", "Yarn weight.", enum=["fingering", "dk", "worsted", "bulky"]),
         meters_per_skein=P("integer", "Meters in one skein."))
ladder = F("ladder_safe_angle", "Base distance from the wall for a ladder at the safe 75 degree angle.",
           ladder_length_m=P("float", "Ladder length in meters."))
coffee_roast = F("roast_weight_loss", "Weight loss in percent from green to roasted coffee.",
                 green_g=P("float", "Green coffee weight in grams."),
                 roasted_g=P("float", "Roasted weight in grams."))
heatloss = F("room_heat_loss_watts", "Heat loss of a room through its walls.",
             wall_area_m2=P("float", "Exterior wall area in square meters."),
             u_value=P("float", "U-value of the wall in W/m2K."),
             inside_c=P("float", "Inside temperature in Celsius."),
             outside_c=P("float", "Outside temperature in Celsius."))
cheese = F("cheese_brine_salt", "Salt for a cheese brine at a target concentration.",
           water_liters=P("float", "Liters of water."),
           salinity_pct=P("float", "Salt concentration in percent.", default=18.0))
wine = F("wine_sulfite_dose", "Potassium metabisulfite for a batch of wine.",
         liters=P("float", "Wine volume in liters."),
         target_ppm=P("integer", "Target free SO2 in ppm."))
altitude = F("boiling_point_at_altitude", "Water boiling point at an altitude.",
             altitude_m=P("integer", "Altitude in meters."))
binge = F("episodes_finish_date", "Date you finish a series at a watching pace.",
          episodes=P("integer", "Episodes left."),
          per_day=P("integer", "Episodes watched per day."),
          start_date=P("string", "Start date YYYY-MM-DD."))
UTIL = [bread, bmr, pace, gearratio, concrete, pool, cookie, fuel, battery, plantwater, bpm, sunscreen, fertilizer, loanrate, tip,
        snow, aquadose, pixels, rope, candle, hive, compost, dice, timezone, yarn, ladder, coffee_roast, heatloss, cheese, wine,
        altitude, binge]

# ================================================================================================ live-style services (dotted)
lib_hold = F("library.place_hold", "Places a hold on a book at a public library branch; the patron is emailed when it is ready.",
             card_number=P("string", "Library card number."),
             title=P("string", "Book title."),
             branch=P("string", "Pickup branch name."))
lib_renew = F("library.renew_loans", "Renews every renewable item on a library card and returns the new due dates.",
              card_number=P("string", "Library card number."))
lib_search = F("library.catalog_search", "Searches the library catalog by title or author.",
               query=P("string", "Title or author words."),
               format=P("string", "Item format.", enum=["book", "ebook", "audiobook", "dvd"], default="book"))
gym_class = F("gym.book_class", "Books a spot in a group class at the member's gym.",
              member_id=P("string", "Membership id, e.g. 'M-55102'."),
              class_name=P("string", "Class name as on the timetable."),
              date=P("string", "Date YYYY-MM-DD."),
              time=P("string", "Start time HH:MM."))
gym_freeze = F("gym.pause_membership", "Pauses a gym membership for whole months; billing stops while paused.",
               member_id=P("string", "Membership id."),
               months=P("integer", "Number of months, 1 to 3."))
gym_timetable = F("gym.class_timetable", "Lists group classes at a gym location on a date.",
                  location=P("string", "Gym location name."),
                  date=P("string", "Date YYYY-MM-DD."),
                  category=P("string", "Class category.", enum=["any", "cardio", "strength", "mind-body"], default="any"))
util_read = F("utility.submit_meter_reading", "Submits an electricity or gas meter reading for the account.",
              account_number=P("string", "Utility account number."),
              meter=P("string", "Meter type.", enum=["electricity", "gas"]),
              reading=P("integer", "Reading shown on the meter."))
util_bill = F("utility.latest_bill", "Returns the latest bill amount, period and due date of a utility account.",
              account_number=P("string", "Utility account number."))
util_outage = F("utility.report_outage", "Reports a power outage at an address.",
                address=P("string", "Street address."),
                since=P("string", "When it started, HH:MM.", default=""))
ride = F("rides.request", "Requests a ride from a pickup to a drop-off address.",
         pickup=P("string", "Pickup address."),
         dropoff=P("string", "Drop-off address."),
         ride_type=P("string", "Vehicle type.", enum=["standard", "xl", "comfort"], default="standard"))
ride_fare = F("rides.fare_estimate", "Estimates the fare between two addresses.",
              pickup=P("string", "Pickup address."),
              dropoff=P("string", "Drop-off address."))
food_order = F("delivery.order_meal", "Orders dishes from a restaurant for delivery to the saved home address.",
               restaurant=P("string", "Restaurant name."),
               items=P("array", "Dish names to order.", items="string"),
               tip_pct=P("integer", "Driver tip in percent.", default=10))
food_track = F("delivery.track_order", "Shows the status and ETA of a food delivery order.",
               order_id=P("string", "Order id, e.g. 'FD-30918'."))
flight_status = F("air.flight_status", "Live status of a flight: gate, departure time and delays.",
                  flight_number=P("string", "Flight number, e.g. 'KL1342'."),
                  date=P("string", "Date YYYY-MM-DD."))
seat_change = F("air.change_seat", "Changes the seat on a flight booking.",
                booking_ref=P("string", "Six-character booking reference."),
                seat=P("string", "Seat, e.g. '14C'."))
bag_add = F("air.add_checked_bag", "Adds checked bags to a flight booking.",
            booking_ref=P("string", "Booking reference."),
            bags=P("integer", "Number of extra bags."))
dmv = F("dmv.book_appointment", "Books an appointment at a motor-vehicle office.",
        office=P("string", "Office name."),
        service=P("string", "Service needed.", enum=["license renewal", "road test", "registration", "title transfer"]),
        date=P("string", "Date YYYY-MM-DD."))
permit = F("city.parking_permit_status", "Status of a residential parking permit application.",
           application_id=P("string", "Application id, e.g. 'PP-7731'."))
trash = F("city.bulk_pickup_request", "Schedules a bulk-item trash pickup.",
          address=P("string", "Street address."),
          items=P("array", "Items to pick up.", items="string"),
          date=P("string", "Pickup date YYYY-MM-DD."))
pothole = F("city.report_issue", "Reports a street issue to the city.",
            issue=P("string", "Issue type.", enum=["pothole", "streetlight", "graffiti", "fallen tree"]),
            location=P("string", "Street address or intersection."),
            note=P("string", "Extra detail.", default=""))
course_enroll = F("campus.enroll_course", "Enrolls a student in a course section.",
                  student_id=P("string", "Student id."),
                  course_code=P("string", "Course code, e.g. 'BIO 214'."),
                  section=P("string", "Section number, e.g. '02'."))
course_drop = F("campus.drop_course", "Drops a course for a student before the deadline.",
                student_id=P("string", "Student id."),
                course_code=P("string", "Course code."))
room_book = F("campus.book_study_room", "Books a library study room.",
              student_id=P("string", "Student id."),
              room=P("string", "Room name, e.g. 'L3-07'."),
              date=P("string", "Date YYYY-MM-DD."),
              start=P("string", "Start HH:MM."),
              hours=P("integer", "Hours, 1 to 3."))
grades = F("campus.term_grades", "Returns a student's grades for a term.",
           student_id=P("string", "Student id."),
           term=P("string", "Term, e.g. 'Fall 2026'."))
repo_issue = F("devtools.create_issue", "Creates an issue in a code repository.",
               repo=P("string", "Repository as owner/name."),
               title=P("string", "Issue title."),
               labels=P("array", "Labels to add.", items="string", default=[]))
deploy = F("devtools.trigger_deploy", "Triggers a deployment of a branch to an environment.",
           service=P("string", "Service name."),
           branch=P("string", "Git branch."),
           environment=P("string", "Target environment.", enum=["staging", "production"]))
ci_status = F("devtools.pipeline_status", "Status of the latest CI pipeline of a branch.",
              repo=P("string", "Repository as owner/name."),
              branch=P("string", "Branch name.", default="main"))
oncall = F("devtools.who_is_oncall", "Returns who is on call for a team right now.",
           team=P("string", "Team name."))
shop_return = F("shop.start_return", "Starts a return for an item in an online order and returns a shipping label.",
                order_number=P("string", "Order number."),
                item=P("string", "Item name."),
                reason=P("string", "Return reason.", enum=["damaged", "wrong item", "no longer needed", "too small", "too large"]))
shop_track = F("shop.track_package", "Tracks the package of an online order.",
               order_number=P("string", "Order number."))
price_alert = F("shop.price_alert", "Sets an alert when a product drops below a price.",
                product_url=P("string", "Product page URL."),
                target_price=P("float", "Alert when the price is at or below this."))
insure_claim = F("insurance.file_claim", "Files an insurance claim on a policy.",
                 policy_number=P("string", "Policy number."),
                 incident_date=P("string", "Date YYYY-MM-DD."),
                 description=P("string", "What happened."))
insure_card = F("insurance.send_id_card", "Emails a copy of the insurance ID card.",
                policy_number=P("string", "Policy number."))
music_play = F("music.play", "Plays a song, album or playlist on a speaker.",
               query=P("string", "What to play."),
               speaker=P("string", "Speaker name.", default="living room"),
               shuffle=P("boolean", "Shuffle playback.", default=False))
music_playlist = F("music.add_to_playlist", "Adds a track to one of the user's playlists.",
                   track=P("string", "Track title and artist."),
                   playlist=P("string", "Playlist name."))
podcast = F("music.follow_podcast", "Follows a podcast so new episodes download.",
            show=P("string", "Podcast name."))
vet_rx = F("petcare.order_food", "Orders pet food for auto-delivery.",
           brand=P("string", "Food brand and line."),
           bag_kg=P("float", "Bag size in kilograms."),
           every_weeks=P("integer", "Delivery interval in weeks.", default=4))
groom = F("petcare.book_grooming", "Books a grooming appointment.",
          pet_name=P("string", "Pet's name."),
          service=P("string", "Grooming service.", enum=["bath", "full groom", "nail trim"]),
          date=P("string", "Date YYYY-MM-DD."))
hr_expense = F("finance.submit_expense", "Submits an expense for reimbursement.",
               amount=P("float", "Amount."),
               currency=P("string", "Three-letter currency code."),
               category=P("string", "Expense category.", enum=["travel", "meals", "equipment", "training"]),
               note=P("string", "Description.", default=""))
fx = F("finance.convert_currency", "Converts an amount between currencies at today's rate.",
       amount=P("float", "Amount."),
       source_code=P("string", "Source currency code."),
       target_code=P("string", "Target currency code."))
budget = F("finance.category_spend", "Total spending in a budget category for a month.",
           category=P("string", "Budget category, e.g. 'groceries'."),
           month=P("string", "Month YYYY-MM."))
smart_lock = F("home.lock_door", "Locks or unlocks a smart door lock.",
               door=P("string", "Door name, e.g. 'back door'."),
               locked=P("boolean", "True to lock, false to unlock."))
thermostat = F("home.set_temperature", "Sets the target temperature of a thermostat zone.",
               zone=P("string", "Zone name."),
               celsius=P("float", "Target temperature in Celsius."))
vacuum = F("home.start_vacuum", "Starts the robot vacuum in some rooms.",
           rooms=P("array", "Rooms to clean.", items="string"),
           mode=P("string", "Cleaning mode.", enum=["quiet", "standard", "max"], default="standard"))
LIVE = [lib_hold, lib_renew, lib_search, gym_class, gym_freeze, gym_timetable, util_read, util_bill, util_outage, ride, ride_fare,
        food_order, food_track, flight_status, seat_change, bag_add, dmv, permit, trash, pothole, course_enroll, course_drop,
        room_book, grades, repo_issue, deploy, ci_status, oncall, shop_return, shop_track, price_alert, insure_claim, insure_card,
        music_play, music_playlist, podcast, vet_rx, groom, hr_expense, fx, budget, smart_lock, thermostat, vacuum]
