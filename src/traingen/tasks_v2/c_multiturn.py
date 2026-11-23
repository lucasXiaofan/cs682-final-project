"""25 hand-written type-C tasks (multi-turn, executed, state-changing) on our 4 envs. Written by Claude Code.

Gold rule (BFCL's multi-turn checker): after every turn the env state must equal the gold state, and every execution result
of the gold calls of that turn must appear among the model's results. So the gold holds only the calls the user's request
needs; ID / SKU / device-id lookups the model must make (the state is hidden from it) are left OUT of the gold, so any
lookup route is accepted. A read is in the gold only when the user explicitly asks for that information.
"""
import copy

NB = {"notebooks": {
    "home": {"house": {"Plumber quote": {"body": "Rivera Plumbing quoted 420 for the boiler valve.", "tags": ["quotes"]},
                       "Paint colors": {"body": "Hall: Oat Linen. Bedroom: Fjord Blue."},
                       "Gutter cleaning": {"body": "Every April and October."}},
             "garden": {"Seed order": {"body": "Kale, chard, Thai basil."},
                        "Compost log": {"body": "Turned the pile on 2026-10-30."}}},
    "work": {"meetings": {"Standup notes": {"body": "Ship the export fix before Friday."},
                          "Q1 planning": {"body": "Draft the roadmap by January 9 and share with the leads."}},
             "ideas": {"Podcast pitch": {"body": "An episode on tide pools and the people who count them every spring."}}}},
    "open_book": None}
AG = {"owner": "Dana", "events": {
    "ev1": {"title": "Dentist", "date": "2026-12-04", "start": "09:00", "end": "09:45", "location": "Elm Dental", "attendees": [], "reminder_min": None},
    "ev2": {"title": "Design review", "date": "2026-12-04", "start": "13:00", "end": "14:00", "location": "Room 4B", "attendees": ["mika@ex.co"], "reminder_min": 15},
    "ev3": {"title": "Yoga", "date": "2026-12-05", "start": "08:00", "end": "09:00", "location": "Studio Nine", "attendees": [], "reminder_min": None},
    "ev4": {"title": "Book club", "date": "2026-12-07", "start": "19:00", "end": "21:00", "location": "Cafe Lumen", "attendees": ["Ines", "Rob"], "reminder_min": None}}}
PS = {"catalog": {
    "D101": {"name": "Oat milk 1L", "aisle": "dairy", "price": 2.49, "stock": 12},
    "D102": {"name": "Greek yogurt 500g", "aisle": "dairy", "price": 3.10, "stock": 8},
    "D103": {"name": "Salted butter 250g", "aisle": "dairy", "price": 2.95, "stock": 5},
    "B201": {"name": "Sourdough loaf", "aisle": "bakery", "price": 4.50, "stock": 6},
    "B202": {"name": "Rye crackers", "aisle": "bakery", "price": 2.20, "stock": 10},
    "P301": {"name": "Basmati rice 2kg", "aisle": "pantry", "price": 5.80, "stock": 9},
    "P302": {"name": "Red lentils 1kg", "aisle": "pantry", "price": 3.40, "stock": 7},
    "F401": {"name": "Bananas (bunch)", "aisle": "produce", "price": 1.90, "stock": 20},
    "F402": {"name": "Baby spinach 200g", "aisle": "produce", "price": 2.60, "stock": 4}},
    "accounts": {"lena_k": "4821"}, "coupons": {"FRESH10": 10, "WEEKEND5": 5}, "shopper": None, "cart": {},
    "orders": {"o1000": {"items": {"F401": 2}, "total": 3.8, "slot": "Thursday evening", "status": "delivered"},
               "o1001": {"items": {"P301": 1}, "total": 5.8, "slot": "Monday morning", "status": "placed"}}}
