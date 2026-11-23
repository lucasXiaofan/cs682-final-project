"""Hand-written function library for the v2 single-turn tasks (types A and B). Written by Claude Code.

Two groups: plain utility / science functions (BFCL non-live style) and API-like service functions (BFCL live style, dotted
names, longer descriptions). Names and parameter sets are checked against all of BFCL V4 by validate_tasks (leak check).
"""
from .helpers import F, P

# ------------------------------------------------------------------------------------------------ utility / science
kiln = F("kiln_firing_schedule", "Build a firing schedule (ramp rates and holds) for a ceramics kiln.",
         cone=P("integer", "Target pyrometric cone number, e.g. 6 or 10."),
         clay_body=P("string", "Clay body being fired.", enum=["stoneware", "porcelain", "earthenware"]),
         glaze_count=P("integer", "Number of glaze layers on the pieces.", default=1))
tank = F("tank_stocking_capacity", "Estimate how many fish of a given adult length an aquarium can hold.",
         volume_liters=P("float", "Water volume of the tank in liters."),
         fish_length_cm=P("float", "Adult body length of one fish in centimeters."),
         planted=P("boolean", "Whether the tank is heavily planted.", default=False))
cadence = F("cadence_to_speed", "Convert pedalling cadence and gearing into road speed in km/h.",
            chainring_teeth=P("integer", "Teeth on the front chainring."),
            cog_teeth=P("integer", "Teeth on the rear cog."),
            cadence_rpm=P("integer", "Pedal revolutions per minute."),
            wheel_circumference_mm=P("integer", "Wheel circumference in millimeters.", default=2105))
starter = F("starter_feed_amounts", "Compute flour and water amounts to feed a sourdough starter at a feeding ratio.",
            starter_grams=P("float", "Grams of starter kept."),
            ratio=P("string", "Feeding ratio starter:flour:water, e.g. '1:2:2'."),
            flour=P("string", "Flour used for the feed.", enum=["white", "whole wheat", "rye"], default="white"))
tide = F("tide_window", "Find the times on a date when the tide at a harbor stays above a minimum height.",
         harbor=P("string", "Harbor or tide-station name."),
         date=P("string", "Date in YYYY-MM-DD format."),
         min_height_m=P("float", "Minimum water height in meters.", default=1.0))
petdose = F("pet_dose_by_weight", "Look up the standard dose of a veterinary drug for an animal of a given weight.",
            drug=P("string", "Drug name."),
            weight_kg=P("float", "Body weight in kilograms."),
            species=P("string", "Animal species.", enum=["dog", "cat", "rabbit"]))
solar = F("panel_output_estimate", "Estimate daily energy (kWh) produced by a set of solar panels.",
          panel_watts=P("integer", "Rated power of one panel in watts."),
          panel_count=P("integer", "Number of panels."),
          sun_hours=P("float", "Peak sun hours per day."),
          loss_pct=P("float", "System losses in percent.", default=14.0))
elo = F("elo_expected_score", "Expected score of player A against player B under the Elo rating system.",
        rating_a=P("integer", "Elo rating of player A."),
        rating_b=P("integer", "Elo rating of player B."))
paint = F("paint_cans_needed", "Number of paint cans needed to cover a wall area.",
          wall_area_m2=P("float", "Total wall area in square meters."),
          coats=P("integer", "Number of coats.", default=2),
          coverage_m2_per_liter=P("float", "Coverage of the paint in m2 per liter.", default=10.0),
          can_size_liters=P("float", "Size of one can in liters.", default=2.5))
parcel = F("parcel_rate_quote", "Quote the shipping price of a parcel.",
           weight_kg=P("float", "Parcel weight in kilograms."),
           length_cm=P("integer", "Length in centimeters."),
           width_cm=P("integer", "Width in centimeters."),
           height_cm=P("integer", "Height in centimeters."),
           destination_country=P("string", "Destination country name."),
           service=P("string", "Shipping service level.", enum=["economy", "express"], default="economy"))
