"""102 hand-written v3 type-C tasks (multi-turn, executed, state-changing) on our 4 envs with NEW initial states.
Written by Claude Code. Same gold rule as tasks_v2.c_multiturn: the gold holds only the calls the user's request needs; id /
SKU / device-id lookups the model must make are left out, so any lookup route is accepted. A read is in the gold only when
the user explicitly asks for that information. validate_tasks replays every gold path on the env.
"""
import copy

NB = {"notebooks": {
    "studio": {"clients": {"Harbor Cafe logo": {"body": "Wants teal and cream. Deadline Dec 12."},
                           "Bakery menu": {"body": "Two pages, A4, prices in euros.", "tags": ["print"]}},
               "invoices": {"November": {"body": "Harbor Cafe 600. Bakery 350."}},
               "ideas": {"Zine": {"body": "A small zine about harbor birds."}}},
    "family": {"recipes": {"Lentil soup": {"body": "Red lentils, carrot, cumin, lemon."},
                           "Pancakes": {"body": "Flour, milk, eggs, a pinch of salt."}},
               "trips": {"Lake weekend": {"body": "Cabin booked for March 6. Bring canoe paddles."}},
               "school": {"Field trip forms": {"body": "Sign and return by Friday."}}}},
    "open_book": None}
AG = {"owner": "Rui", "events": {
    "ev1": {"title": "Physio", "date": "2027-01-11", "start": "08:30", "end": "09:15", "location": "Northside Clinic", "attendees": [], "reminder_min": None},
    "ev2": {"title": "Team sync", "date": "2027-01-11", "start": "10:00", "end": "10:30", "location": "Room 2A", "attendees": ["ana@corp.io", "li@corp.io"], "reminder_min": 10},
    "ev3": {"title": "Lunch with Bea", "date": "2027-01-11", "start": "12:30", "end": "13:30", "location": "Olive Tree", "attendees": ["Bea"], "reminder_min": None},
    "ev4": {"title": "Choir rehearsal", "date": "2027-01-12", "start": "19:00", "end": "21:00", "location": "St. Mark's Hall", "attendees": [], "reminder_min": None},
    "ev5": {"title": "Car service", "date": "2027-01-14", "start": "08:00", "end": "10:00", "location": "Kwik Garage", "attendees": [], "reminder_min": None}}}
PS = {"catalog": {
    "K11": {"name": "Free-range eggs 12", "aisle": "dairy", "price": 4.20, "stock": 10},
    "K12": {"name": "Cheddar 400g", "aisle": "dairy", "price": 5.50, "stock": 6},
    "K13": {"name": "Whole milk 2L", "aisle": "dairy", "price": 2.30, "stock": 15},
    "N21": {"name": "Rolled oats 1kg", "aisle": "pantry", "price": 3.10, "stock": 8},
    "N22": {"name": "Chickpeas can", "aisle": "pantry", "price": 0.95, "stock": 24},
    "N23": {"name": "Olive oil 750ml", "aisle": "pantry", "price": 8.90, "stock": 5},
    "V31": {"name": "Carrots 1kg", "aisle": "produce", "price": 1.40, "stock": 18},
    "V32": {"name": "Avocados (2)", "aisle": "produce", "price": 3.00, "stock": 7},
    "V33": {"name": "Lemons (4)", "aisle": "produce", "price": 2.10, "stock": 9},
    "Z41": {"name": "Frozen peas 1kg", "aisle": "frozen", "price": 2.60, "stock": 11},
    "Z42": {"name": "Vanilla ice cream 1L", "aisle": "frozen", "price": 4.80, "stock": 4}},
    "accounts": {"omar_t": "1907"}, "coupons": {"SAVE15": 15, "HELLO5": 5}, "shopper": None, "cart": {},
    "orders": {"o2000": {"items": {"V31": 2}, "total": 2.8, "slot": "Tuesday morning", "status": "delivered"},
               "o2001": {"items": {"N23": 1, "K12": 1}, "total": 14.4, "slot": "Saturday evening", "status": "placed"}}}
HH = {"devices": {
    "lt_hall_1": {"kind": "light", "room": "hallway", "name": "Hall pendant", "on": False, "level": 50},
    "lt_den_1": {"kind": "light", "room": "den", "name": "Reading lamp", "on": True, "level": 70},
    "lt_den_2": {"kind": "light", "room": "den", "name": "Shelf strip", "on": False, "level": 20},
    "th_den_1": {"kind": "thermostat", "room": "den", "name": "Den thermostat", "on": True, "target_c": 19.0},
    "th_bed_1": {"kind": "thermostat", "room": "bedroom", "name": "Bedroom thermostat", "on": False, "target_c": 17.0},
    "pl_den_1": {"kind": "plug", "room": "den", "name": "TV plug", "on": True},
    "pl_garage_1": {"kind": "plug", "room": "garage", "name": "Charger plug", "on": False},
    "lk_back_1": {"kind": "lock", "room": "kitchen", "name": "Back door", "locked": True},
    "lk_garage_1": {"kind": "lock", "room": "garage", "name": "Garage door", "locked": False},
    "lt_porch_1": {"kind": "light", "room": "porch", "name": "Porch light", "on": False, "level": 100}},
    "routines": {"night-porch": {"time": "21:00", "device_id": "lt_porch_1", "action": "on"}}, "away_mode": False}
STATE = {"NotebookAPI": NB, "AgendaAPI": AG, "PantryShopAPI": PS, "HomeHubAPI": HH}
IN = "shopper_sign_in(username='omar_t', pin='1907')"
ST = "open_notebook(name='studio')"
FA = "open_notebook(name='family')"

T = []


def add(classes, turns, gold, tweak=None):
    cfg = {c: copy.deepcopy(STATE[c]) for c in classes}
    if tweak: tweak(cfg)
    assert len(turns) == len(gold)
    T.append({"task_id": f"mt{len(T) + 1}", "type": "C", "category": "multi_turn_base", "classes": classes,
              "initial_config": cfg, "turns": turns, "gold": gold})


N, A_, P_, H = ["NotebookAPI"], ["AgendaAPI"], ["PantryShopAPI"], ["HomeHubAPI"]

