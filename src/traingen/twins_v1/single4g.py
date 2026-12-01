"""Single-turn twins, batch 4g (2026-11-30): type_slip parents. A 'private', 'unisex' or 'recognised as excellent' wish is the
literal True of a boolean flag, a rating is a float, an age or an id is an integer, and a date is 'YYYY-MM-DD HH:mm:ss'. Same tool counts and schema styles as the parents; new domains, names and values."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."
CS = "in the format of 'City, State', such as 'Berkeley, CA' or 'Austin, TX'"
CC = "in the format of 'City, State' for the United States or 'City, Country' elsewhere, such as 'Denver, CO' or 'Oslo, Norway'"
DC = "dontcare"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


def big(fname, noun, N, region_ex, svc_ex, grp_ex, friend_desc, kinds):
    """A 20-parameter provider search in the style of the parents (every optional parameter defaults to None or False)."""
    d, b = None, False
    props = {
        N["rating"]: P("float", f"The average review rating of the {noun} on a scale of 1 to 5 stars. Use 0 for unrated.", default=0.0),
        N["region"]: P("integer", f"ID of the region where the {noun} is located. Use 0 for any. Example: {region_ex}.", enum=[0, 1, 2, 3, 4, 5], default=0),
        N["district"]: P("string", f"The name of the district where the {noun} is located, or 'null' if not specified.", default='null'),
        N["sub"]: P("string", f"The name of the sub-district where the {noun} is located, or 'null' if not specified.", default='null'),
        N["from"]: P("string", f"The start of the availability period for the {noun} in the format 'YYYY-MM-DD HH:mm:ss', or 'null' for immediate availability.", default='null'),
        N["until"]: P("string", f"The end of the availability period for the {noun} in the format 'YYYY-MM-DD HH:mm:ss', or 'null' if open-ended.", default='null'),
        N["min_age"]: P("integer", f"The minimum age of the {noun}, or 0 if no preference.", default=0),
        N["max_age"]: P("integer", f"The maximum age of the {noun}, or 0 if no preference.", default=0),
        N["complaint"]: P("boolean", f"Indicates whether the {noun} has a record of complaints (false for no record, true for having a record).", default=b),
        N["late"]: P("boolean", f"Indicates whether the {noun} has a record of late arrivals (false for no record, true for having a record).", default=b),
        N["top"]: P("boolean", f"Indicates whether the {noun} has a record of excellence (false for no record, true for having a record).", default=b),
        N["bundle"]: P("boolean", f"Indicates whether the job is a bundled offer (false for single jobs, true for a bundle).", default=b),
        N["plan"]: P("boolean", f"Indicates whether the job is plan-based (false for one-time jobs, true for a recurring plan).", default=b),
        N["service"]: P("integer", f"ID of the service being offered by the {noun}. Use 0 for any. Example: {svc_ex}.", enum=[0, 1, 2, 3, 13, 39, 15, 35, 24], default=0),
        N["friend"]: P("boolean", friend_desc, default=b),
        N["group"]: P("integer", f"ID of the professional group to which the {noun} belongs. Use 0 for any. Example: {grp_ex}.", enum=[0, 1, 2, 3], default=0),
        N["jobs"]: P("integer", f"The number of jobs the {noun} has received, or 0 if not applicable.", default=0),
        N["k1"]: P("boolean", f"Indicates whether the {noun} offers {kinds[0]} (false for no, true for yes).", default=b),
        N["k2"]: P("boolean", f"Indicates whether the {noun} offers {kinds[1]} (false for no, true for yes).", default=b),
        N["k3"]: P("boolean", f"Indicates whether the {noun} offers {kinds[2]} (false for no, true for yes).", default=b),
    }
    search = F(fname, f"Find {noun}s based on various criteria such as rating, location, availability, and service types offered." + PY, **props)
    return search


def profile(fname, noun, key):
    return F(fname, f"Retrieve and display the profile details of a specific {noun} by using their unique identifier." + PY,
             **{key: P("integer", f"The unique identifier for a {noun}.")})


S1 = dict(rating="avg_score", region="city_id", district="area_name", sub="sub_area_name", **{"from": "free_from", "until": "free_until"},
          min_age="age_min", max_age="age_max", complaint="has_complaint", late="has_late_start", top="is_top_rated", bundle="is_bundle",
          plan="is_monthly", service="subject_id", friend="teaches_kids", group="level_id", jobs="lesson_count",
          k1="covers_math", k2="covers_science", k3="covers_languages")
tut = big("find_tutors", "tutor", S1, "1 for Lisbon, 2 for Porto", "1 for math coaching, 2 for essay coaching", "1 for Beginner, 2 for Intermediate",
          "Indicates whether the tutor accepts children under twelve (false for no, true for yes).",
          ["math lessons", "science lessons", "language lessons"])
tut_p = profile("view_tutor_profile", "tutor", "tutor_id")

S2 = dict(rating="stars", region="metro_id", district="borough", sub="neighborhood", **{"from": "open_from", "until": "open_until"},
          min_age="youngest", max_age="oldest", complaint="has_incident", late="has_late_arrival", top="is_elite", bundle="is_prepaid_bundle",
          plan="is_weekly_plan", service="ride_type_id", friend="allows_pets", group="fleet_id", jobs="trip_count",
          k1="does_airport", k2="does_wedding", k3="does_night_runs")
drv = big("find_drivers", "driver", S2, "1 for Toronto, 2 for Montreal", "1 for airport transfer, 2 for city tour", "1 for Fleet A, 2 for Fleet B",
          "Indicates whether the driver accepts passengers travelling with pets (false for no, true for yes).",
          ["airport runs", "wedding transport", "night runs"])
drv_p = profile("view_driver_profile", "driver", "driver_id")

S3 = dict(rating="avg_review", region="state_id", district="county_name", sub="town_name", **{"from": "start_slot", "until": "end_slot"},
          min_age="min_age", max_age="max_age", complaint="has_dispute", late="has_delay", top="is_featured", bundle="is_package_deal",
          plan="is_retainer", service="shoot_type_id", friend="works_with_kids", group="team_id", jobs="shoots_done",
          k1="does_portraits", k2="does_events", k3="does_products")
pho = big("search_photographers", "photographer", S3, "1 for Ohio, 2 for Texas", "1 for product shoot, 2 for portrait session", "1 for Team A, 2 for Team B",
          "Indicates whether the photographer is comfortable shooting young children (false for no, true for yes).",
          ["portrait shoots", "event coverage", "product shoots"])
pho_p = profile("get_photographer_profile", "photographer", "photographer_id")

S4 = dict(rating="review_score", region="county_id", district="suburb", sub="locality", **{"from": "can_start", "until": "can_finish"},
          min_age="lowest_age", max_age="highest_age", complaint="has_bite_report", late="has_missed_visit", top="is_certified",
          bundle="is_bundle_plan", plan="is_membership", service="treatment_id", friend="handles_large_dogs", group="guild_id", jobs="visit_total",
          k1="does_bathing", k2="does_clipping", k3="does_nails")
grm = big("lookup_groomers", "groomer", S4, "1 for Kent, 2 for Surrey", "1 for a full groom, 2 for a bath only", "1 for Guild A, 2 for Guild B, 3 for Guild C",
          "Indicates whether the groomer handles dogs over thirty kilograms (false for no, true for yes).",
          ["bathing", "clipping", "nail care"])
grm_p = F("show_groomer_card", "Retrieve and display the profile card of a specific groomer by using their unique identifier." + PY,
          groomer_id=P("integer", "The unique identifier for a groomer."))


# ---- live_multiple_171 parents (768/770/771/774): 'unisex' = the literal True on a boolean; the city needs its state; 4 tools
gym_find = F("Gyms_2_FindGym", "Find a gym in a given city, optionally only gyms that welcome every gender in the same rooms." + PY,
             city=P("string", f"The city where the gym is located, {CS}."),
             is_coed=P("boolean", "Indicates whether the gym is coed. Select 'true' for coed gyms only.", default=False))
gym_tour = F("Gyms_2_BookTour", "Book a tour of a gym with a trainer at a given time." + PY,
             trainer_name=P("string", "The name of the trainer."), tour_time=P("string", "The time of the tour, in the format 'HH:MM'."),
             tour_date=P("string", "The date of the tour, in the format 'YYYY-MM-DD'."),
             plan_type=P("string", "The membership plan to be shown.", enum=["monthly", "annual", "student"], default="monthly"),
             contact_number=P("string", "The phone number to confirm the tour.", default=""),
             confirmation_email=P("boolean", "Whether a confirmation e-mail is sent.", default=True))
cafe_find = F("Cafes_1_FindCafes", "Find cafes in a city by the kind of drinks they are known for." + PY,
              category=P("string", "The kind of cafe.", enum=["Coffee", "Tea", "Juice", "Dessert"]),
              location=P("string", f"The city of the search, {CS}."),
              price_range=P("string", "The price level.", enum=["cheap", "moderate", "pricey", DC], default=DC),
              has_wifi=P("boolean", "Whether the cafe has wifi.", default=False), has_patio=P("boolean", "Whether the cafe has a patio.", default=False))
cafe_res = F("Cafes_1_ReserveCafe", "Reserve a table at a cafe." + PY,
             cafe_name=P("string", "The name of the cafe."), location=P("string", f"The city of the cafe, {CS}."),
             time=P("string", "The time of the reservation, in the format 'HH:MM'."), date=P("string", "The date, in the format 'YYYY-MM-DD'."),
             number_of_seats=P("integer", "The number of seats.", default=2))

spa_find = F("Spas_1_FindSpa", "Find a day spa in a given city, optionally only spas with shared (coed) treatment areas." + PY,
             city=P("string", f"The city where the spa is located, {CS}."),
             is_mixed=P("boolean", "Indicates whether the spa has mixed-gender treatment areas. Select 'true' for mixed spas only.", default=False))
spa_book = F("Spas_1_BookTreatment", "Book a treatment with a therapist at a given time." + PY,
             therapist_name=P("string", "The name of the therapist."), treatment_time=P("string", "The time, in the format 'HH:MM'."),
             treatment_date=P("string", "The date, in the format 'YYYY-MM-DD'."),
             treatment_type=P("string", "The kind of treatment.", enum=["massage", "facial", "sauna", "wrap"], default="massage"),
             contact_number=P("string", "The phone number to confirm the booking.", default=""),
             confirmation_email=P("boolean", "Whether a confirmation e-mail is sent.", default=True))
hike_find = F("Trails_3_FindTrails", "Find hiking trails near a city by difficulty." + PY,
              difficulty=P("string", "The difficulty of the trail.", enum=["easy", "moderate", "hard"]),
              location=P("string", f"The city near the trail, {CS}."),
              dog_friendly=P("boolean", "Whether dogs are allowed.", default=False), has_parking=P("boolean", "Whether there is parking.", default=False))
hike_book = F("Trails_3_ReservePermit", "Reserve a parking permit for a trail." + PY,
              trail_name=P("string", "The name of the trail."), location=P("string", f"The city near the trail, {CS}."),
              arrival_time=P("string", "The arrival time, in the format 'HH:MM'."), permit_date=P("string", "The date, in the format 'YYYY-MM-DD'."),
              number_of_cars=P("integer", "The number of cars.", default=1))

tai_find = F("Tailors_3_FindTailor", "Find a tailor in a given city, optionally only tailors that work on garments of every gender." + PY,
             city=P("string", f"The city where the tailor is located, {CS}."),
             serves_all_genders=P("boolean", "Indicates whether the tailor alters men's and women's garments alike. Select 'true' for such tailors only.", default=False))
tai_book = F("Tailors_3_BookFitting", "Book a fitting with a tailor at a given time." + PY,
             tailor_name=P("string", "The name of the tailor."), fitting_time=P("string", "The time of the fitting, in the format 'HH:MM'."),
             fitting_date=P("string", "The date of the fitting, in the format 'YYYY-MM-DD'."),
             garment=P("string", "The kind of garment.", enum=["suit", "dress", "coat", "trousers"], default="suit"),
             contact_number=P("string", "The phone number to confirm the fitting.", default=""),
             confirmation_email=P("boolean", "Whether a confirmation e-mail is sent.", default=True))
bake_find = F("Bakeries_2_FindBakeries", "Find bakeries in a city by their speciality." + PY,
              category=P("string", "The speciality of the bakery.", enum=["Bread", "Pastry", "Cakes", "Vegan"]),
              location=P("string", f"The city of the search, {CS}."),
              price_range=P("string", "The price level.", enum=["cheap", "moderate", "pricey", DC], default=DC),
              has_seating=P("boolean", "Whether the bakery has seating.", default=False), delivers=P("boolean", "Whether the bakery delivers.", default=False))
bake_order = F("Bakeries_2_PlaceOrder", "Place an order at a bakery for pickup." + PY,
               bakery_name=P("string", "The name of the bakery."), location=P("string", f"The city of the bakery, {CS}."),
               pickup_time=P("string", "The pickup time, in the format 'HH:MM'."), pickup_date=P("string", "The date, in the format 'YYYY-MM-DD'."),
               number_of_items=P("integer", "The number of items.", default=1))

sau_find = F("Saunas_1_FindSauna", "Find a public sauna in a given city, optionally only saunas open to every gender together." + PY,
             city=P("string", f"The city where the sauna is located, {CS}."),
             is_mixed=P("boolean", "Indicates whether the sauna is mixed-gender. Select 'true' for mixed saunas only.", default=False))
sau_book = F("Saunas_1_BookSlot", "Book a slot at a sauna at a given time." + PY,
             sauna_name=P("string", "The name of the sauna."), slot_time=P("string", "The time of the slot, in the format 'HH:MM'."),
             slot_date=P("string", "The date of the slot, in the format 'YYYY-MM-DD'."),
             duration=P("string", "The length of the slot.", enum=["1h", "2h", "half day"], default="1h"),
             contact_number=P("string", "The phone number to confirm the slot.", default=""),
             confirmation_email=P("boolean", "Whether a confirmation e-mail is sent.", default=True))
pizza_find = F("Pizzerias_2_FindPizzerias", "Find pizzerias in a city by their style." + PY,
               category=P("string", "The style of pizza.", enum=["Neapolitan", "Chicago", "Sicilian", "Vegan"]),
               location=P("string", f"The city of the search, {CS}."),
               price_range=P("string", "The price level.", enum=["cheap", "moderate", "pricey", DC], default=DC),
               has_meatless_menu=P("boolean", "Whether the menu has meatless options.", default=False),
               has_terrace=P("boolean", "Whether there is terrace seating.", default=False))
pizza_res = F("Pizzerias_2_ReserveTable", "Reserve a table at a pizzeria." + PY,
              pizzeria_name=P("string", "The name of the pizzeria."), location=P("string", f"The city of the pizzeria, {CS}."),
              time=P("string", "The time of the reservation, in the format 'HH:MM'."), date=P("string", "The date, in the format 'YYYY-MM-DD'."),
              number_of_seats=P("integer", "The number of seats.", default=2))


# ---- live_multiple_900-185-10: a 'private pledge' = the literal True; the amount is a float; 4 tools
def pay(pre, ask, send, who, flag, methods, what, flagdesc, whodesc):
    req = F(f"{pre}_{ask}", f"Send a request for {what} to another user of the app." + PY,
            **{who: P("string", "The name of the person who is asked to pay."),
               "amount": P("float", "The amount of money requested, in dollars."),
               flag: P("boolean", flagdesc, default=False)})
    snd = F(f"{pre}_{send}", f"Send {what} to another user of the app from a chosen source." + PY,
            **{"payment_method": P("string", "The source of the money.", enum=methods),
               "amount": P("float", "The amount of money to send, in dollars."),
               who: P("string", whodesc),
               flag: P("boolean", flagdesc, default=False)})
    return req, snd


fu_req, fu_send = pay("Fund_2", "RequestBacking", "BackProject", "campaign", "private_pledge", ["debit card", "credit card", "wallet"],
                      "a pledge", "Indicates whether the pledge is private and not shown on the campaign's backer wall.",
                      "The name of the crowdfunding campaign that receives the pledge.")
fl_find = F("Flights_3_FindFlights", "Find flights between two cities on a date." + PY,
            origin=P("string", f"The departure city, {CS}."), destination=P("string", f"The arrival city, {CS}."),
            departure_date=P("string", "The date, in the format 'YYYY-MM-DD'."))
fl_book = F("Flights_3_BookFlight", "Book a flight by its id." + PY, flight_id=P("string", "The id of the flight."),
            number_of_passengers=P("integer", "The number of passengers.", default=1))

TASKS = [
    tw(A("st268", "live_multiple", [fu_req, fu_send, fl_find, fl_book],
         "Please back the Lantern Press campaign with $200 from my debit card, and make sure the pledge stays private.",
         [G(fu_send, payment_method="debit card", amount=200.0, campaign="Lantern Press", private_pledge=True)]),
       "live_multiple_900-185-10", "'ensure the pledge remains private' is the literal True; the amount is a float; the method is 'debit card'"),
    tw(A("st269", "live_multiple", [cafe_res, cafe_find, gym_tour, gym_find],
         "Search for a coed gym located in Walnut Creek, CA?",
         [G(gym_find, city="Walnut Creek, CA", is_coed=True)]),
       "live_multiple_768-171-1", "'coed' is the literal True on is_coed; the gym finder, not the cafe tools"),
    tw(A("st270", "live_multiple", [hike_find, hike_book, spa_book, spa_find],
         "I want to treat my brother for his birthday, he has been complaining about his back all month, so can you find me a spa with "
         "mixed-gender treatment areas in Los Gatos?",
         [G(spa_find, city="Los Gatos, CA", is_mixed=True)]),
       "live_multiple_770-171-3", "'mixed-gender' is the literal True; the city needs its state; the long story hides one finder call"),
    tw(A("st271", "live_multiple", [bake_find, bake_order, tai_find, tai_book],
         "I have a wedding to attend and need my clothes altered. Find me a tailor that should work on men's and women's clothes alike in chicago.",
         [G(tai_find, city="Chicago, IL", serves_all_genders=True)]),
       "live_multiple_771-171-4", "'men's and women's alike' is the literal True; lower-case 'chicago' becomes 'Chicago, IL'"),
    tw(A("st272", "live_multiple", [pizza_find, pizza_res, sau_book, sau_find],
         "Find me a sauna where everyone can go together, in Santa Rosa.",
         [G(sau_find, city=alt("Santa Rosa, CA", "Santa Rosa"), is_mixed=True)]),
       "live_multiple_774-171-7", "'everyone can go together' is the literal True on is_mixed; the city needs its state"),
    tw(A("st273", "live_multiple", [tut, tut_p],
         "Find a tutor that offers a lesson bundle with a perfect 5-star score in Lisbon, specifically in the Alvalade area.",
         [G(tut, avg_score=5.0, city_id=1, area_name="Alvalade", is_bundle=True)]),
       "live_multiple_915-191-3", "'a lesson bundle' is the literal True; the 5-star score is the float 5.0; Lisbon is the region id 1"),
    tw(A("st274", "live_multiple", [drv, drv_p],
         "I need a driver for an airport transfer who is available on June 7, 2025, starting at 3 pm. Someone with a good "
         "rating of about 4 or 5 stars would be great, and nothing bad on their record.",
         [G(drv, stars=alt(4.0, 4.5), open_from="2025-06-07 15:00:00", has_incident=alt("", False), ride_type_id=1)]),
       "live_multiple_919-191-7", "the date and hour become 'YYYY-MM-DD HH:mm:ss'; a rating around 4 or 5 is a float; the ride type is the id 1"),
    tw(A("st275", "live_multiple", [pho, pho_p],
         "I need a photographer who can shoot product photos at my shop on April 12, 2025, anytime between 9:30 a.m. and 6:00 p.m. "
         "Please look for a well-rated person with no history of disputes or delays.",
         [G(pho, avg_review=4.5, start_slot="2025-04-12 09:30:00", end_slot="2025-04-12 18:00:00", shoot_type_id=1, does_products=True,
            has_dispute=alt("", False), has_delay=alt("", False))]),
       "live_multiple_920-191-8", "a time window as two datetimes; 'no history of' leaves the flags False; 'product photos' is id 1 plus the True kind flag"),
    tw(A("st276", "live_multiple", [grm, grm_p],
         "Find a groomer between the ages of 30 and 45 who is in Guild C and who has never missed a visit.",
         [G(grm, lowest_age=30, highest_age=45, guild_id=3, has_missed_visit=alt("", False))]),
       "live_multiple_922-191-10", "ages are integers; 'Guild C' is the id 3; 'never missed' leaves the boolean False"),
]