HH = {"devices": {
    "lt_kitchen_1": {"kind": "light", "room": "kitchen", "name": "Kitchen ceiling", "on": True, "level": 80},
    "lt_kitchen_2": {"kind": "light", "room": "kitchen", "name": "Counter strip", "on": False, "level": 40},
    "pl_kitchen_1": {"kind": "plug", "room": "kitchen", "name": "Kettle plug", "on": False},
    "th_living_1": {"kind": "thermostat", "room": "living room", "name": "Living thermostat", "on": True, "target_c": 20.5},
    "lt_living_1": {"kind": "light", "room": "living room", "name": "Floor lamp", "on": True, "level": 60},
    "lk_front_1": {"kind": "lock", "room": "hallway", "name": "Front door", "locked": False},
    "lt_bed_1": {"kind": "light", "room": "bedroom", "name": "Bedside lamp", "on": False, "level": 30},
    "pl_office_1": {"kind": "plug", "room": "office", "name": "Desk heater", "on": True}},
    "routines": {}, "away_mode": False}
STATE = {"NotebookAPI": NB, "AgendaAPI": AG, "PantryShopAPI": PS, "HomeHubAPI": HH}
LOGIN = "shopper_sign_in(username='lena_k', pin='4821')"

T = []


def add(tid, classes, turns, gold, tweak=None):
    cfg = {c: copy.deepcopy(STATE[c]) for c in classes}
    if tweak: tweak(cfg)
    assert len(turns) == len(gold)
    T.append({"task_id": f"mt{tid}", "type": "C", "category": "multi_turn_base", "classes": classes,
              "initial_config": cfg, "turns": turns, "gold": gold})


# ------------------------------------------------------------------------------------------------ NotebookAPI
add(1, ["NotebookAPI"],
    ["Open my 'home' notebook and pin the note called 'Plumber quote' in the house folder.",
     "What notes do I have in the garden folder?",
     "Add the line 'Order garlic bulbs by Nov 30' to the seed order note.",
     "Tag that note with 'shopping'."],
    [["open_notebook(name='home')", "toggle_pin(folder='house', title='Plumber quote')"],
     ["note_titles(folder='garden')"],
     ["extend_note(folder='garden', title='Seed order', text='Order garlic bulbs by Nov 30')"],
     ["label_note(folder='garden', title='Seed order', tag='shopping')"]])
add(2, ["NotebookAPI"],
    ["In my work notebook, create a folder named 'archive'.",
     "Move the 'Q1 planning' note from meetings into archive.",
     "How many words are in my 'Podcast pitch' note in the ideas folder?",
     "Rename that note to 'Podcast pitch - tide pools'."],
    [["open_notebook(name='work')", "add_folder(folder='archive')"],
     ["relocate_note(title='Q1 planning', from_folder='meetings', to_folder='archive')"],
     ["word_total(folder='ideas', title='Podcast pitch')"],
     ["retitle_note(folder='ideas', title='Podcast pitch', new_title='Podcast pitch - tide pools')"]])
add(3, ["NotebookAPI"],
    ["Open the home notebook and find which note mentions 'Fjord Blue'.",
     "Add 'Kitchen: Sage Mist' as a new line to that note.",
     "Delete the 'Gutter cleaning' note from the house folder, I hired someone for it."],
    [["open_notebook(name='home')", "keyword_lookup(keyword='Fjord Blue')"],
     ["extend_note(folder='house', title='Paint colors', text='Kitchen: Sage Mist')"],
     ["trash_note(folder='house', title='Gutter cleaning')"]])

# ------------------------------------------------------------------------------------------------ AgendaAPI
add(4, ["AgendaAPI"],
    ["What's on my calendar for 2026-12-04?",
     "Move the dentist appointment to 2026-12-08 from 10:30 to 11:15.",
     "And set a reminder 60 minutes before it.",
     "Add jonas@ex.co to the design review."],
    [["day_agenda(date='2026-12-04')"],
     ["shift_event(event_id='ev1', date='2026-12-08', start='10:30', end='11:15')"],
     ["set_alert(event_id='ev1', minutes_before=60)"],
     ["invite_guest(event_id='ev2', guest='jonas@ex.co')"]])