# ================================================================================================ NotebookAPI (18)
add(N, ["Open the studio notebook and show me the Harbor Cafe logo note in clients.",
        "Add the line 'Client approved the teal version' to it.",
        "Tag it 'approved' and pin it."],
    [[ST, "view_note(folder='clients', title='Harbor Cafe logo')"],
     ["extend_note(folder='clients', title='Harbor Cafe logo', text='Client approved the teal version')"],
     ["label_note(folder='clients', title='Harbor Cafe logo', tag='approved')", "toggle_pin(folder='clients', title='Harbor Cafe logo')"]])
add(N, ["In my family notebook, make a folder called 'garden'.",
        "Create a note 'Spring beds' there with the text 'Peas, radish, spinach'.",
        "How many words does the lentil soup recipe have?"],
    [[FA, "add_folder(folder='garden')"],
     ["compose_note(folder='garden', title='Spring beds', body='Peas, radish, spinach')"],
     ["word_total(folder='recipes', title='Lentil soup')"]])
add(N, ["Open studio and rename the 'Zine' note in ideas to 'Harbor birds zine'.",
        "Move it to the clients folder, the print shop commissioned it.",
        "Tag it 'print'."],
    [[ST, "retitle_note(folder='ideas', title='Zine', new_title='Harbor birds zine')"],
     ["relocate_note(title='Harbor birds zine', from_folder='ideas', to_folder='clients')"],
     ["label_note(folder='clients', title='Harbor birds zine', tag='print')"]])
add(N, ["Open the family notebook. Which note mentions 'canoe'?",
        "Add 'Rent life jackets in town' to that note.",
        "Delete the 'Field trip forms' note in school, I already returned them."],
    [[FA, "keyword_lookup(keyword='canoe')"],
     ["extend_note(folder='trips', title='Lake weekend', text='Rent life jackets in town')"],
     ["trash_note(folder='school', title='Field trip forms')"]])
add(N, ["Open studio and add a December note in invoices with 'Harbor Cafe 450'.",
        "Also add 'Paid on Nov 30' to the November note.",
        "List the notes in invoices."],
    [[ST, "compose_note(folder='invoices', title='December', body='Harbor Cafe 450')"],
     ["extend_note(folder='invoices', title='November', text='Paid on Nov 30')"],
     ["note_titles(folder='invoices')"]])
add(N, ["In the family notebook, pin the pancakes recipe.",
        "Tag it 'weekend'.",
        "Show me what folders the family notebook has."],
    [[FA, "toggle_pin(folder='recipes', title='Pancakes')"],
     ["label_note(folder='recipes', title='Pancakes', tag='weekend')"],
     ["show_folders()"]])
add(N, ["Which notebooks do I have?",
        "Open studio and create a folder 'archive'.",
        "Move the Bakery menu note from clients into archive.",
        "Unpin... actually just tag it 'done'."],
    [["show_notebooks()"],
     [ST, "add_folder(folder='archive')"],
     ["relocate_note(title='Bakery menu', from_folder='clients', to_folder='archive')"],
     ["label_note(folder='archive', title='Bakery menu', tag='done')"]])
add(N, ["Open the family notebook and read me the lentil soup recipe.",
        "Add 'Finish with olive oil' to it.",
        "Rename it to 'Red lentil soup'."],
    [[FA, "view_note(folder='recipes', title='Lentil soup')"],
     ["extend_note(folder='recipes', title='Lentil soup', text='Finish with olive oil')"],
     ["retitle_note(folder='recipes', title='Lentil soup', new_title='Red lentil soup')"]])
add(N, ["Open studio. I need a new folder 'prospects'.",
        "Write a note 'Ferry company' there: 'Asked for a quote on timetable posters'.",
        "Tag it 'lead' and pin it."],
    [[ST, "add_folder(folder='prospects')"],
     ["compose_note(folder='prospects', title='Ferry company', body='Asked for a quote on timetable posters')"],
     ["label_note(folder='prospects', title='Ferry company', tag='lead')", "toggle_pin(folder='prospects', title='Ferry company')"]])
add(N, ["Open the family notebook and search for 'lemon'.",
        "Add 'Use two lemons, not one' to the note that came up.",
        "How many words is that note now?"],
    [[FA, "keyword_lookup(keyword='lemon')"],
     ["extend_note(folder='recipes', title='Lentil soup', text='Use two lemons, not one')"],
     ["word_total(folder='recipes', title='Lentil soup')"]])
add(N, ["In studio, delete the Zine note in ideas.",
        "Then create an idea note 'Tide chart print' with 'Risograph, two colors'.",
        "And tag it 'risograph'."],
    [[ST, "trash_note(folder='ideas', title='Zine')"],
     ["compose_note(folder='ideas', title='Tide chart print', body='Risograph, two colors')"],
     ["label_note(folder='ideas', title='Tide chart print', tag='risograph')"]])
add(N, ["Open family and make a 'holidays' folder.",
        "Move the Lake weekend note from trips to holidays.",
        "Add 'Check ice conditions first' to it.",
        "List what's in holidays."],
    [[FA, "add_folder(folder='holidays')"],
     ["relocate_note(title='Lake weekend', from_folder='trips', to_folder='holidays')"],
     ["extend_note(folder='holidays', title='Lake weekend', text='Check ice conditions first')"],
     ["note_titles(folder='holidays')"]])
add(N, ["Open the studio notebook and tag the November invoice 'paid'.",
        "Pin the Harbor Cafe logo note in clients.",
        "List the notes in clients."],
    [[ST, "label_note(folder='invoices', title='November', tag='paid')"],
     ["toggle_pin(folder='clients', title='Harbor Cafe logo')"],
     ["note_titles(folder='clients')"]])
add(N, ["Open family. Create a school note 'Parent evening' with 'Thursday 18:00, room 12'.",
        "Delete the field trip forms note.",
        "Tag the parent evening note 'school'."],
    [[FA, "compose_note(folder='school', title='Parent evening', body='Thursday 18:00, room 12')"],
     ["trash_note(folder='school', title='Field trip forms')"],
     ["label_note(folder='school', title='Parent evening', tag='school')"]])
add(N, ["Open studio and show me the Bakery menu note.",
        "Add 'Switch prices to whole euros' to it.",
        "Rename it 'Bakery menu v2'."],
    [[ST, "view_note(folder='clients', title='Bakery menu')"],
     ["extend_note(folder='clients', title='Bakery menu', text='Switch prices to whole euros')"],
     ["retitle_note(folder='clients', title='Bakery menu', new_title='Bakery menu v2')"]])
