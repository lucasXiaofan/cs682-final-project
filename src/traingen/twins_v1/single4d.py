"""Single-turn twins, batch 4d (2026-11-30): value_surface_form parents (simple one-tool schemas). The value the user says is wider
or in another form than the one the schema wants: a dish name with the extra word 'Recipe', a date in words, a noun for a type
('hybrid car' -> 'hybrid'). One tool each; new domains, names and values."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- simple_python_355: the dish is 'Lemon Chicken' (the word 'Recipe' is not part of its name); the site keeps its '.com'
protein = F("dish_nutrition.get_protein", "Retrieve the amount of protein in grams from a specific dish on a given website." + PY,
            site=P("string", "The food website that has the dish."), dish=P("string", "Name of the dish."),
            course=P("string", "Specific course of the meal for the dish (optional, could be 'Starter', 'Main', 'Dessert').", default=""))

# ---- simple_python_382: '3rd February 2026' is a date in words; 'a double room for three nights' -> bed_type 'double', nights 3
room = F("lodging.reserve_room", "Reserve a room with a specified bed type for a particular number of nights starting from a specific date." + PY,
         property_name=P("string", "The name of the property."), town=P("string", "The city in which the property is located."),
         bed_type=P("string", "The bed type of the room to be reserved."), check_in=P("string", "The check-in date for the reservation."),
         num_nights=P("integer", "The number of nights for which the room is reserved."))

# ---- simple_python_55: 'hybrid car' is vehicle_type 'hybrid'; 'detailed information' is detailed=True
carsys = F("car_tech.get_system_info", "Retrieve information about the structure and functioning of a vehicle's system." + PY,
           vehicle_type=P("string", "Type of vehicle you want information about."),
           detailed=P("boolean", "Indicate if you want a detailed description of the system.", default=False))

TASKS = [
    tw(A("st236", "simple_python", [protein], "How many grams of protein are in the Lemon Chicken Recipe from Allrecipes.com?",
         [G(protein, site="Allrecipes.com", dish=alt("Lemon Chicken", "Lemon Chicken Recipe"), course="")]),
       "simple_python_355", "the dish name is 'Lemon Chicken' (without 'Recipe'); the optional course is left empty"),
    tw(A("st237", "simple_python", [room], "Reserve a double room for three nights at the Marriott in Boston, starting from 3rd February 2026.",
         [G(room, property_name=alt("Marriott", "Marriott Hotel"), town="Boston", bed_type="double",
            check_in=alt("2026-02-03", "02/03/2026", "Feb 3, 2026", "February 3, 2026", "3rd February 2026"), num_nights=3)]),
       "simple_python_382", "the date in words is written as a date value; 'three nights' is the integer 3; the bed type is the word 'double'"),
    tw(A("st238", "simple_python", [carsys], "Find me detailed information about the engine system of a hybrid car",
         [G(carsys, vehicle_type="hybrid", detailed=True)]),
       "simple_python_55", "'hybrid car' is the vehicle type 'hybrid'; 'detailed information' is detailed=True"),
]