add(5, ["AgendaAPI"],
    ["Find my book club event.",
     "Remove Rob from its guest list, he moved away.",
     "Schedule 'Pottery class' on 2026-12-07 from 17:00 to 18:30 at Clayhouse.",
     "Remind me 30 minutes before the pottery class."],
    [["find_events(keyword='book club')"],
     ["uninvite_guest(event_id='ev4', guest='Rob')"],
     ["schedule_event(title='Pottery class', date='2026-12-07', start='17:00', end='18:30', location='Clayhouse')"],
     ["set_alert(event_id='ev5', minutes_before=30)"]])
add(6, ["AgendaAPI"],
    ["I need a 90 minute block on 2026-12-04 between 09:00 and 18:00. When is the first free gap?",
     "Book that gap as 'Grant writing' at the library.",
     "Cancel my yoga on 2026-12-05."],
    [["first_free_gap(date='2026-12-04', duration_min=90)"],
     ["schedule_event(title='Grant writing', date='2026-12-04', start='09:45', end='11:15', location='library')"],
     ["drop_event(event_id='ev3')"]])

# ------------------------------------------------------------------------------------------------ PantryShopAPI
add(7, ["PantryShopAPI"],
    ["Sign me in, user lena_k, PIN 4821, and add 2 cartons of oat milk to my cart.",
     "Also one sourdough loaf and one bunch of bananas.",
     "Apply the code FRESH10, choose Saturday morning delivery, then place the order."],
    [[LOGIN, "basket_add(sku='D101', quantity=2)"],
     ["basket_add(sku='B201', quantity=1)", "basket_add(sku='F401', quantity=1)"],
     ["use_promo(code='FRESH10')", "choose_delivery(day='Saturday', window='morning')", "submit_order()"]])
add(8, ["PantryShopAPI"],
    ["Log in as lena_k with PIN 4821 and cancel my order o1001, I don't need the rice anymore.",
     "What's in the dairy aisle?",
     "Put 3 Greek yogurts in the cart.",
     "Actually, make that 2."],
    [[LOGIN, "withdraw_order(order_id='o1001')"],
     ["aisle_items(aisle='dairy')"],
     ["basket_add(sku='D102', quantity=3)"],
     ["basket_set_quantity(sku='D102', quantity=2)"]])
add(9, ["PantryShopAPI"],
    ["Sign in (lena_k, PIN 4821). Add 2 bags of red lentils and 1 bag of basmati rice.",
     "Take the rice out again.",
     "Use the promo WEEKEND5, pick Sunday evening delivery and place the order."],
    [[LOGIN, "basket_add(sku='P302', quantity=2)", "basket_add(sku='P301', quantity=1)"],
     ["basket_set_quantity(sku='P301', quantity=0)"],
     ["use_promo(code='WEEKEND5')", "choose_delivery(day='Sunday', window='evening')", "submit_order()"]])

# ------------------------------------------------------------------------------------------------ HomeHubAPI
add(10, ["HomeHubAPI"],
    ["Turn on the counter strip light in the kitchen.",
     "Dim the kitchen ceiling light to 35 percent.",
     "Set the living room thermostat to 22 degrees.",
     "How much energy is the kitchen using today?"],
    [["switch_device(device_id='lt_kitchen_2', on=True)"],
     ["dim(device_id='lt_kitchen_1', level=35)"],
     ["heat_to(device_id='th_living_1', celsius=22.0)"],
     ["energy_today(room='kitchen')"]])
add(11, ["HomeHubAPI"],
    ["Lock the front door.",
     "Create a daily routine called 'kettle-morning' that turns the kettle plug on at 06:45.",
     "Turn off the desk heater in the office."],
    [["bolt(device_id='lk_front_1', locked=True)"],
     ["add_routine(name='kettle-morning', time='06:45', device_id='pl_kitchen_1', action='on')"],
     ["switch_device(device_id='pl_office_1', on=False)"]])
add(12, ["HomeHubAPI"],
    ["Delete my night-lamp routine.",
     "Turn on the bedside lamp in the bedroom at 15 percent brightness.",
     "I'm heading out for the weekend, turn on away mode.",
     "Also set the living room thermostat down to 16 degrees."],
    [["delete_routine(name='night-lamp')"],
     ["dim(device_id='lt_bed_1', level=15)"],
     ["away(enabled=True)"],
     ["heat_to(device_id='th_living_1', celsius=16.0)"]],
    tweak=lambda c: c["HomeHubAPI"]["routines"].update({"night-lamp": {"time": "22:30", "device_id": "lt_bed_1", "action": "on"}}))