add(N, ["Open family and add a recipe note 'Granola' with 'Oats, honey, almonds, 160 C for 25 min'.",
        "Pin it.",
        "Also tag the pancakes note 'kids'."],
    [[FA, "compose_note(folder='recipes', title='Granola', body='Oats, honey, almonds, 160 C for 25 min')"],
     ["toggle_pin(folder='recipes', title='Granola')"],
     ["label_note(folder='recipes', title='Pancakes', tag='kids')"]])
add(N, ["Open studio and search for 'deadline'.",
        "Add 'Deadline moved to Dec 15' to that note.",
        "Tag it 'urgent'."],
    [[ST, "keyword_lookup(keyword='deadline')"],
     ["extend_note(folder='clients', title='Harbor Cafe logo', text='Deadline moved to Dec 15')"],
     ["label_note(folder='clients', title='Harbor Cafe logo', tag='urgent')"]])
add(N, ["Open the family notebook and make a folder 'chores'.",
        "Write a chores note 'Rota' with 'Mon bins, Wed laundry, Sat hoover'.",
        "Rename the rota to 'Weekly rota'."],
    [[FA, "add_folder(folder='chores')"],
     ["compose_note(folder='chores', title='Rota', body='Mon bins, Wed laundry, Sat hoover')"],
     ["retitle_note(folder='chores', title='Rota', new_title='Weekly rota')"]])

# ================================================================================================ AgendaAPI (18)
add(A_, ["What's on 2027-01-11?",
         "Move lunch with Bea to 13:00-14:00 the same day.",
         "Set a 20 minute reminder for it."],
    [["day_agenda(date='2027-01-11')"],
     ["shift_event(event_id='ev3', date='2027-01-11', start='13:00', end='14:00')"],
     ["set_alert(event_id='ev3', minutes_before=20)"]])
add(A_, ["Find my choir rehearsal.",
         "Invite Marta to it.",
         "And set a reminder 90 minutes before."],
    [["find_events(keyword='choir')"],
     ["invite_guest(event_id='ev4', guest='Marta')"],
     ["set_alert(event_id='ev4', minutes_before=90)"]])
add(A_, ["I need 60 minutes free on 2027-01-11 between 09:00 and 18:00. When's the first gap?",
         "Book it as 'Budget review' in Room 2A.",
         "Invite li@corp.io to the budget review."],
    [["first_free_gap(date='2027-01-11', duration_min=60)"],
     ["schedule_event(title='Budget review', date='2027-01-11', start='10:30', end='11:30', location='Room 2A')"],
     ["invite_guest(event_id='ev6', guest='li@corp.io')"]])
add(A_, ["Cancel the car service on 2027-01-14.",
         "Schedule 'Car service' on 2027-01-15 from 08:00 to 10:00 at Kwik Garage instead.",
         "Remind me an hour before."],
    [["drop_event(event_id='ev5')"],
     ["schedule_event(title='Car service', date='2027-01-15', start='08:00', end='10:00', location='Kwik Garage')"],
     ["set_alert(event_id='ev6', minutes_before=60)"]])
add(A_, ["Remove li@corp.io from the team sync.",
         "Add sam@corp.io instead.",
         "Show me the details of the team sync."],
    [["uninvite_guest(event_id='ev2', guest='li@corp.io')"],
     ["invite_guest(event_id='ev2', guest='sam@corp.io')"],
     ["event_info(event_id='ev2')"]])
add(A_, ["Add 'Dentist' on 2027-01-13 from 15:00 to 15:45 at Smile Studio.",
         "Set a 30 minute reminder.",
         "What's on my calendar for 2027-01-13?"],
    [["schedule_event(title='Dentist', date='2027-01-13', start='15:00', end='15:45', location='Smile Studio')"],
     ["set_alert(event_id='ev6', minutes_before=30)"],
     ["day_agenda(date='2027-01-13')"]])
add(A_, ["Push my physio on 2027-01-11 to 2027-01-18, 08:30 to 09:15.",
         "Remind me 45 minutes before.",
         "Also cancel lunch with Bea."],
    [["shift_event(event_id='ev1', date='2027-01-18', start='08:30', end='09:15')"],
     ["set_alert(event_id='ev1', minutes_before=45)"],
     ["drop_event(event_id='ev3')"]])
add(A_, ["When's the first 2 hour gap on 2027-01-11?",
         "Put 'Deep work' there.",
         "Then set a 5 minute reminder on it."],
    [["first_free_gap(date='2027-01-11', duration_min=120)"],
     ["schedule_event(title='Deep work', date='2027-01-11', start='10:30', end='12:30')"],
     ["set_alert(event_id='ev6', minutes_before=5)"]])
add(A_, ["Invite Bea's partner Joon to lunch with Bea.",
         "Move that lunch to 12:00-13:00.",
         "Remove Bea... no wait, keep her. Just set a 15 minute reminder."],
    [["invite_guest(event_id='ev3', guest='Joon')"],
     ["shift_event(event_id='ev3', date='2027-01-11', start='12:00', end='13:00')"],
     ["set_alert(event_id='ev3', minutes_before=15)"]])
add(A_, ["Find anything at St. Mark's Hall.",
         "Move it to 2027-01-12 18:30-20:30.",
         "Invite Ola and Tim."],
    [["find_events(keyword=\"St. Mark's Hall\")"],
     ["shift_event(event_id='ev4', date='2027-01-12', start='18:30', end='20:30')"],
     ["invite_guest(event_id='ev4', guest='Ola')", "invite_guest(event_id='ev4', guest='Tim')"]])
add(A_, ["Schedule 'Ski trip packing' on 2027-01-16 from 17:00 to 19:00.",
         "And 'Ski trip' on 2027-01-17 from 06:00 to 20:00 at Brightpeak.",
         "Invite Bea to the ski trip."],
    [["schedule_event(title='Ski trip packing', date='2027-01-16', start='17:00', end='19:00')"],
     ["schedule_event(title='Ski trip', date='2027-01-17', start='06:00', end='20:00', location='Brightpeak')"],
     ["invite_guest(event_id='ev7', guest='Bea')"]])
add(A_, ["What's the team sync's reminder set to? Show me the event.",
         "Change the reminder to 0 minutes, right at the start.",
         "Move the sync to 09:30-10:00."],
    [["event_info(event_id='ev2')"],
     ["set_alert(event_id='ev2', minutes_before=0)"],
     ["shift_event(event_id='ev2', date='2027-01-11', start='09:30', end='10:00')"]])
