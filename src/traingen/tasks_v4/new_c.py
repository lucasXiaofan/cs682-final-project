"""v4 multi_turn_base tasks with VALUE-DEPENDENT chains (Claude Code). In each task at least one turn needs a lookup whose
RESULT supplies an argument of the next call (event id, device id, free slot, note path), so the calls cannot be batched in one
step (pilot analysis, cause C; checker rule bfcl_bridge.batched_dependency). Envs: AgendaAPI, HomeHubAPI, NotebookAPI.
"""

def ev(title, date, start, end, location="", attendees=None, reminder=None):
    return {"title": title, "date": date, "start": start, "end": end, "location": location, "attendees": attendees or [], "reminder_min": reminder}


def dev(kind, room, name, **kw):
    d = {"kind": kind, "room": room, "name": name}
    d.update({"light": {"on": False, "level": 60}, "thermostat": {"on": False, "target_c": 18.0}, "plug": {"on": False}, "lock": {"locked": False}}[kind])
    d.update(kw); return d


AG1 = {"AgendaAPI": {"owner": "Noor", "events": {
    "ev1": ev("Pottery class", "2027-02-08", "18:00", "20:00", "Clay Loft"),
    "ev2": ev("Gym", "2027-02-09", "07:00", "08:00", "Iron Yard"),
    "ev3": ev("Quarterly planning", "2027-02-09", "10:00", "11:30", "Room 4C", ["sam@kite.io"]),
    "ev4": ev("Dentist checkup", "2027-02-10", "16:30", "17:15", "Bright Smile Dental"),
    "ev5": ev("Book club", "2027-02-11", "19:30", "21:00", "Larch Library")}}}
AG2 = {"AgendaAPI": {"owner": "Teo", "events": {
    "ev1": ev("Morning standup", "2027-03-03", "09:00", "09:15", "Zoom"),
    "ev2": ev("Vendor call", "2027-03-03", "13:00", "14:00", "Phone"),
    "ev3": ev("Design crit", "2027-03-03", "14:30", "15:00", "Studio B"),
    "ev4": ev("Climbing", "2027-03-04", "18:30", "20:00", "Boulder Barn")}}}
AG3 = {"AgendaAPI": {"owner": "Ines", "events": {
    "ev1": ev("Parent teacher meeting", "2027-04-14", "08:15", "08:45", "Hillcrest School"),
    "ev2": ev("Tax advisor", "2027-04-14", "14:00", "15:00", "Main St office", reminder=15),
    "ev3": ev("Haircut", "2027-04-15", "12:00", "12:45", "Snip Studio"),
    "ev4": ev("Choir", "2027-04-16", "19:00", "21:00", "Old Chapel")}}}

HH1 = {"HomeHubAPI": {"devices": {
    "lt_den_1": dev("light", "den", "Floor lamp", on=True, level=80), "lt_den_2": dev("light", "den", "Desk light", on=True, level=55),
    "pl_den_1": dev("plug", "den", "Speaker plug", on=True), "lt_kit_1": dev("light", "kitchen", "Ceiling light", on=True, level=100),
    "th_bed_1": dev("thermostat", "bedroom", "Bedroom heater"), "lk_front_1": dev("lock", "entry", "Front door", locked=True)},
    "routines": {}, "away_mode": False}}
HH2 = {"HomeHubAPI": {"devices": {
    "th_off_1": dev("thermostat", "office", "Office radiator", on=True, target_c=19.0), "lt_off_1": dev("light", "office", "Office spot"),
    "lk_shed_1": dev("lock", "shed", "Shed padlock"), "lt_gard_1": dev("light", "garden", "Path lights"),
    "pl_gard_1": dev("plug", "garden", "Fountain pump", on=True)},
    "routines": {"pump-off": {"time": "22:00", "device_id": "pl_gard_1", "action": "off"}}, "away_mode": False}}
HH3 = {"HomeHubAPI": {"devices": {
    "lt_nur_1": dev("light", "nursery", "Night light", level=10), "th_nur_1": dev("thermostat", "nursery", "Nursery heater", target_c=20.0),
    "pl_nur_1": dev("plug", "nursery", "Humidifier"), "lt_liv_1": dev("light", "living room", "Arc lamp", on=True, level=90),
    "lk_pat_1": dev("lock", "living room", "Patio door")},
    "routines": {}, "away_mode": False}}

NB1 = {"NotebookAPI": {"notebooks": {"house": {
    "repairs": {"Boiler service": {"body": "Technician Okafor visits in March; ask about the pressure drop."},
                "Window seals": {"body": "Back bedroom draft, quote pending."}},
    "money": {"Utilities": {"body": "Gas and water split with the downstairs flat."}}},
    "studio": {"clients": {"Harbor Bakery logo": {"body": "Second draft due Friday; they want teal."}}}}, "open_book": None}}
NB2 = {"NotebookAPI": {"notebooks": {"travel": {
    "lisbon": {"Day trips": {"body": "Sintra by train, Cascais beach, maybe Evora."}, "Food list": {"body": "Pasteis, bifana, grilled sardines."}},
    "packing": {"Carry-on": {"body": "Adapter, rain shell, sandals."}}},
    "work": {"admin": {"Expense codes": {"body": "Travel is code 4410."}}}}, "open_book": None}}