# ------------------------------------------------------------------------------------------------ NotebookAPI + AgendaAPI
add(13, ["NotebookAPI", "AgendaAPI"],
    ["Open my work notebook and show me the 'Q1 planning' note in meetings.",
     "Put a 'Roadmap draft' event on my calendar on 2027-01-08 from 14:00 to 15:30.",
     "Add the line 'Calendar block booked for Jan 8' to that planning note."],
    [["open_notebook(name='work')", "view_note(folder='meetings', title='Q1 planning')"],
     ["schedule_event(title='Roadmap draft', date='2027-01-08', start='14:00', end='15:30')"],
     ["extend_note(folder='meetings', title='Q1 planning', text='Calendar block booked for Jan 8')"]])
add(14, ["NotebookAPI", "AgendaAPI"],
    ["What do I have on 2026-12-07?",
     "In my home notebook, create a note 'Book club picks' in the house folder with the text 'Dec: The Glass Hotel'.",
     "Invite Maren to the book club event."],
    [["day_agenda(date='2026-12-07')"],
     ["open_notebook(name='home')", "compose_note(folder='house', title='Book club picks', body='Dec: The Glass Hotel')"],
     ["invite_guest(event_id='ev4', guest='Maren')"]])
add(15, ["NotebookAPI", "AgendaAPI"],
    ["Move my yoga on 2026-12-05 to 07:00-08:00 the same day.",
     "Open the work notebook and tag the 'Standup notes' note in meetings with 'urgent'.",
     "Also pin that note."],
    [["shift_event(event_id='ev3', date='2026-12-05', start='07:00', end='08:00')"],
     ["open_notebook(name='work')", "label_note(folder='meetings', title='Standup notes', tag='urgent')"],
     ["toggle_pin(folder='meetings', title='Standup notes')"]])

# ------------------------------------------------------------------------------------------------ PantryShopAPI + NotebookAPI
add(16, ["PantryShopAPI", "NotebookAPI"],
    ["Open my home notebook and show me the 'Seed order' note in the garden folder.",
     "Sign in to the grocery store as lena_k, PIN 4821, and add 2 bags of baby spinach.",
     "Add the line 'Spinach ordered from PantryShop' to the seed order note."],
    [["open_notebook(name='home')", "view_note(folder='garden', title='Seed order')"],
     [LOGIN, "basket_add(sku='F402', quantity=2)"],
     ["extend_note(folder='garden', title='Seed order', text='Spinach ordered from PantryShop')"]])
add(17, ["PantryShopAPI", "NotebookAPI"],
    ["What's the status of my grocery order o1000?",
     "Open my home notebook and create a note 'Grocery budget' in the house folder with the text 'Limit 60 per week'.",
     "Now sign in to the store as lena_k with PIN 4821 and add 4 packs of rye crackers."],
    [["order_status(order_id='o1000')"],
     ["open_notebook(name='home')", "compose_note(folder='house', title='Grocery budget', body='Limit 60 per week')"],
     [LOGIN, "basket_add(sku='B202', quantity=4)"]])
add(18, ["PantryShopAPI", "NotebookAPI"],
    ["Open my work notebook and make a folder called 'office snacks'.",
     "Log in to the store as lena_k / 4821 and put 1 salted butter and 6 bunches of bananas in the cart.",
     "Pick Friday afternoon delivery and place the order.",
     "Write a note 'Snack order' in office snacks with the text 'Ordered butter and bananas for Friday'."],
    [["open_notebook(name='work')", "add_folder(folder='office snacks')"],
     [LOGIN, "basket_add(sku='D103', quantity=1)", "basket_add(sku='F401', quantity=6)"],
     ["choose_delivery(day='Friday', window='afternoon')", "submit_order()"],
     ["compose_note(folder='office snacks', title='Snack order', body='Ordered butter and bananas for Friday')"]])