add(A_, ["Cancel choir on 2027-01-12.",
         "Book 'Concert tickets pickup' that evening 19:30-20:00 at the box office.",
         "What's on 2027-01-12 now?"],
    [["drop_event(event_id='ev4')"],
     ["schedule_event(title='Concert tickets pickup', date='2027-01-12', start='19:30', end='20:00', location='box office')"],
     ["day_agenda(date='2027-01-12')"]])
add(A_, ["Find the first 30 minute gap on 2027-01-11.",
         "Book it as 'Call plumber'.",
         "Remind me 10 minutes before."],
    [["first_free_gap(date='2027-01-11', duration_min=30)"],
     ["schedule_event(title='Call plumber', date='2027-01-11', start='09:15', end='09:45')"],
     ["set_alert(event_id='ev6', minutes_before=10)"]])
add(A_, ["Remove ana@corp.io from the team sync.",
         "And cancel the physio appointment.",
         "Add 'Physio' on 2027-01-12 from 08:30 to 09:15 at Northside Clinic."],
    [["uninvite_guest(event_id='ev2', guest='ana@corp.io')"],
     ["drop_event(event_id='ev1')"],
     ["schedule_event(title='Physio', date='2027-01-12', start='08:30', end='09:15', location='Northside Clinic')"]])
add(A_, ["Schedule 'Parent meeting' on 2027-01-14 from 16:00 to 16:30 at Elm School.",
         "Invite my partner Dara.",
         "And move the car service that day to 10:30-12:30."],
    [["schedule_event(title='Parent meeting', date='2027-01-14', start='16:00', end='16:30', location='Elm School')"],
     ["invite_guest(event_id='ev6', guest='Dara')"],
     ["shift_event(event_id='ev5', date='2027-01-14', start='10:30', end='12:30')"]])
add(A_, ["Look for events mentioning 'garage'.",
         "Set a reminder 1440 minutes before it, a day ahead.",
         "Invite Dara to it too."],
    [["find_events(keyword='garage')"],
     ["set_alert(event_id='ev5', minutes_before=1440)"],
     ["invite_guest(event_id='ev5', guest='Dara')"]])
add(A_, ["I need a 150 minute block on 2027-01-11, earliest 09:00, done by 18:00. Find it.",
         "Book 'Portfolio review' then at Studio 3.",
         "Invite ana@corp.io."],
    [["first_free_gap(date='2027-01-11', duration_min=150)"],
     ["schedule_event(title='Portfolio review', date='2027-01-11', start='13:30', end='16:00', location='Studio 3')"],
     ["invite_guest(event_id='ev6', guest='ana@corp.io')"]])

# ================================================================================================ PantryShopAPI (16)
add(P_, ["Sign me in, omar_t, PIN 1907, and put a dozen free-range eggs in the cart.",
         "Add 2 bags of rolled oats too.",
         "Use code SAVE15, deliver Wednesday morning, and place it."],
    [[IN, "basket_add(sku='K11', quantity=1)"],
     ["basket_add(sku='N21', quantity=2)"],
     ["use_promo(code='SAVE15')", "choose_delivery(day='Wednesday', window='morning')", "submit_order()"]])
add(P_, ["Log in as omar_t with 1907 and cancel order o2001.",
         "What's in the frozen aisle?",
         "Put 3 bags of frozen peas in my cart."],
    [[IN, "withdraw_order(order_id='o2001')"],
     ["aisle_items(aisle='frozen')"],
     ["basket_add(sku='Z41', quantity=3)"]])
add(P_, ["Sign in (omar_t / 1907). Add 6 cans of chickpeas and 1 bag of carrots.",
         "Make the chickpeas 4 instead.",
         "Show me the cart."],
    [[IN, "basket_add(sku='N22', quantity=6)", "basket_add(sku='V31', quantity=1)"],
     ["basket_set_quantity(sku='N22', quantity=4)"],
     ["basket_view()"]])
add(P_, ["What's the status of order o2000?",
         "Sign in as omar_t, PIN 1907, and add 2 bags of carrots again.",
         "Deliver Tuesday morning and place the order."],
    [["order_status(order_id='o2000')"],
     [IN, "basket_add(sku='V31', quantity=2)"],
     ["choose_delivery(day='Tuesday', window='morning')", "submit_order()"]])
add(P_, ["Log in, omar_t 1907. Add 2 avocado packs and 1 pack of lemons.",
         "Remove the lemons.",
         "Apply HELLO5, pick Friday evening, and order."],
    [[IN, "basket_add(sku='V32', quantity=2)", "basket_add(sku='V33', quantity=1)"],
     ["basket_set_quantity(sku='V33', quantity=0)"],
     ["use_promo(code='HELLO5')", "choose_delivery(day='Friday', window='evening')", "submit_order()"]])
add(P_, ["Search the store for 'milk'.",
         "Sign in as omar_t with PIN 1907 and add 3 of the whole milk.",
         "And a block of cheddar."],
    [["find_groceries(keyword='milk')"],
     [IN, "basket_add(sku='K13', quantity=3)"],
     ["basket_add(sku='K12', quantity=1)"]])
add(P_, ["Sign me in: omar_t, 1907. I want 2 tubs of vanilla ice cream.",
         "Actually 4 tubs.",
         "Sunday afternoon delivery, place it."],
    [[IN, "basket_add(sku='Z42', quantity=2)"],
     ["basket_set_quantity(sku='Z42', quantity=4)"],
     ["choose_delivery(day='Sunday', window='afternoon')", "submit_order()"]])
add(P_, ["Log in (omar_t, 1907) and add one bottle of olive oil.",
         "Add 5 cans of chickpeas and 1 bag of oats.",
         "Use SAVE15 and show me the cart total."],
    [[IN, "basket_add(sku='N23', quantity=1)"],
     ["basket_add(sku='N22', quantity=5)", "basket_add(sku='N21', quantity=1)"],
     ["use_promo(code='SAVE15')", "basket_view()"]])
add(P_, ["Sign in as omar_t / 1907 and cancel o2001, the oil arrived elsewhere.",
         "Put 1 cheddar back in a new cart.",
         "Deliver Thursday afternoon and place it."],
    [[IN, "withdraw_order(order_id='o2001')"],
     ["basket_add(sku='K12', quantity=1)"],
     ["choose_delivery(day='Thursday', window='afternoon')", "submit_order()"]])