trail = F("trail_time_estimate", "Estimate hiking time for a trail from distance and total ascent.",
          distance_km=P("float", "Trail distance in kilometers."),
          ascent_m=P("integer", "Total ascent in meters."),
          pace=P("string", "Walking pace.", enum=["relaxed", "steady", "fast"], default="steady"))
commute = F("commute_emissions", "Weekly CO2 emissions of a commute in kilograms.",
            mode=P("string", "Transport mode.", enum=["car", "bus", "train", "ebike"]),
            km_per_day=P("float", "Round-trip distance per day in kilometers."),
            days_per_week=P("integer", "Commuting days per week.", default=5))
scale = F("scale_ingredient", "Scale one recipe ingredient from one number of servings to another.",
          amount=P("float", "Amount in the original recipe."),
          unit=P("string", "Unit of the amount, e.g. 'g', 'cup', 'tbsp'."),
          servings_from=P("integer", "Servings the recipe is written for."),
          servings_to=P("integer", "Servings wanted."))
transpose = F("transpose_chords", "Transpose a chord progression by a number of semitones.",
              chords=P("array", "Chord symbols in order, e.g. ['Am', 'F', 'C', 'G'].", items="string"),
              semitones=P("integer", "Semitones to shift; negative shifts down."),
              prefer_flats=P("boolean", "Spell accidentals with flats instead of sharps.", default=False))
moon = F("moon_phase_on", "Moon phase and illuminated fraction on a date.",
         date=P("string", "Date in YYYY-MM-DD format."),
         hemisphere=P("string", "Observer hemisphere.", enum=["north", "south"], default="north"))
grade = F("weighted_grade", "Weighted average of scores; weights are relative and need not sum to 1.",
          scores=P("array", "Scores in whole percent points.", items="integer"),
          weights=P("array", "Weight of each score, same order.", items="float"))
frost = F("frost_date_lookup", "Average last spring frost and first autumn frost dates for a postal code.",
          postal_code=P("string", "Postal or ZIP code."),
          country=P("string", "Two-letter country code.", default="US"))
seeds = F("seed_spacing_plan", "Plan how many plants of a crop fit in a rectangular garden bed.",
          crop=P("string", "Crop name, e.g. 'carrot'."),
          bed_length_cm=P("integer", "Bed length in centimeters."),
          bed_width_cm=P("integer", "Bed width in centimeters."))
brew = F("brew_ratio_calc", "Water needed for a coffee dose with a standard brew ratio for the method.",
         coffee_grams=P("float", "Ground coffee in grams."),
         method=P("string", "Brewing method.", enum=["pour over", "french press", "espresso", "cold brew"]))
rain = F("rainwater_harvest_volume", "Liters of rainwater a roof collects from one rainfall.",
         roof_area_m2=P("float", "Roof catchment area in square meters."),
         rainfall_mm=P("float", "Rainfall in millimeters."),
         runoff_coefficient=P("float", "Share of rain that runs off the roof (0-1).", default=0.85))
tiles = F("tile_count_estimate", "Number of square floor tiles needed for a rectangular floor, including waste.",
          floor_length_m=P("float", "Floor length in meters."),
          floor_width_m=P("float", "Floor width in meters."),
          tile_cm=P("integer", "Side of one square tile in centimeters."),
          waste_pct=P("float", "Extra tiles for cuts and breakage, percent.", default=10.0))
payoff = F("loan_payoff_months", "Months needed to pay off a balance with a fixed monthly payment.",
           balance=P("float", "Current balance."),
           apr_pct=P("float", "Annual percentage rate."),
           monthly_payment=P("float", "Fixed monthly payment."))
sleep = F("sleep_cycle_wake_times", "Suggested wake-up times after whole 90-minute sleep cycles.",
          bedtime=P("string", "Time you fall asleep, HH:MM 24h."),
          cycles=P("integer", "Number of sleep cycles.", default=5))