# ------------------------------------------------------------------------------------------------ HomeHubAPI + AgendaAPI
add(19, ["HomeHubAPI", "AgendaAPI"],
    ["What's on my calendar for 2026-12-05?",
     "Make a daily routine 'yoga-heat' that switches the living room thermostat on at 07:30.",
     "Set a reminder 45 minutes before my yoga class."],
    [["day_agenda(date='2026-12-05')"],
     ["add_routine(name='yoga-heat', time='07:30', device_id='th_living_1', action='on')"],
     ["set_alert(event_id='ev3', minutes_before=45)"]])
add(20, ["HomeHubAPI", "AgendaAPI"],
    ["Schedule 'Electrician visit' on 2026-12-09 from 10:00 to 12:00 at home.",
     "Unlock the front door so they can get in.",
     "Turn off the floor lamp in the living room."],
    [["schedule_event(title='Electrician visit', date='2026-12-09', start='10:00', end='12:00', location='home')"],
     ["bolt(device_id='lk_front_1', locked=False)"],
     ["switch_device(device_id='lt_living_1', on=False)"]],
    tweak=lambda c: c["HomeHubAPI"]["devices"]["lk_front_1"].update(locked=True))
add(21, ["HomeHubAPI", "AgendaAPI"],
    ["Cancel my design review on 2026-12-04.",
     "Turn on the kettle plug.",
     "Invite Tobi to my book club event."],
    [["drop_event(event_id='ev2')"],
     ["switch_device(device_id='pl_kitchen_1', on=True)"],
     ["invite_guest(event_id='ev4', guest='Tobi')"]])

# ------------------------------------------------------------------------------------------------ PantryShopAPI + AgendaAPI
add(22, ["PantryShopAPI", "AgendaAPI"],
    ["Sign in to the store (lena_k, PIN 4821) and add 2 sourdough loaves for my dinner party.",
     "Deliver them Monday afternoon and place the order.",
     "Add 'Dinner party' to my calendar on 2026-12-07 from 18:00 to 19:00."],
    [[LOGIN, "basket_add(sku='B201', quantity=2)"],
     ["choose_delivery(day='Monday', window='afternoon')", "submit_order()"],
     ["schedule_event(title='Dinner party', date='2026-12-07', start='18:00', end='19:00')"]])
add(23, ["PantryShopAPI", "AgendaAPI"],
    ["Find my book club event.",
     "Move it to 2026-12-14, same time.",
     "Sign in as lena_k with PIN 4821 and add 3 Greek yogurts and 2 packs of rye crackers for the snacks."],
    [["find_events(keyword='book club')"],
     ["shift_event(event_id='ev4', date='2026-12-14', start='19:00', end='21:00')"],
     [LOGIN, "basket_add(sku='D102', quantity=3)", "basket_add(sku='B202', quantity=2)"]])

# ------------------------------------------------------------------------------------------------ HomeHubAPI + NotebookAPI
add(24, ["HomeHubAPI", "NotebookAPI"],
    ["Open the home notebook and show me the 'Paint colors' note in the house folder.",
     "Set the bedside lamp in the bedroom to 50 percent.",
     "Add the line 'Bedside lamp set to 50' to the paint colors note."],
    [["open_notebook(name='home')", "view_note(folder='house', title='Paint colors')"],
     ["dim(device_id='lt_bed_1', level=50)"],
     ["extend_note(folder='house', title='Paint colors', text='Bedside lamp set to 50')"]])
add(25, ["HomeHubAPI", "NotebookAPI"],
    ["Turn on away mode.",
     "Open my home notebook and add a folder called 'trips'.",
     "In trips, write a note 'Weekend away' with the text 'Away mode on, heater off'.",
     "Turn off the desk heater in the office."],
    [["away(enabled=True)"],
     ["open_notebook(name='home')", "add_folder(folder='trips')"],
     ["compose_note(folder='trips', title='Weekend away', body='Away mode on, heater off')"],
     ["switch_device(device_id='pl_office_1', on=False)"]])

TASKS = T