add(P_, ["What's in the produce aisle?",
         "Sign in as omar_t, PIN 1907, and add 3 packs of lemons and 2 bags of carrots.",
         "Deliver Monday evening and place the order."],
    [["aisle_items(aisle='produce')"],
     [IN, "basket_add(sku='V33', quantity=3)", "basket_add(sku='V31', quantity=2)"],
     ["choose_delivery(day='Monday', window='evening')", "submit_order()"]])
add(P_, ["Sign in with omar_t and PIN 1907. Add 2 bags of frozen peas.",
         "Also 2 dozen eggs.",
         "Change the peas to 1 and place the order for Saturday morning."],
    [[IN, "basket_add(sku='Z41', quantity=2)"],
     ["basket_add(sku='K11', quantity=2)"],
     ["basket_set_quantity(sku='Z41', quantity=1)", "choose_delivery(day='Saturday', window='morning')", "submit_order()"]])
add(P_, ["Find 'oats' in the store.",
         "Log in as omar_t (1907) and add 3 bags.",
         "Use HELLO5 and show me the cart."],
    [["find_groceries(keyword='oats')"],
     [IN, "basket_add(sku='N21', quantity=3)"],
     ["use_promo(code='HELLO5')", "basket_view()"]])
add(P_, ["Sign in, omar_t / 1907, and add 2 whole milks and 1 cheddar.",
         "Deliver Wednesday evening and order.",
         "What's the status of that new order?"],
    [[IN, "basket_add(sku='K13', quantity=2)", "basket_add(sku='K12', quantity=1)"],
     ["choose_delivery(day='Wednesday', window='evening')", "submit_order()"],
     ["order_status(order_id='o2002')"]])
add(P_, ["Log me in as omar_t with PIN 1907 and put 10 chickpea cans in the cart.",
         "Add 2 lemon packs.",
         "Drop the chickpeas to 8, apply SAVE15, deliver Friday morning and place it."],
    [[IN, "basket_add(sku='N22', quantity=10)"],
     ["basket_add(sku='V33', quantity=2)"],
     ["basket_set_quantity(sku='N22', quantity=8)", "use_promo(code='SAVE15')", "choose_delivery(day='Friday', window='morning')", "submit_order()"]])
add(P_, ["Sign in (omar_t, 1907). Add 1 olive oil and 1 avocado pack.",
         "Remove the olive oil.",
         "Add 2 frozen peas and deliver Sunday morning, then place the order."],
    [[IN, "basket_add(sku='N23', quantity=1)", "basket_add(sku='V32', quantity=1)"],
     ["basket_set_quantity(sku='N23', quantity=0)"],
     ["basket_add(sku='Z41', quantity=2)", "choose_delivery(day='Sunday', window='morning')", "submit_order()"]])
add(P_, ["What's in the dairy aisle?",
         "Sign in as omar_t, PIN 1907, and add 1 of each dairy item.",
         "Pick Tuesday afternoon and place it."],
    [["aisle_items(aisle='dairy')"],
     [IN, "basket_add(sku='K11', quantity=1)", "basket_add(sku='K12', quantity=1)", "basket_add(sku='K13', quantity=1)"],
     ["choose_delivery(day='Tuesday', window='afternoon')", "submit_order()"]])

# ================================================================================================ HomeHubAPI (16)
add(H, ["Turn on the hall pendant.",
        "Dim the reading lamp in the den to 35.",
        "Lock the garage door."],
    [["switch_device(device_id='lt_hall_1', on=True)"],
     ["dim(device_id='lt_den_1', level=35)"],
     ["bolt(device_id='lk_garage_1', locked=True)"]])
add(H, ["What devices are in the den?",
        "Set the den thermostat to 21.5.",
        "Turn off the TV plug."],
    [["room_devices(room='den')"],
     ["heat_to(device_id='th_den_1', celsius=21.5)"],
     ["switch_device(device_id='pl_den_1', on=False)"]])
add(H, ["Make a routine 'car-charge' that turns on the garage charger plug at 01:00.",
        "Delete the night-porch routine.",
        "List my routines."],
    [["add_routine(name='car-charge', time='01:00', device_id='pl_garage_1', action='on')"],
     ["delete_routine(name='night-porch')"],
     ["routine_list()"]])
add(H, ["Turn on away mode.",
        "Unlock the back door, the dog sitter is coming by.",
        "Turn off the TV plug in the den."],
    [["away(enabled=True)"],
     ["bolt(device_id='lk_back_1', locked=False)"],
     ["switch_device(device_id='pl_den_1', on=False)"]])
add(H, ["Warm the bedroom to 19 degrees.",
        "Add a routine 'bed-off' turning the bedroom thermostat off at 07:00.",
        "How much energy has the bedroom used today?"],
    [["heat_to(device_id='th_bed_1', celsius=19.0)"],
     ["add_routine(name='bed-off', time='07:00', device_id='th_bed_1', action='off')"],
     ["energy_today(room='bedroom')"]])
add(H, ["Which rooms do I have?",
        "Turn on the porch light.",
        "Dim it to 40."],
    [["room_list()"],
     ["switch_device(device_id='lt_porch_1', on=True)"],
     ["dim(device_id='lt_porch_1', level=40)"]])
add(H, ["Unlock the back door, my neighbor is dropping off a parcel.",
        "Turn on the hall pendant at 60 percent.",
        "Lock the back door again."],
    [["bolt(device_id='lk_back_1', locked=False)"],
     ["dim(device_id='lt_hall_1', level=60)"],
     ["bolt(device_id='lk_back_1', locked=True)"]])
add(H, ["Show me the status of the den thermostat.",
        "Turn it off.",
        "Turn the TV plug off as well."],
    [["device_status(device_id='th_den_1')"],
     ["switch_device(device_id='th_den_1', on=False)"],
     ["switch_device(device_id='pl_den_1', on=False)"]])
add(H, ["Turn on the shelf strip in the den.",
        "Set it to 80 percent.",
        "Make a routine 'shelf-off' turning it off at 23:30."],
    [["switch_device(device_id='lt_den_2', on=True)"],
     ["dim(device_id='lt_den_2', level=80)"],
     ["add_routine(name='shelf-off', time='23:30', device_id='lt_den_2', action='off')"]])
