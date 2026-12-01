"""Single-turn twins, batch 3c (2026-11-30): value_wrong parents. The call is right but a value must be derived or mapped: a full
timestamp from a short date and a clock time, an age computed from a relative one, a category inferred from a dish, an enum
string for 'free parking', one call per item in a request that mixes tools. Same tool counts and schema styles as the parents."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."
CS = "in the format of 'City, State', such as 'Berkeley, CA' or 'Austin, TX'"
CC = "in the format of 'City, State' for the United States or 'City, Country' elsewhere, such as 'Denver, CO' or 'Oslo, Norway'"
DC = "dontcare"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- live_multiple_1051-278-0: a short date '2025-4-9' and '5:15 AM' become one 'YYYY-MM-DD HH:MM:SS' timestamp; 2 tools
rem_set = F("set_reminder", "Set a reminder for a specific moment. The moment can be given in standard formats, such as "
            "'YYYY-MM-DD HH:MM:SS' or 'HH:MM'." + PY,
            remind_at=P("string", "The reminder moment in a standard 24-hour format ('YYYY-MM-DD HH:MM:SS' or 'HH:MM:SS')."),
            note=P("string", "What the reminder is for, such as 'flight' or 'dentist'. Optional.", default="reminder"))
rem_timer = F("set_stopwatch_limit", "Sets a limit on a stopwatch for a specified duration. The duration should be given in a clear "
              "format, such as '45 minutes' or '2 hours'." + PY,
              duration=P("string", "The limit duration, expressed in a format such as '1 hour 30 minutes'."),
              note=P("string", "What the stopwatch is used for. Optional.", default="General"))

# ---- live_multiple_948-198-0: 'at 6:45 PM' is '18:45'; the purpose is the action, not the whole sentence; 3 tools
alarm_set = F("clock_app.add_alarm", "Set an alarm for a specific time of day. The time can be given in various formats, such as "
              "'YYYY-MM-DD HH:MM:SS' or 'HH:MM'." + PY,
              time_of_day=P("string", "The alarm time in a valid time format, such as 'YYYY-MM-DD HH:MM:SS' or 'HH:MM'."),
              label=P("string", "The label of the alarm. For example, 'wake-up call' or 'meeting'.", default="General alarm"))
alarm_del = F("clock_app.remove_alarm", "Remove an existing alarm by its label." + PY, label=P("string", "The label of the alarm to remove."))
alarm_list = F("clock_app.list_alarms", "List all the alarms that are currently set." + PY,
               only_active=P("boolean", "Whether to list only the active alarms.", default=True))

# ---- live_multiple_463-145-14: 'free parking' = the string enum 'True' (not a boolean); city + state; 3 tools
beach_find = F("Beaches_1_FindBeaches", "Retrieves a list of beaches within a specified city, filtered by parking fee, whether a "
               "lifeguard is on duty, and suitability for dogs." + PY,
               location=P("string", f"The name of the city or town where beaches are being searched for, {CS}."),
               free_parking=P("string", "A flag indicating if only beaches with free parking should be listed. 'True' for free parking, "
                                        "'False' for paid parking, or 'dontcare' for no preference.", enum=["True", "False", DC], default=DC),
               lifeguard=P("string", "Indicates whether the beach must have a lifeguard on duty.", enum=["True", "False", DC], default=DC),
               dogs_allowed=P("string", "Indicates whether dogs must be allowed.", enum=["True", "False", DC], default=DC))
beach_ride = F("Beaches_1_GetShuttle", "Books a shuttle to a beach for a number of seats." + PY,
               beach_name=P("string", "The name of the beach."), seats=P("integer", "The number of seats.", enum=[1, 2, 3, 4]))
beach_surf = F("Beaches_1_SurfReport", "Retrieves the surf report of a city for a date." + PY,
               town=P("string", f"The city, {CS}."), day=P("string", "The date, in the format 'YYYY-MM-DD'.", default="today"))

# ---- live_multiple_597-158-3: 'I would like to reserve one bed' still asks for the SEARCH tool; a foreign city; 2 tools
hostel_res = F("Hostels_4_ReserveBed", "Reserve beds at a selected hostel for given dates." + PY,
               hostel_name=P("string", "The name of the hostel."), arrival_date=P("string", "The arrival date, in the format 'YYYY-MM-DD'."),
               nights=P("integer", "The length of the stay, in number of nights."),
               town=P("string", f"The location of the hostel, {CC}."),
               beds=P("string", "The number of beds to reserve.", enum=["1", "2", "3", DC], default=DC))
hostel_find = F("Hostels_4_SearchHostel", "Search for hostels based on specified criteria in a desired location." + PY,
                location=P("string", f"The city or town where the hostel is located, {CC}."),
                star_rating=P("string", "The star rating of the hostel (1 to 5 stars). Select 'dontcare' if there is no preference.",
                              enum=["1", "2", "3", "4", "5", DC], default=DC),
                has_kitchen=P("boolean", "Indicates whether the hostel has a shared kitchen.", default=False),
                bed_count=P("string", "How many beds are wanted. Can be a positive integer or 'dontcare'.", enum=["1", "2", "3", DC], default=DC))

# ---- live_simple_165-98-0: an age derived by arithmetic from a relative one; both people end up in one structure
roster = F("roster_builder.build_roster", "Builds a roster from a text, focusing on the people mentioned in it and their ages." + PY,
           people=P("dict", "A dictionary whose keys are the names of the people and whose values are their ages as integers."),
           schema=P("string", "The schema identifier that specifies the format of the roster.",
                    enum=["personal_info", "employment_record", "educational_background"], default="personal_info"))

# ---- multiple_186 / simple_python_367: the recipe type is inferred from the dish ('lemon cake' -> 'dessert'); 2 tools
recipe_find = F("lookup_recipe", "Find a recipe based on the diet, the kind of meal, and time constraints." + PY,
                diet=P("string", "Dietary restrictions e.g. vegan, vegetarian, gluten free, dairy free."),
                meal_kind=P("string", "Kind of meal. E.g. dessert, main course, breakfast."),
                minutes=P("integer", "Time limit in minutes to prep the meal."))
hist_discovery = F("invention_history.get_details", "Retrieve the details of an invention based on the invention's name." + PY,
                   invention=P("string", "The name of the invention, e.g. Printing press"),
                   method_used=P("string", "The method used for the invention, default value is 'default'", default="default"))

# ---- simple_python_354: an enum dish type ('stew' is not in it: 'main dish') and 'under 40 minutes' = 40; an optional array
lowcarb = F("get_low_carb_recipe", "Retrieve a low-carb recipe based on the provided cooking time." + PY,
            course=P("string", "The type of dish, e.g. soup, dessert, etc.", enum=["soup", "main dish", "dessert", "salad"]),
            max_minutes=P("integer", "The maximum cooking time for the recipe in minutes."),
            preferred_items=P("array", "Preferred ingredients to be included in the recipe, if any.", items="string", default=[]))

# ---- simple_python_360: camelCase names, a calorie cap taken from 'under 650'
calrecipe = F("locate_recipe", "Locate a recipe based on name and its calorie content" + PY,
              dishName=P("string", "The recipe's name."), calorieCap=P("integer", "The maximum calorie content of the recipe.", default=1200))

# ---- simple_python_285: genre enum + 'City, State' + price cap; 1 tool
fest = F("find_festival", "Locate a festival in a specified location within a certain budget." + PY,
         city=P("string", "The city where you are looking for a festival. In the format 'City, State'."),
         ticket_cap=P("integer", "Maximum ticket price."),
         style=P("string", "Music genre of the festival. Default to 'Jazz'.", enum=["Rock", "Pop", "Country", "Jazz", "Folk"]))

# ---- parallel_51: the diet comes from the dish's own name in only one call; the other keeps the default
stew = F("dish_search.find", "Locate recipes based on the type of dish." + PY,
         dish_name=P("string", "The name of the dish to search for."),
         diet_type=P("string", "Dietary preference.", enum=["Vegan", "Vegetarian", "Paleo", "Keto"], default="Keto"))

# ---- parallel_multiple_42: three requests, 'statue' / 'bust' / 'painting' map to the type; the museum value is the museum name
exhibit = F("exhibit.find", "Locate an exhibit in museums based on specific criteria like type of material, artist, or era." + PY,
            museum_name=P("string", "The name of the museum, e.g. Modern Arts Museum, New York"),
            kind=P("string", "Type of the exhibit. E.g. Painting, Sculpture"),
            material=P("string", "Material of the exhibit if it's a sculpture. E.g. Bronze, Marble.", default=""),
            creator=P("string", "Name of the artist.", default=""))
exhibit_ticket = F("museum_ticket.price", "Get the entry price of a museum." + PY, museum=P("string", "The name of the museum."))
exhibit_hours = F("museum_hours.get", "Get the opening hours of a museum." + PY, museum=P("string", "The name of the museum."))

# ---- live_parallel_multiple_1-1-0: a request in Spanish; two weather calls with 'metric'; 'City, Country' in English; 4 tools
wx = F("get_weather_now", "Retrieves the current weather conditions for a specified place, such as 'City, State' or "
       "'City, Country'." + PY,
       place=P("string", "The place for which the weather is being requested, in the format of 'City, State' or 'City, Country', "
                         "such as 'Phoenix, AZ' or 'Porto, Portugal'."),
       units=P("string", "The unit system used for weather condition values (e.g., temperature, wind speed).", enum=["metric", "imperial"], default="metric"))
wx_air = F("get_air_index", "Retrieves the current air quality index of a place." + PY, place=P("string", "The place, as 'City, Country'."))
wx_alert = F("get_storm_alerts", "Retrieves the active storm alerts of a place." + PY, place=P("string", "The place, as 'City, Country'."))
wx_sun = F("get_sun_times", "Retrieves the sunrise and sunset times of a place for a day." + PY,
           place=P("string", "The place, as 'City, Country'."), day=P("string", "The date, in the format 'YYYY-MM-DD'.", default="today"))

TASKS = [
    tw(A("st124", "live_multiple", [rem_set, rem_timer],
         "I have an early flight on 2025-4-9, so can you set a reminder for 5:15 AM?",
         [G(rem_set, remind_at="2025-04-09 05:15:00", note=alt("flight", "early flight", "", "reminder"))]),
       "live_multiple_1051-278-0", "the short date '2025-4-9' and '5:15 AM' become one timestamp '2025-04-09 05:15:00'; the reminder tool, not the stopwatch"),
    tw(A("st125", "live_multiple", [alarm_set, alarm_del, alarm_list], "Set an alarm to call Priya at 6:45 PM",
         [G(alarm_set, time_of_day=alt("18:45", "18:45:00"), label=alt("call Priya", "Call Priya"))]),
       "live_multiple_948-198-0", "'6:45 PM' is '18:45' in 24-hour time; the label is the action 'call Priya'"),
    tw(A("st126", "live_multiple", [beach_find, beach_ride, beach_surf], "Can you find me a beach in San Diego that has free parking?",
         [G(beach_find, location="San Diego, CA", free_parking="True", lifeguard=alt("", "dontcare"), dogs_allowed=alt("", "dontcare"))]),
       "live_multiple_463-145-14", "'free parking' is the string enum 'True'; the other filters stay dontcare; the city needs its state"),
    tw(A("st127", "live_multiple", [hostel_res, hostel_find], "Search for a three-star hostel in Dublin, Ireland? I would like to reserve one bed.",
         [G(hostel_find, location="Dublin, Ireland", star_rating="3", has_kitchen=alt("", False), bed_count=alt("", "dontcare"))]),
       "live_multiple_597-158-3", "the user asks to search: use the search tool with star_rating '3'; 'reserve one bed' does not turn it into a booking"),
    tw(A("st128", "live_simple", [roster],
         "Please build a roster from this note: ```I'm Dana, I turned 29 this spring, and my brother Eli is 6 years younger than I am.```",
         [G(roster, people={"Dana": 29, "Eli": 23}, schema=alt("", "personal_info"))]),
       "live_simple_165-98-0", "Eli's age is computed (29 - 6 = 23) and both people go into one structure"),
    tw(A("st129", "multiple", [recipe_find, hist_discovery], "Find me a gluten free recipe for lemon cake which prep time is under 45 minutes.",
         [G(recipe_find, diet="gluten free", meal_kind="dessert", minutes=45)]),
       "multiple_186", "the recipe type is inferred from the dish ('lemon cake' -> 'dessert'); 'under 45 minutes' is 45"),
    tw(A("st130", "simple_python", [lowcarb], "Find a low-carb stew recipe that takes under 40 minutes to make.",
         [G(lowcarb, course="main dish", max_minutes=40, preferred_items=alt([], ""))]),
       "simple_python_354", "'stew' is not in the dish_type enum: it maps to 'main dish'; 'under 40 minutes' is 40"),
    tw(A("st131", "simple_python", [calrecipe], "I want a recipe for chicken tikka masala, and it must have fewer than 650 calories.",
         [G(calrecipe, dishName="chicken tikka masala", calorieCap=650)]),
       "simple_python_360", "camelCase names dishName / calorieCap; the dish name is lower case as the user wrote it; the cap is 650"),
    tw(A("st132", "simple_python", [fest], "Find me a Jazz festival in Nashville with ticket prices under $60.",
         [G(fest, city=alt("Nashville, TN", "Nashville, Tennessee"), ticket_cap=60, style="Jazz")]),
       "simple_python_285", "the city needs its state; genre is the enum 'Jazz'; the price cap is the integer 60"),
    tw(A("st133", "parallel", [stew], "Search for a Beef Stew recipe and a Vegetarian Lasagna recipe.",
         [G(stew, dish_name="Beef Stew", diet_type=alt("", "Keto")),
          G(stew, dish_name=alt("Lasagna", "lasagna", "Vegetarian Lasagna", "vegetarian lasagna"), diet_type="Vegetarian")]),
       "parallel_51", "'Vegetarian' in the second dish moves to the diet enum; the first call keeps the default diet"),
    tw(A("st134", "parallel", [exhibit, exhibit_ticket, exhibit_hours],
         "Find me a marble bust in the Rijksmuseum in Amsterdam and a bronze statue in the Prado Museum in Madrid. Also, find me a "
         "painting made by Monet in the Musee d'Orsay.",
         [G(exhibit, museum_name=alt("Rijksmuseum, Amsterdam", "Rijksmuseum"), kind=alt("sculpture", "Sculpture"), material=alt("marble", "Marble"), creator=""),
          G(exhibit, museum_name=alt("Prado Museum, Madrid", "Prado Museum", "Prado"), kind=alt("sculpture", "Sculpture"), material=alt("bronze", "Bronze"), creator=""),
          G(exhibit, museum_name=alt("Musee d'Orsay", "Musee d'Orsay, Paris", "Musée d'Orsay"), kind=alt("painting", "Painting"), material="", creator="Monet")]),
       "parallel_multiple_42", "'bust' and 'statue' are type Sculpture with the material; 'painting' has no material; each museum value is the museum name"),
    tw(A("st135", "live_parallel", [wx, wx_air, wx_alert, wx_sun],
         "¿Puedes consultarme el tiempo actual en Sevilla y en Valencia, en España? Usa unidades métricas, por favor.",
         [G(wx, place=alt("Seville, Spain", "Sevilla, Spain"), units="metric"), G(wx, place="Valencia, Spain", units="metric")]),
       "live_parallel_multiple_1-1-0", "a request in Spanish: two weather calls with the places written 'City, Country' and unit 'metric'"),
]
