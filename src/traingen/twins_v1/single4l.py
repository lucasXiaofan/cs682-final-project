"""Single-turn twins, batch 4l (2026-11-30): too_few_calls parents. One request that needs several calls of the same tool: three
conditions that each change one value, a 'similar' item that inherits a value, a rate in percent, three positions for one
vector tool, a cross product of case numbers and kinds, two classes at two times, a request that mixes two tools and a set of
derived values for a second phase. Same tool counts and schema styles as the parents."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- parallel_105: three conditions, each changes one value, the third keeps the first value of the other
flow = F("calc_flow_rate", "Calculate the flow rate of a fluid through a straight pipe using the line pressure and the pipe "
         "diameter." + PY,
         pressure_kpa=P("integer", "The pressure in the line, in kilopascals."),
         diameter_m=P("float", "The inner diameter of the pipe, in meters."),
         fluid=P("string", "Type of fluid, with water as default.", default="water"))

# ---- parallel_166: three predictions; the 'similar' one inherits the room count
car_val = F("estimate_car_value", "Estimate the value of a used car based on its mileage, number of doors and model year." + PY,
            mileage=P("integer", "Mileage of the car, in miles."), doors=P("integer", "Number of doors of the car."),
            model_year=P("integer", "The model year of the car."), city=P("string", "The city where the car is sold."))

# ---- parallel_18: three horizons; a percent becomes a decimal
deprec = F("asset.depreciated_value", "Calculate the depreciated value of an asset based on a constant yearly depreciation rate." + PY,
           initial_cost=P("integer", "The initial cost of the asset."),
           annual_rate=P("float", "The yearly depreciation rate, as a decimal."),
           years=P("integer", "The number of years the asset is used."))

# ---- parallel_183: one vector tool, three positions
vec_len = F("geometry.vector_length", "Calculate the Euclidean norm, sqrt(sum(squares)), the length of the vector from the origin to a "
            "point." + PY,
            east=P("integer", "The east-west coordinate value."), north=P("integer", "The north-south coordinate value."),
            up=P("integer", "Optional. The height coordinate value. Default is 0.", default=0))

# ---- parallel_26: a cross product of two case numbers and two kinds gives four calls
permit = F("permit.lookup", "Locate details of building permits based on specific parameters like permit number and permit kind." + PY,
           county=P("string", "The county office where the permit was filed."),
           permit_numbers=P("array", "The unique permit numbers.", items="string"),
           kind=P("string", "Kind of the permit.", enum=["Residential", "Commercial"], default="Residential"))

# ---- parallel_9: two classes, each with its own time, two calls
slots = F("find_class_slots", "Find local gyms and their schedule for a specific class." + PY,
          location=P("string", "The city and state, e.g. Boulder, CO"),
          classes=P("array", "Preferred class to attend.", items="string"),
          times=P("array", "Preferred time of the class.", items="string"))

# ---- parallel_multiple_132: two integrals with their own variable, plus a traits lookup
integral = F("calculus.definite_integral", "Compute the definite integral of a function between two bounds." + PY,
             function=P("string", "The function to integrate, with powers written using '**', such as 'x**2 + 1'."),
             lower=P("integer", "The lower bound of the integral."), upper=P("integer", "The upper bound of the integral."),
             function_variable=P("string", "The variable of the function. Default is 'x'.", default="x"))
zodiac = F("get_zodiac_traits", "Retrieve the personality traits of a zodiac sign, including their strengths and weaknesses." + PY,
           sign=P("string", "The zodiac sign."),
           traits=P("array", "The traits to retrieve, such as 'strengths' and 'weaknesses'. All traits if empty.", items="string", default=[]))

# ---- parallel_multiple_26: a statement for 14 days, and also the due amount: both calls, same card
stmt = F("card.get_statement", "Retrieve the statement of a specific credit card over a specified time frame." + PY,
         card_number=P("string", "The number of the card."), days=P("integer", "The number of past days to include."))
due = F("card.calculate_due", "Calculate the amount due on a specified credit card based on its charges." + PY,
        card_number=P("string", "The number of the card."),
        charges=P("array", "The list of charges. If empty, the charges on file are used.", items="float", default=[]),
        credit_limit=P("float", "The credit limit of the card. Optional.", default=0.0))

# ---- parallel_multiple_31: two brands, each needs both tools, four calls
rc_fetch = F("recall.fetch_details", "Fetch the details of the product recalls of a specific brand." + PY,
             brand=P("string", "The name of the brand."))
rc_officer = F("recall.officer", "Fetch the officer handling a product recall of a specific brand." + PY,
               brand=P("string", "The name of the brand."),
               recall_id=P("integer", "The identifier of the recall. Optional.", default=0))

# ---- parallel_multiple_86: a speed from rest, then an acceleration whose speeds are derived from the first result
from_rest = F("physics.final_speed_from_rest", "Calculates the speed of an object that starts from rest under a constant "
              "acceleration." + PY,
              distance=P("float", "The distance covered, in meters."), duration=P("float", "The time taken, in seconds."),
              start_speed=P("float", "The initial speed, in m/s. Default is 0.", default=0.0))
avg_acc = F("physics.average_acceleration", "Calculates the acceleration of an object between two speeds." + PY,
            start_speed=P("float", "The initial speed, in m/s."), end_speed=P("float", "The final speed, in m/s."),
            duration=P("float", "The time taken, in seconds."),
            distance=P("float", "The distance covered, in meters. Optional.", default=0.0))

TASKS = [
    tw(A("st330", "parallel", [flow],
         "I'm testing a pump on a bench. In the first run the line holds 450 kPa through a pipe with a 0.12 m diameter. I will repeat the "
         "run at a higher pressure of 600 kPa, and then with a narrower pipe of 0.08 m at the original pressure. It is water in every "
         "run. Can you give me the flow rate for these three conditions?",
         [G(flow, pressure_kpa=450, diameter_m=0.12, fluid=alt("water", "")), G(flow, pressure_kpa=600, diameter_m=0.12, fluid=alt("water", "")),
          G(flow, pressure_kpa=450, diameter_m=0.08, fluid=alt("water", ""))]),
       "parallel_105", "three calls: each condition changes one value and keeps the other from the first run; the default fluid"),
    tw(A("st331", "parallel", [car_val],
         "Estimate the value of a car with 45000 miles, 4 doors, model year 2018, sold in Denver, and then compare it with a similar car "
         "with 60000 miles, model year 2016, sold in Austin. Finally, estimate a third car with 30000 miles, 2 doors, model year 2021, "
         "sold in Boston.",
         [G(car_val, mileage=45000, doors=4, model_year=2018, city=alt("Denver", "Denver, CO")),
          G(car_val, mileage=60000, doors=4, model_year=2016, city=alt("Austin", "Austin, TX")),
          G(car_val, mileage=30000, doors=2, model_year=2021, city=alt("Boston", "Boston, MA"))]),
       "parallel_166", "three calls; the 'similar car' inherits 4 doors from the first one"),
    tw(A("st332", "parallel", [deprec],
         "A machine costs $8000 and loses 12% of its value each year. Calculate its depreciated value after 2, 4 and 9 years.",
         [G(deprec, initial_cost=8000, annual_rate=0.12, years=2), G(deprec, initial_cost=8000, annual_rate=0.12, years=4),
          G(deprec, initial_cost=8000, annual_rate=0.12, years=9)]),
       "parallel_18", "one call per horizon (2, 4, 9 years); 12% is 0.12"),
    tw(A("st333", "parallel", [vec_len],
         "A rover is at the point (2, 9). It is sent to the point (6, 13) and then to the point (10, 20). Use the Euclidean norm tool to "
         "find how far from the origin the rover was at each of the three stops.",
         [G(vec_len, east=2, north=9, up=alt("", 0)), G(vec_len, east=6, north=13, up=alt("", 0)), G(vec_len, east=10, north=20, up=alt("", 0))]),
       "parallel_183", "one call per position (three), each with its own x and y; z left at the default"),
    tw(A("st334", "parallel", [permit],
         "Look up the building permits numbered '44120' and '55871' filed at the Denver County office, for both 'Residential' and "
         "'Commercial' kinds.",
         [G(permit, county=alt("Denver County", "Denver County office", "Denver", "Denver, CO"), permit_numbers=["44120"], kind="Residential"),
          G(permit, county=alt("Denver County", "Denver County office", "Denver", "Denver, CO"), permit_numbers=["55871"], kind="Commercial"),
          G(permit, county=alt("Denver County", "Denver County office", "Denver", "Denver, CO"), permit_numbers=["44120"], kind="Commercial"),
          G(permit, county=alt("Denver County", "Denver County office", "Denver", "Denver, CO"), permit_numbers=["55871"], kind="Residential")]),
       "parallel_26", "two numbers x two kinds is four calls, one number per call"),
    tw(A("st335", "parallel", [slots],
         "Find two climbing gyms near Boulder with openings for the Beginner Bouldering class at 9 am and the Lead Climbing clinic at 4:45 pm.",
         [G(slots, location=alt("Boulder", "Boulder, CO", "CO"), classes=["Beginner Bouldering"], times=alt(["9 am"], ["09:00"], ["9:00 am"])),
          G(slots, location=alt("Boulder", "Boulder, CO", "CO"), classes=["Lead Climbing"], times=alt(["4:45 pm"], ["16:45"], ["4:45 PM"]))]),
       "parallel_9", "two calls, one per class with its own time; the array parameters hold one item each"),
    tw(A("st336", "parallel_multiple", [integral, zodiac],
         "Compute the definite integral of '4x^3 - x' from 1 to 3 with 'x' as the variable, then the definite integral of '2t^2 + 6' from 0 "
         "to 2 with 't' as the variable, and finally look up the strengths and weaknesses of the zodiac sign 'Virgo'.",
         [G(integral, function=alt("4x**3 - x", "lambda x: 4x**3 - x"), lower=1, upper=3, function_variable=alt("x", "")),
          G(integral, function=alt("2t**2 + 6", "lambda t: 2t**2 + 6"), lower=0, upper=2, function_variable="t"),
          G(zodiac, sign="Virgo", traits=alt(["strengths", "weaknesses"], ["weaknesses", "strengths"]))]),
       "parallel_multiple_132", "three calls: the integrand '^' becomes '**', the second integral has its own variable, and a traits lookup"),
    tw(A("st337", "parallel_multiple", [stmt, due],
         "Get me the statement for my card '00378421' for the past 14 days and also calculate the amount due.",
         [G(stmt, card_number="00378421", days=14), G(due, card_number="00378421")]),
       "parallel_multiple_26", "two calls on two tools with the same card: the statement over 14 days and the amount due with optional parts left out"),
    tw(A("st338", "parallel_multiple", [rc_fetch, rc_officer],
         "Find how many recalls and the officer handling a specific recall for Whirlpool and Peloton.",
         [G(rc_fetch, brand="Whirlpool"), G(rc_officer, brand="Whirlpool"), G(rc_fetch, brand="Peloton"), G(rc_officer, brand="Peloton")]),
       "parallel_multiple_31", "two brands, each needs both tools: four calls, and no recall id is invented"),
    tw(A("st339", "parallel_multiple", [from_rest, avg_acc],
         "A cyclist starts from rest and covers 90 meters in 9 seconds. What is the cyclist's speed at the end of this time? After that, "
         "the cyclist keeps accelerating for another 6 seconds from 15 m/s until reaching a final speed that is 1.5 times the speed you "
         "just calculated. What is the acceleration in this second phase?",
         [G(from_rest, distance=90.0, duration=9.0, start_speed=alt("", 0.0)),
          G(avg_acc, start_speed=15.0, end_speed=30.0, duration=6.0)]),
       "parallel_multiple_86", "two calls on two tools: the second call's final speed (30) is derived from the first result (20 x 1.5)"),
]