add(H, ["Switch on the garage charger plug.",
        "Lock the garage door.",
        "Make a routine 'charger-off' at 06:00 that turns the charger off."],
    [["switch_device(device_id='pl_garage_1', on=True)"],
     ["bolt(device_id='lk_garage_1', locked=True)"],
     ["add_routine(name='charger-off', time='06:00', device_id='pl_garage_1', action='off')"]])
add(H, ["What's in the garage?",
        "Unlock the garage door.",
        "Turn on the charger plug there."],
    [["room_devices(room='garage')"],
     ["bolt(device_id='lk_garage_1', locked=False)"],
     ["switch_device(device_id='pl_garage_1', on=True)"]],
    tweak=lambda c: c["HomeHubAPI"]["devices"]["lk_garage_1"].update(locked=True))
add(H, ["Away mode on, we're leaving for the weekend.",
        "Turn the den thermostat down to 15.",
        "Turn off the bedroom thermostat if it's on... it's off, so instead set it to 15 too."],
    [["away(enabled=True)"],
     ["heat_to(device_id='th_den_1', celsius=15.0)"],
     ["heat_to(device_id='th_bed_1', celsius=15.0)"]])
add(H, ["Turn off away mode, we're back.",
        "Set the den to 21.",
        "Turn the reading lamp on to 90."],
    [["away(enabled=False)"],
     ["heat_to(device_id='th_den_1', celsius=21.0)"],
     ["dim(device_id='lt_den_1', level=90)"]],
    tweak=lambda c: c["HomeHubAPI"].update(away_mode=True))
add(H, ["List my routines.",
        "Delete night-porch.",
        "Create 'porch-dusk' that turns the porch light on at 17:15."],
    [["routine_list()"],
     ["delete_routine(name='night-porch')"],
     ["add_routine(name='porch-dusk', time='17:15', device_id='lt_porch_1', action='on')"]])
add(H, ["How much energy did the den use today?",
        "Turn off the TV plug and the shelf strip... the strip is already off, so just the TV plug.",
        "Dim the reading lamp to 20."],
    [["energy_today(room='den')"],
     ["switch_device(device_id='pl_den_1', on=False)"],
     ["dim(device_id='lt_den_1', level=20)"]])
add(H, ["Turn on the bedroom thermostat.",
        "Set it to 18.5.",
        "Add a routine 'bed-warm' turning it on at 22:00."],
    [["switch_device(device_id='th_bed_1', on=True)"],
     ["heat_to(device_id='th_bed_1', celsius=18.5)"],
     ["add_routine(name='bed-warm', time='22:00', device_id='th_bed_1', action='on')"]])

# ================================================================================================ NotebookAPI + AgendaAPI (8)
NA = N + A_
add(NA, ["What's on 2027-01-12?",
         "Open the family notebook and create a trips note 'Choir tour' with 'Rehearsals every Tuesday'.",
         "Invite Marta to the choir rehearsal."],
    [["day_agenda(date='2027-01-12')"],
     [FA, "compose_note(folder='trips', title='Choir tour', body='Rehearsals every Tuesday')"],
     ["invite_guest(event_id='ev4', guest='Marta')"]])
add(NA, ["Open studio and read the Harbor Cafe logo note.",
         "Schedule 'Logo handoff' on 2027-01-13 from 11:00 to 11:30 at Harbor Cafe.",
         "Add 'Handoff booked Jan 13' to the logo note."],
    [[ST, "view_note(folder='clients', title='Harbor Cafe logo')"],
     ["schedule_event(title='Logo handoff', date='2027-01-13', start='11:00', end='11:30', location='Harbor Cafe')"],
     ["extend_note(folder='clients', title='Harbor Cafe logo', text='Handoff booked Jan 13')"]])
add(NA, ["Cancel lunch with Bea on 2027-01-11.",
         "Open family and add 'Lunch with Bea moved to February' to the Pancakes note... no, make a new recipes note 'Notes for Bea' with that text.",
         "Set a 10 minute reminder on the team sync."],
    [["drop_event(event_id='ev3')"],
     [FA, "compose_note(folder='recipes', title='Notes for Bea', body='Lunch with Bea moved to February')"],
     ["set_alert(event_id='ev2', minutes_before=10)"]],
    tweak=lambda c: c["AgendaAPI"]["events"]["ev2"].update(reminder_min=None))
add(NA, ["Find the car service.",
         "Move it to 2027-01-14 13:00-15:00.",
         "Open family and make a folder 'car' with a note 'Service' that says 'Booked Jan 14 afternoon'."],
    [["find_events(keyword='car service')"],
     ["shift_event(event_id='ev5', date='2027-01-14', start='13:00', end='15:00')"],
     [FA, "add_folder(folder='car')", "compose_note(folder='car', title='Service', body='Booked Jan 14 afternoon')"]])
add(NA, ["Open studio and tag the November invoice 'sent'.",
         "Schedule 'Invoice follow-up' on 2027-01-15 from 09:00 to 09:15.",
         "Remind me 30 minutes before it."],
    [[ST, "label_note(folder='invoices', title='November', tag='sent')"],
     ["schedule_event(title='Invoice follow-up', date='2027-01-15', start='09:00', end='09:15')"],
     ["set_alert(event_id='ev6', minutes_before=30)"]])
add(NA, ["When's my first free 45 minutes on 2027-01-11?",
         "Book 'Sketch session' there.",
         "Open studio and add an ideas note 'Sketch list' with 'Gulls, ferries, cranes'."],
    [["first_free_gap(date='2027-01-11', duration_min=45)"],
     ["schedule_event(title='Sketch session', date='2027-01-11', start='09:15', end='10:00')"],
     [ST, "compose_note(folder='ideas', title='Sketch list', body='Gulls, ferries, cranes')"]])
add(NA, ["Open family and look at the Lake weekend note.",
         "Schedule 'Lake weekend' on 2027-03-06 from 09:00 to 18:00 at the cabin.",
         "Invite Dara and Joon."],
    [[FA, "view_note(folder='trips', title='Lake weekend')"],
     ["schedule_event(title='Lake weekend', date='2027-03-06', start='09:00', end='18:00', location='cabin')"],
     ["invite_guest(event_id='ev6', guest='Dara')", "invite_guest(event_id='ev6', guest='Joon')"]])