TASKS = [
    {"task_id": "mt1", "type": "C", "category": "multi_turn_base", "classes": ["AgendaAPI"], "initial_config": AG1,
     "turns": ["Find my dentist appointment and put a 30 minute reminder on it.",
               "Invite maya@ridge.org to that appointment too.",
               "Move it to 2027-02-12, 15:00 to 15:45."],
     "gold": [["find_events(keyword='dentist')", "set_alert(event_id='ev4', minutes_before=30)"],
              ["invite_guest(event_id='ev4', guest='maya@ridge.org')"],
              ["shift_event(event_id='ev4', date='2027-02-12', start='15:00', end='15:45')"]]},
    {"task_id": "mt2", "type": "C", "category": "multi_turn_base", "classes": ["AgendaAPI"], "initial_config": AG2,
     "turns": ["Look for the first free hour on 2027-03-03 from 13:00 onwards and book 'Budget review' in it.",
               "Add a 10 minute reminder to the budget review.",
               "Cancel the climbing session."],
     "gold": [["first_free_gap(date='2027-03-03', duration_min=60, earliest='13:00')",
               "schedule_event(title='Budget review', date='2027-03-03', start='15:00', end='16:00')"],
              ["set_alert(event_id='ev5', minutes_before=10)"],
              ["find_events(keyword='climbing')", "drop_event(event_id='ev4')"]]},
    {"task_id": "mt3", "type": "C", "category": "multi_turn_base", "classes": ["AgendaAPI"], "initial_config": AG3,
     "turns": ["Whatever I have at 14:00 on 2027-04-14, push it to 16:00-17:00 the same day.",
               "Put a 60 minute reminder on my haircut.",
               "Invite my sister lena@mail.pt to choir."],
     "gold": [["day_agenda(date='2027-04-14')", "shift_event(event_id='ev2', date='2027-04-14', start='16:00', end='17:00')"],
              ["find_events(keyword='haircut')", "set_alert(event_id='ev3', minutes_before=60)"],
              ["find_events(keyword='choir')", "invite_guest(event_id='ev4', guest='lena@mail.pt')"]]},
    {"task_id": "mt4", "type": "C", "category": "multi_turn_base", "classes": ["HomeHubAPI"], "initial_config": HH1,
     "turns": ["Switch off all the lights in the den.",
               "Heat the bedroom to 20.5 degrees.",
               "Make a routine called 'bed-warm' at 21:30 that turns that heater on."],
     "gold": [["room_devices(room='den')", "switch_device(device_id='lt_den_1', on=False)", "switch_device(device_id='lt_den_2', on=False)"],
              ["room_devices(room='bedroom')", "heat_to(device_id='th_bed_1', celsius=20.5)"],
              ["add_routine(name='bed-warm', time='21:30', device_id='th_bed_1', action='on')"]]},
    {"task_id": "mt5", "type": "C", "category": "multi_turn_base", "classes": ["HomeHubAPI"], "initial_config": HH2,
     "turns": ["Lock whatever is in the shed.",
               "The office is cold, set its radiator to 22.",
               "Delete the routine that turns the fountain pump off."],
     "gold": [["room_devices(room='shed')", "bolt(device_id='lk_shed_1', locked=True)"],
              ["room_devices(room='office')", "heat_to(device_id='th_off_1', celsius=22.0)"],
              ["routine_list()", "delete_routine(name='pump-off')"]]},
    {"task_id": "mt6", "type": "C", "category": "multi_turn_base", "classes": ["HomeHubAPI"], "initial_config": HH3,
     "turns": ["Turn on the night light in the nursery at level 5.",
               "Also switch on the humidifier in there.",
               "Lock the patio door in the living room."],
     "gold": [["room_devices(room='nursery')", "dim(device_id='lt_nur_1', level=5)"],
              ["switch_device(device_id='pl_nur_1', on=True)"],
              ["room_devices(room='living room')", "bolt(device_id='lk_pat_1', locked=True)"]]},
    {"task_id": "mt7", "type": "C", "category": "multi_turn_base", "classes": ["NotebookAPI"], "initial_config": NB1,
     "turns": ["Open the house notebook and find the note that mentions the boiler; add 'Deposit paid on 2027-01-20' to it.",
               "Tag that note with 'urgent'.",
               "Which note talks about the draft? Pin it."],
     "gold": [["open_notebook(name='house')", "keyword_lookup(keyword='boiler')",
               "extend_note(folder='repairs', title='Boiler service', text='Deposit paid on 2027-01-20')"],
              ["label_note(folder='repairs', title='Boiler service', tag='urgent')"],
              ["keyword_lookup(keyword='draft')", "toggle_pin(folder='repairs', title='Window seals')"]]},
    {"task_id": "mt8", "type": "C", "category": "multi_turn_base", "classes": ["NotebookAPI"], "initial_config": NB2,
     "turns": ["In my travel notebook, find the note about sardines and rename it to 'Eat in Lisbon'.",
               "Move the note that mentions Sintra into the packing folder.",
               "Add 'Travel card' to the carry-on list."],
     "gold": [["open_notebook(name='travel')", "keyword_lookup(keyword='sardines')",
               "retitle_note(folder='lisbon', title='Food list', new_title='Eat in Lisbon')"],
              ["keyword_lookup(keyword='Sintra')", "relocate_note(title='Day trips', from_folder='lisbon', to_folder='packing')"],
              ["extend_note(folder='packing', title='Carry-on', text='Travel card')"]]},
]