knit = F("knit_gauge_stitches", "Stitches to cast on for a target width at a measured gauge.",
         target_width_cm=P("float", "Finished width in centimeters."),
         stitches_per_10cm=P("float", "Measured gauge: stitches per 10 cm."))
dew = F("dew_point_from_reading", "Dew point from air temperature and relative humidity (Magnus formula).",
        temp_c=P("float", "Air temperature in Celsius."),
        relative_humidity_pct=P("float", "Relative humidity in percent."))
caffeine = F("caffeine_half_life_left", "Caffeine still in the body after some hours.",
             mg=P("float", "Caffeine taken, in milligrams."),
             hours_elapsed=P("float", "Hours since it was taken."),
             half_life_h=P("float", "Caffeine half-life in hours.", default=5.0))

# ------------------------------------------------------------------------------------------------ live-style services
pto = F("hr.pto_balance", "Returns the paid-time-off balance (vacation and sick hours) of an employee in the HR portal, optionally as of a future date including accruals.",
        employee_id=P("string", "Employee id, e.g. 'E-20417'."),
        as_of_date=P("string", "Date YYYY-MM-DD for projected balance; empty means today.", default=""))
leave = F("hr.submit_leave", "Files a leave request for an employee in the HR portal. The manager gets a notification for approval.",
          employee_id=P("string", "Employee id."),
          start_date=P("string", "First day of leave, YYYY-MM-DD."),
          end_date=P("string", "Last day of leave, YYYY-MM-DD."),
          leave_type=P("string", "Kind of leave.", enum=["vacation", "sick", "unpaid"]))
colleague = F("hr.find_colleague", "Searches the company directory for a colleague by name; returns title, desk location and contact.",
              name=P("string", "Full or partial name."),
              department=P("string", "Optional department filter.", default=""))
vpn = F("it.reset_vpn_token", "Revokes and re-issues the VPN token for a user's enrolled device. The user must re-enroll within 24 hours.",
        username=P("string", "Corporate username."),
        device=P("string", "Device whose token is reset.", enum=["laptop", "phone"]))
ticket = F("it.open_ticket", "Opens an IT helpdesk ticket and returns its number.",
           summary=P("string", "One-line description of the problem."),
           category=P("string", "Ticket category.", enum=["hardware", "software", "access", "network"]),
           priority=P("string", "Ticket priority.", enum=["low", "normal", "high"], default="normal"))
seats_lic = F("it.check_license_seats", "Shows how many license seats of a software product are assigned and free.",
              product=P("string", "Product name as in the license catalog."))
table = F("dining.book_table", "Books a table at a partner restaurant and returns a confirmation code.",
          venue=P("string", "Restaurant name."),
          party_size=P("integer", "Number of guests."),
          date=P("string", "Date YYYY-MM-DD."),
          time=P("string", "Time HH:MM, 24h."),
          seating=P("string", "Seating area.", enum=["indoor", "patio", "bar"], default="indoor"))
allergen = F("dining.allergen_check", "Checks a partner restaurant's ingredient sheet for an allergen in one dish.",
             venue=P("string", "Restaurant name."),
             dish=P("string", "Dish name as on the menu."),
             allergen=P("string", "Allergen to check, e.g. 'sesame'."))
workout = F("fit.log_session", "Logs a workout session in the fitness tracker.",
            activity=P("string", "Activity, e.g. 'rowing'."),
            minutes=P("integer", "Duration in minutes."),
            intensity=P("string", "Perceived intensity.", enum=["light", "moderate", "hard"], default="moderate"),
            date=P("string", "Date YYYY-MM-DD; empty means today.", default=""))
weekly = F("fit.weekly_summary", "Returns total minutes, sessions and calories for the week starting on a Monday.",
           week_start=P("string", "Monday of the week, YYYY-MM-DD."))