add(NA, ["Move the physio to 2027-01-11 07:30-08:15.",
         "Open family and create a school note 'Drop-off' with 'Dara does drop-off on the 11th'.",
         "Pin it."],
    [["shift_event(event_id='ev1', date='2027-01-11', start='07:30', end='08:15')"],
     [FA, "compose_note(folder='school', title='Drop-off', body='Dara does drop-off on the 11th')"],
     ["toggle_pin(folder='school', title='Drop-off')"]])

# ================================================================================================ PantryShopAPI + NotebookAPI (6)
PN = P_ + N
add(PN, ["Open the family notebook and show the pancakes recipe.",
         "Sign in to the store as omar_t, PIN 1907, and add 2 whole milks and a dozen eggs.",
         "Add 'Ingredients ordered' to the pancakes note."],
    [[FA, "view_note(folder='recipes', title='Pancakes')"],
     [IN, "basket_add(sku='K13', quantity=2)", "basket_add(sku='K11', quantity=1)"],
     ["extend_note(folder='recipes', title='Pancakes', text='Ingredients ordered')"]])
add(PN, ["Sign in (omar_t / 1907) and add 2 bags of carrots and 1 pack of lemons for the soup.",
         "Deliver Thursday evening and place it.",
         "Open family and add 'Ordered carrots and lemons' to the lentil soup note."],
    [[IN, "basket_add(sku='V31', quantity=2)", "basket_add(sku='V33', quantity=1)"],
     ["choose_delivery(day='Thursday', window='evening')", "submit_order()"],
     [FA, "extend_note(folder='recipes', title='Lentil soup', text='Ordered carrots and lemons')"]])
add(PN, ["Open studio and make a folder 'office'.",
         "Write a note 'Snacks' there with 'Oats and avocados for the team'.",
         "Log in to the store as omar_t, 1907, and add 2 oats and 3 avocado packs."],
    [[ST, "add_folder(folder='office')"],
     ["compose_note(folder='office', title='Snacks', body='Oats and avocados for the team')"],
     [IN, "basket_add(sku='N21', quantity=2)", "basket_add(sku='V32', quantity=3)"]])
add(PN, ["What's the status of grocery order o2001?",
         "Sign in as omar_t with 1907 and cancel it.",
         "Open family and create a recipes note 'Shopping' with 'Cancelled o2001, reorder oil later'."],
    [["order_status(order_id='o2001')"],
     [IN, "withdraw_order(order_id='o2001')"],
     [FA, "compose_note(folder='recipes', title='Shopping', body='Cancelled o2001, reorder oil later')"]])
add(PN, ["Open family and find the note that mentions 'oats'... search for 'flour' instead.",
         "Sign in as omar_t / 1907 and add 1 whole milk.",
         "Deliver Saturday afternoon and order it."],
    [[FA, "keyword_lookup(keyword='flour')"],
     [IN, "basket_add(sku='K13', quantity=1)"],
     ["choose_delivery(day='Saturday', window='afternoon')", "submit_order()"]])
add(PN, ["Log in to the shop: omar_t, PIN 1907. Add 4 cans of chickpeas.",
         "Open family and write a recipes note 'Hummus' with 'Chickpeas, lemon, tahini, garlic'.",
         "Add a pack of lemons to the cart too."],
    [[IN, "basket_add(sku='N22', quantity=4)"],
     [FA, "compose_note(folder='recipes', title='Hummus', body='Chickpeas, lemon, tahini, garlic')"],
     ["basket_add(sku='V33', quantity=1)"]])

# ================================================================================================ HomeHubAPI + AgendaAPI (6)
HA = H + A_
add(HA, ["What's on 2027-01-14?",
         "Unlock the garage door at... just unlock it now, the mechanic is collecting the car.",
         "Set a 30 minute reminder on the car service."],
    [["day_agenda(date='2027-01-14')"],
     ["bolt(device_id='lk_garage_1', locked=False)"],
     ["set_alert(event_id='ev5', minutes_before=30)"]],
    tweak=lambda c: c["HomeHubAPI"]["devices"]["lk_garage_1"].update(locked=True))
add(HA, ["Schedule 'Movie night' on 2027-01-16 from 20:00 to 22:30 at home.",
         "Turn on the TV plug... it's on already; dim the reading lamp to 15 instead.",
         "Invite Bea and Joon."],
    [["schedule_event(title='Movie night', date='2027-01-16', start='20:00', end='22:30', location='home')"],
     ["dim(device_id='lt_den_1', level=15)"],
     ["invite_guest(event_id='ev6', guest='Bea')", "invite_guest(event_id='ev6', guest='Joon')"]])
add(HA, ["Cancel choir rehearsal.",
         "Set the den thermostat to 22 since I'll be home.",
         "Make a routine 'den-off' that turns the den thermostat off at 23:00."],
    [["drop_event(event_id='ev4')"],
     ["heat_to(device_id='th_den_1', celsius=22.0)"],
     ["add_routine(name='den-off', time='23:00', device_id='th_den_1', action='off')"]])
add(HA, ["Find my physio.",
         "Move it to 2027-01-11 16:00-16:45.",
         "Add a routine 'leave-light' that turns the hall pendant on at 15:30."],
    [["find_events(keyword='physio')"],
     ["shift_event(event_id='ev1', date='2027-01-11', start='16:00', end='16:45')"],
     ["add_routine(name='leave-light', time='15:30', device_id='lt_hall_1', action='on')"]])
add(HA, ["Turn on away mode.",
         "Schedule 'Away' on 2027-01-20 from 08:00 to 20:00.",
         "Turn the den thermostat down to 16."],
    [["away(enabled=True)"],
     ["schedule_event(title='Away', date='2027-01-20', start='08:00', end='20:00')"],
     ["heat_to(device_id='th_den_1', celsius=16.0)"]])
add(HA, ["Book 'Electrician' on 2027-01-13 from 09:00 to 11:00.",
         "Unlock the back door.",
         "Turn off the den thermostat while they work."],
    [["schedule_event(title='Electrician', date='2027-01-13', start='09:00', end='11:00')"],
     ["bolt(device_id='lk_back_1', locked=False)"],
     ["switch_device(device_id='th_den_1', on=False)"]])

# ================================================================================================ PantryShopAPI + AgendaAPI (6)
PA_ = P_ + A_
add(PA_, ["Sign in to the store as omar_t, PIN 1907, and add 2 tubs of ice cream for the party.",
          "Deliver Saturday afternoon and place it.",
          "Schedule 'Birthday party' on 2027-01-16 from 15:00 to 18:00 at home."],
    [[IN, "basket_add(sku='Z42', quantity=2)"],
     ["choose_delivery(day='Saturday', window='afternoon')", "submit_order()"],
     ["schedule_event(title='Birthday party', date='2027-01-16', start='15:00', end='18:00', location='home')"]])
add(PA_, ["What's on 2027-01-11?",
          "Invite Bea's sister Noor to the lunch.",
          "Sign in as omar_t / 1907 and add 2 avocado packs for lunch prep."],
    [["day_agenda(date='2027-01-11')"],
     ["invite_guest(event_id='ev3', guest='Noor')"],
     [IN, "basket_add(sku='V32', quantity=2)"]])
add(PA_, ["Log in, omar_t 1907, and cancel o2001.",
          "Schedule 'Pick up olive oil' on 2027-01-13 from 17:00 to 17:30 at the market.",
          "Set a 15 minute reminder."],
    [[IN, "withdraw_order(order_id='o2001')"],
     ["schedule_event(title='Pick up olive oil', date='2027-01-13', start='17:00', end='17:30', location='the market')"],
     ["set_alert(event_id='ev6', minutes_before=15)"]])
add(PA_, ["Find the choir rehearsal.",
          "Move it to 2027-01-19, same time.",
          "Sign in as omar_t, PIN 1907, and add 3 lemon packs for the choir tea."],
    [["find_events(keyword='choir')"],
     ["shift_event(event_id='ev4', date='2027-01-19', start='19:00', end='21:00')"],
     [IN, "basket_add(sku='V33', quantity=3)"]])
add(PA_, ["Sign in (omar_t, 1907) and add 1 cheddar and 2 oats.",
          "Use SAVE15, deliver Monday morning and place it.",
          "Add 'Groceries arrive' on 2027-01-18 from 09:00 to 12:00."],
    [[IN, "basket_add(sku='K12', quantity=1)", "basket_add(sku='N21', quantity=2)"],
     ["use_promo(code='SAVE15')", "choose_delivery(day='Monday', window='morning')", "submit_order()"],
     ["schedule_event(title='Groceries arrive', date='2027-01-18', start='09:00', end='12:00')"]])
add(PA_, ["Cancel the car service.",
          "Log in to the store as omar_t with 1907 and add 2 bags of frozen peas.",
          "Deliver Thursday morning and place the order."],
    [["drop_event(event_id='ev5')"],
     [IN, "basket_add(sku='Z41', quantity=2)"],
     ["choose_delivery(day='Thursday', window='morning')", "submit_order()"]])

# ================================================================================================ HomeHubAPI + NotebookAPI (6)
HN = H + N
add(HN, ["Open the family notebook and make a folder 'house'.",
         "Write a note 'Thermostats' in it: 'Den 20, bedroom 17'.",
         "Set the den thermostat to 20."],
    [[FA, "add_folder(folder='house')"],
     ["compose_note(folder='house', title='Thermostats', body='Den 20, bedroom 17')"],
     ["heat_to(device_id='th_den_1', celsius=20.0)"]])
add(HN, ["Turn on away mode.",
         "Open family and add 'Away mode on, doors locked' to the Lake weekend note.",
         "Turn off the TV plug."],
    [["away(enabled=True)"],
     [FA, "extend_note(folder='trips', title='Lake weekend', text='Away mode on, doors locked')"],
     ["switch_device(device_id='pl_den_1', on=False)"]])
add(HN, ["Dim the reading lamp to 45.",
         "Open studio and write an ideas note 'Lighting' with 'Reading lamp at 45 feels right'.",
         "Turn on the shelf strip too."],
    [["dim(device_id='lt_den_1', level=45)"],
     [ST, "compose_note(folder='ideas', title='Lighting', body='Reading lamp at 45 feels right')"],
     ["switch_device(device_id='lt_den_2', on=True)"]])
add(HN, ["List my routines.",
         "Open family and create a school note 'Morning routine' with 'Porch light off at 7'.",
         "Add a routine 'porch-off' that turns the porch light off at 07:00."],
    [["routine_list()"],
     [FA, "compose_note(folder='school', title='Morning routine', body='Porch light off at 7')"],
     ["add_routine(name='porch-off', time='07:00', device_id='lt_porch_1', action='off')"]])
add(HN, ["Switch on the garage charger.",
         "Open studio and tag the November invoice 'ev-charging'.",
         "Make a routine 'charge-stop' turning the charger off at 05:30."],
    [["switch_device(device_id='pl_garage_1', on=True)"],
     [ST, "label_note(folder='invoices', title='November', tag='ev-charging')"],
     ["add_routine(name='charge-stop', time='05:30', device_id='pl_garage_1', action='off')"]])
add(HN, ["What devices are in the hallway?",
         "Turn on the hall pendant at 30 percent.",
         "Open family and add 'Hall light dimmed for the baby' to the Field trip forms note... no, create a school note 'Baby' with that text."],
    [["room_devices(room='hallway')"],
     ["dim(device_id='lt_hall_1', level=30)"],
     [FA, "compose_note(folder='school', title='Baby', body='Hall light dimmed for the baby')"]])

# ================================================================================================ HomeHubAPI + PantryShopAPI (2)
HP = H + P_
add(HP, ["Sign in to the store as omar_t, PIN 1907, and add 2 tubs of vanilla ice cream.",
         "Deliver Friday evening and place it.",
         "Turn on the porch light so the driver can see."],
    [[IN, "basket_add(sku='Z42', quantity=2)"],
     ["choose_delivery(day='Friday', window='evening')", "submit_order()"],
     ["switch_device(device_id='lt_porch_1', on=True)"]])
add(HP, ["Unlock the back door for the grocery drop.",
         "Log in as omar_t / 1907 and add 1 olive oil and 2 carrots bags.",
         "Deliver Tuesday evening and place the order."],
    [["bolt(device_id='lk_back_1', locked=False)"],
     [IN, "basket_add(sku='N23', quantity=1)", "basket_add(sku='V31', quantity=2)"],
     ["choose_delivery(day='Tuesday', window='evening')", "submit_order()"]])

TASKS = T