transfer = F("bank.transfer_funds", "Moves money between two of the customer's own accounts immediately.",
             from_account=P("string", "Source account nickname or number."),
             to_account=P("string", "Destination account nickname or number."),
             amount=P("float", "Amount in the account currency."),
             memo=P("string", "Optional note on the transfer.", default=""))
freeze = F("bank.freeze_card", "Temporarily freezes a debit or credit card so new purchases are declined.",
           card_last4=P("string", "Last four digits of the card."),
           reason=P("string", "Why the card is frozen.", enum=["lost", "stolen", "travel", "other"]))
txns = F("bank.list_transactions", "Lists transactions on an account between two dates, optionally above a minimum amount.",
         account=P("string", "Account nickname or number."),
         start_date=P("string", "Start date YYYY-MM-DD."),
         end_date=P("string", "End date YYYY-MM-DD."),
         min_amount=P("float", "Only transactions at least this large.", default=0.0))
showtimes = F("cinema.showtimes", "Lists showtimes of a film at one cinema on a date, with showtime ids.",
              cinema=P("string", "Cinema name."),
              film=P("string", "Film title."),
              date=P("string", "Date YYYY-MM-DD."))
buyseats = F("cinema.buy_seats", "Buys specific seats for a showtime.",
             showtime_id=P("string", "Showtime id from cinema.showtimes."),
             seats=P("array", "Seat labels such as 'F7'.", items="string"))
parking = F("park.reserve_spot", "Reserves a parking spot in a city garage for a number of hours.",
            garage=P("string", "Garage name."),
            plate=P("string", "Vehicle license plate."),
            start_time=P("string", "Start as YYYY-MM-DD HH:MM."),
            hours=P("integer", "Number of hours."))
rsvp = F("events.rsvp", "Registers an attendee for a community event using the event code from the invitation.",
         event_code=P("string", "Event code, e.g. 'GLN-442'."),
         attendee_name=P("string", "Name of the attendee."),
         plus_ones=P("integer", "Additional guests.", default=0),
         dietary_note=P("string", "Dietary requirement, if any.", default=""))
printjob = F("print.submit_job", "Sends a file from the user's cloud drive to an office printer.",
             file_name=P("string", "File name in the cloud drive."),
             printer=P("string", "Printer name, e.g. '3F-East'."),
             options=P("dict", "Print options with keys 'copies' (integer) and 'duplex' (boolean)."))
train = F("travel.train_search", "Searches intercity train connections on a date.",
          from_city=P("string", "Departure city."),
          to_city=P("string", "Arrival city."),
          date=P("string", "Travel date YYYY-MM-DD."),
          depart_after=P("string", "Earliest departure HH:MM.", default="00:00"),
          fare_class=P("string", "Fare class.", enum=["standard", "first"], default="standard"))
hotel = F("travel.hotel_hold", "Places a 24-hour hold on a hotel room in a city (cheapest available).",
          city=P("string", "City name."),
          check_in=P("string", "Check-in date YYYY-MM-DD."),
          nights=P("integer", "Number of nights."),
          guests=P("integer", "Number of guests.", default=1))
refill = F("pharmacy.refill_request", "Requests a refill of a prescription for pickup at a pharmacy store.",
           rx_number=P("string", "Prescription number printed on the label."),
           pickup_store=P("string", "Store name or number for pickup."))
storehours = F("pharmacy.store_hours", "Opening hours of a pharmacy store today and this week.",
               store=P("string", "Store name or number."))
vetvisit = F("vet.book_visit", "Books an appointment at a veterinary clinic.",
             pet_name=P("string", "Pet's name."),
             clinic=P("string", "Clinic name."),
             date=P("string", "Date YYYY-MM-DD."),
             reason=P("string", "Reason for the visit."))

# functions shown to the model are deep-copied per task by the builder (BFCL's pre-processing mutates descriptions)
