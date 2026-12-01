"""Multi-turn twins (type C) of the 12 base-wrong multi_turn_base items in train_source. Each uses two of the new envs
(src/traingen/envs: about 25 tools, like the parent's 1-2 BFCL classes), BFCL-style chatty turns, and the parent's mechanism.
Gold = per-turn calls; BFCL's multi-turn checker compares the end state and requires the gold read results to appear."""


def C(task_id, classes, config, turns, gold, twin_of, trap):
    return {"task_id": task_id, "type": "C", "category": "multi_turn_base", "classes": classes, "initial_config": config,
            "turns": turns, "gold": gold, "twin_of": [twin_of], "trap": trap}


NB_HOBBY = {"notebooks": {"hobby": {"brewing": {"Batch6.txt": {"body": "Day | Gravity | Temp\nDay1 | 1.048 | 20"}}, "garden": {}},
                          "work": {"inbox": {"standup": {"body": "Ship the cache fix."}}}}, "open_book": None}
PANTRY = {"catalog": {"d213": {"name": "Oat milk original 1L", "aisle": "dairy", "price": 2.49, "stock": 14},
                      "d214": {"name": "Oat milk barista 1L", "aisle": "dairy", "price": 2.99, "stock": 9},
                      "d220": {"name": "Greek yogurt 500g", "aisle": "dairy", "price": 3.4, "stock": 6},
                      "b101": {"name": "Rye sourdough loaf", "aisle": "bakery", "price": 4.25, "stock": 5},
                      "b105": {"name": "Seeded spelt rolls (6)", "aisle": "bakery", "price": 3.1, "stock": 8},
                      "s301": {"name": "Smoked paprika 50g", "aisle": "spices", "price": 2.2, "stock": 20},
                      "s302": {"name": "Sumac 40g", "aisle": "spices", "price": 2.9, "stock": 11},
                      "s310": {"name": "Za'atar blend 60g", "aisle": "spices", "price": 3.75, "stock": 7},
                      "e401": {"name": "Free-range eggs (12)", "aisle": "eggs", "price": 4.6, "stock": 10},
                      "e402": {"name": "Duck eggs (6)", "aisle": "eggs", "price": 5.9, "stock": 3}},
          "accounts": {"rowan_t": "3317", "mei_l": "4821"}, "coupons": {"WINTER15": 15, "SPICE10": 10}}


def pantry(**kw):
    c = {k: (dict(v) if isinstance(v, dict) else v) for k, v in PANTRY.items()}; c.update(kw); return c


TASKS = [
    # multi_turn_base_15: exact multi-line content must be copied as given (state), then a read the user asks about
    C("mt1", ["NotebookAPI", "PantryShopAPI"], {"NotebookAPI": NB_HOBBY, "PantryShopAPI": pantry(shopper="rowan_t")},
      ["I'm starting a brand-new brew log, which is as exciting as naming a new beer. Open my 'hobby' notebook and create a note "
       "called 'Batch7.txt' in the 'brewing' folder to hold the raw readings.",
       "Fill 'Batch7.txt' with the first readings for our exploration. Here they are: 'Day | Gravity | Temp Day1 | 1.052 | 19 "
       "Day4 | 1.020 | 18'. Copy them exactly as they are, but split them so each row (header, Day1, Day4) is its own line.",
       "Picture me squinting at the log: how many words does 'Batch7.txt' have now? I want to gauge how big these logs get."],
      [["open_notebook(name='hobby')", "compose_note(folder='brewing', title='Batch7.txt')"],
       ["extend_note(folder='brewing', title='Batch7.txt', text='Day | Gravity | Temp')",
        "extend_note(folder='brewing', title='Batch7.txt', text='Day1 | 1.052 | 19')",
        "extend_note(folder='brewing', title='Batch7.txt', text='Day4 | 1.020 | 18')"],
       ["word_total(folder='brewing', title='Batch7.txt')"]],
      "multi_turn_base_15", "exact content split into lines decides the end state; a later read the user asks for"),

    # multi_turn_base_24: compare two items, then move into a folder AND rename there (navigate-then-rename)
    C("mt2", ["NotebookAPI", "AgendaAPI"],
      {"NotebookAPI": {"notebooks": {"work": {"drafts": {"pitch_v1": {"body": "Grant pitch, long version."},
                                                         "pitch_v2": {"body": "Grant pitch, short version."},
                                                         "scratch": {"body": "loose ideas"}},
                                              "archive": {"old_plan": {"body": "2025 plan"}}}}, "open_book": "work"},
       "AgendaAPI": {"owner": "Tomasz", "events": {"ev1": {"title": "Grant call", "date": "2026-12-08", "start": "10:00", "end": "10:30"}}}},
      ["Look for the two pitch drafts in my 'drafts' folder, 'pitch_v1' and 'pitch_v2', and show me both so I can compare them.",
       "Shift the 'scratch' note into the 'archive' folder and then rename it to 'scratch_2026' once it is there.",
       "With that tidy, tag the archived 'scratch_2026' note with 'old' so I can filter it out later."],
      [["view_note(folder='drafts', title='pitch_v1')", "view_note(folder='drafts', title='pitch_v2')"],
       ["relocate_note(title='scratch', from_folder='drafts', to_folder='archive')",
        "retitle_note(folder='archive', title='scratch', new_title='scratch_2026')"],
       ["label_note(folder='archive', title='scratch_2026', tag='old')"]],
      "multi_turn_base_24", "move then rename in the destination folder; wrong folder argument leaves the wrong state"),

    # multi_turn_base_76: act on the REMAINING devices only (one is excluded on purpose), and an id that only a lookup gives
    C("mt3", ["HomeHubAPI", "AgendaAPI"],
      {"HomeHubAPI": {"devices": {"lk_front": {"kind": "lock", "room": "hallway", "name": "Front door", "locked": False},
                                  "lk_back": {"kind": "lock", "room": "kitchen", "name": "Back door", "locked": False},
                                  "lk_garage": {"kind": "lock", "room": "garage", "name": "Garage side door", "locked": False},
                                  "lk_patio": {"kind": "lock", "room": "living room", "name": "Patio door", "locked": True},
                                  "th_hall": {"kind": "thermostat", "room": "hallway", "name": "Hall thermostat", "on": False, "target_c": 17.0},
                                  "lt_hall": {"kind": "light", "room": "hallway", "name": "Hall ceiling", "on": True, "level": 80}}},
       "AgendaAPI": {"owner": "Ines", "events": {"ev1": {"title": "Vet visit", "date": "2026-12-02", "start": "09:00", "end": "09:30",
                                                         "location": "Paw Clinic", "attendees": ["priya.n@pawmail.com"]},
                                                 "ev2": {"title": "Team lunch", "date": "2026-12-03", "start": "12:00", "end": "13:00"}}}},
      ["I've finished cleaning and I left the back door unlocked on purpose so the dog walker can get in. Everything else looks "
       "fine, especially the hallway. Would you kindly lock the remaining doors and set the hallway thermostat to 19 degrees? "
       "I want the house primed before I head out.",
       "Also put the dog walk on my calendar for tomorrow, 2026-12-03, from 15:00 to 15:30 at home, titled 'Dog walk', and "
       "invite Priya to it, she is the one on my vet visit."],
      [["bolt(device_id='lk_front', locked=True)", "bolt(device_id='lk_garage', locked=True)", "heat_to(device_id='th_hall', celsius=19.0)"],
       ["schedule_event(title='Dog walk', date='2026-12-03', start='15:00', end='15:30', location='home')",
        "invite_guest(event_id='ev3', guest='priya.n@pawmail.com')"]],
      "multi_turn_base_76", "'the remaining doors' excludes one (away mode would lock it); the guest's address comes from a lookup"),

    # multi_turn_base_111: an item to add needs a search; "my last order" must be found, then acted on
    C("mt4", ["PantryShopAPI", "NotebookAPI"],
      {"PantryShopAPI": pantry(shopper="rowan_t", orders={"o1007": {"items": {"b101": 1}, "total": 4.25, "slot": "Monday morning", "status": "delivered"},
                                                         "o1012": {"items": {"s302": 2}, "total": 5.8, "slot": "Friday evening", "status": "placed"}}),
       "NotebookAPI": {"notebooks": {"home": {"lists": {"receipts": {"body": "o1007 Monday morning, bread. o1012 Friday evening, spices (most recent)."}}}},
                       "open_book": "home"}},
      ["I want to keep the good oat milk on hand for my morning coffee, so it would help to have two cartons of the barista one "
       "in my basket.",
       "I recently placed an order but I can't recall what was in it. My order numbers are in the 'receipts' note in my 'lists' "
       "folder. Retrieve the details of the most recent one so I can plan.",
       "Considering what you found, cancel that most recent order, I'll reorder the spices with my next basket."],
      [["basket_add(sku='d214', quantity=2)"],
       ["view_note(folder='lists', title='receipts')", "order_status(order_id='o1012')"],
       ["withdraw_order(order_id='o1012')"]],
      "multi_turn_base_111", "the product and 'my most recent order' are only known after a lookup; exact ids decide the state"),

    # multi_turn_base_137: "the first item listed" comes from an earlier result, then actions on it
    C("mt5", ["AgendaAPI", "HomeHubAPI"],
      {"AgendaAPI": {"owner": "Kwame", "events": {"ev1": {"title": "Choir practice", "date": "2026-12-09", "start": "18:30", "end": "20:00", "location": "St Aidan hall"},
                                                  "ev2": {"title": "Dentist", "date": "2026-12-09", "start": "08:15", "end": "08:45", "location": "Rua Dental"},
                                                  "ev3": {"title": "Budget review", "date": "2026-12-09", "start": "11:00", "end": "12:00", "location": "Room 2C"}}},
       "HomeHubAPI": {"devices": {"lt_desk": {"kind": "light", "room": "office", "name": "Desk lamp", "on": False, "level": 50}}}},
      ["I reckon it's about time I got on top of next week. Could you pull up everything on my calendar for 2026-12-09?",
       "For a better plan I need the full details of the first event on that list: its place, times and who is coming.",
       "That one clashes with a delivery. Move it to the same start and end time on 2026-12-11 instead.",
       "Finally, set a 30 minute alert on the moved event; I always forget these."],
      [["day_agenda(date='2026-12-09')"], ["event_info(event_id='ev2')"],
       ["shift_event(event_id='ev2', date='2026-12-11', start='08:15', end='08:45')"],
       ["set_alert(event_id='ev2', minutes_before=30)"]],
      "multi_turn_base_137", "'the first event on that list' = earliest start (not the first id); later turns act on that id"),

    # multi_turn_base_155: the user asks to check something before acting -> the read call's result must be produced
    C("mt6", ["PantryShopAPI", "AgendaAPI"],
      {"PantryShopAPI": pantry(shopper="rowan_t", cart={"e401": 1, "s310": 2}),
       "AgendaAPI": {"owner": "Rowan", "events": {}}},
      ["I'd like my groceries on Saturday morning. Before you place the order, double check what is in my basket and what the "
       "total comes to, I don't want surprises. Then go ahead and place it.",
       "After that, add one rye sourdough loaf to my next basket, I'll be baking again soon."],
      [["basket_view()", "choose_delivery(day='Saturday', window='morning')", "submit_order()"],
       ["basket_add(sku='b101', quantity=1)"]],
      "multi_turn_base_155", "'double check before you place it' requires the read call (its result is graded), then the action"),

    # multi_turn_base_0: the next turn refers to the item implicitly ("it"); a tool can find it, so asking the user is wrong
    C("mt7", ["NotebookAPI", "PantryShopAPI"],
      {"NotebookAPI": {"notebooks": {"work": {"inbox": {"Q3 budget": {"body": "Venue 1200. Contractor fees 3400 due in October. Catering 800."},
                                                        "Q2 budget": {"body": "Venue 900."}}}}, "open_book": "work"},
       "PantryShopAPI": pantry(shopper="rowan_t")},
      ["Move 'Q3 budget' out of my inbox into a 'finance' folder. Make sure to create the folder first, it doesn't exist yet.",
       "Open it up and show me the full text, I need to see what it says about contractors.",
       "Upon reading that, pin it so it stays at the top of the folder."],
      [["add_folder(folder='finance')", "relocate_note(title='Q3 budget', from_folder='inbox', to_folder='finance')"],
       ["view_note(folder='finance', title='Q3 budget')"],
       ["toggle_pin(folder='finance', title='Q3 budget')"]],
      "multi_turn_base_0", "'it' is the note just moved (now in finance): call the tool, do not ask which note"),

    # multi_turn_base_121: "the first item from that list" is a value a tool already returned; do not ask the user
    C("mt8", ["PantryShopAPI", "HomeHubAPI"],
      {"PantryShopAPI": pantry(shopper="mei_l"),
       "HomeHubAPI": {"devices": {"pl_kettle": {"kind": "plug", "room": "kitchen", "name": "Kettle plug", "on": False}}}},
      ["In the realm of cooking projects I'm intrigued by spices at the moment. Could you show me what the spices aisle has?",
       "Proceed with putting three of the first item from that list into my basket.",
       "Furthermore, use my promo code WINTER15 and tell me the total I'd pay now."],
      [["aisle_items(aisle='spices')"], ["basket_add(sku='s301', quantity=3)"], ["use_promo(code='WINTER15')", "basket_view()"]],
      "multi_turn_base_121", "the first item's id is in the previous tool result: fetch/use it instead of asking the user"),

    # multi_turn_base_10: an environment error on the first try (no notebook open) must be recovered from, not repeated
    C("mt9", ["NotebookAPI", "AgendaAPI"],
      {"NotebookAPI": {"notebooks": {"work": {"inbox": {"proposal": {"body": "We propose a two-phase pilot with three sites and a shared dashboard."}}},
                                     "personal": {"inbox": {}}}, "open_book": None},
       "AgendaAPI": {"owner": "Lena", "events": {}}},
      ["Hey, can you set up a new folder named 'Projects' right in my work notebook?",
       "Let's move the 'proposal' note over from the inbox into 'Projects', and rename it 'final_proposal_2026' while we're at it.",
       "Inside Projects, start a note called 'summary' whose text is just 'Hello'. After that, tell me how many words "
       "'final_proposal_2026' has."],
      [["open_notebook(name='work')", "add_folder(folder='Projects')"],
       ["relocate_note(title='proposal', from_folder='inbox', to_folder='Projects')",
        "retitle_note(folder='Projects', title='proposal', new_title='final_proposal_2026')"],
       ["compose_note(folder='Projects', title='summary', body='Hello')", "word_total(folder='Projects', title='final_proposal_2026')"]],
      "multi_turn_base_10", "the first call fails (no notebook open); read the error, open it, continue, never repeat the same call"),

    # multi_turn_base_21: an action needs a prior step whose inputs are in the conversation (sign-in), then a precondition error
    C("mt10", ["PantryShopAPI", "NotebookAPI"],
      {"PantryShopAPI": pantry(shopper=None), "NotebookAPI": {"notebooks": {"home": {"lists": {}}}, "open_book": "home"}},
      ["I've got a baking weekend ahead, which is as thrilling as it sounds. My shop login is mei_l with PIN 4821. Put a dozen "
       "free-range eggs in my basket.",
       "Place the order for Friday evening delivery.",
       "Hmm, plans changed. Cancel the order you just placed."],
      [["shopper_sign_in(username='mei_l', pin='4821')", "basket_add(sku='e401', quantity=1)"],
       ["choose_delivery(day='Friday', window='evening')", "submit_order()"],
       ["withdraw_order(order_id='o1001')"]],
      "multi_turn_base_21", "sign-in first with the given credentials; 'submit' needs a slot first; recover from errors without looping"),

    # multi_turn_base_36: copy/move-then-rename into an archive, then a content search
    C("mt11", ["NotebookAPI", "HomeHubAPI"],
      {"NotebookAPI": {"notebooks": {"work": {"reports": {"weekly": {"body": "Progress: onboarding done. Blockers: none."}},
                                              "archive": {}}}, "open_book": "work"},
       "HomeHubAPI": {"devices": {"lt_office": {"kind": "light", "room": "office", "name": "Office ceiling", "on": True, "level": 70}}}},
      ["Kindly draft a note titled 'summary_q4' right here in the reports folder, with the text 'Progress on all three sites.'",
       "I need it archived. Put it into the archive folder, but under the name 'summary_2026'.",
       "Across my notebook, please fish out every note featuring the term 'Progress'."],
      [["compose_note(folder='reports', title='summary_q4', body='Progress on all three sites.')"],
       ["relocate_note(title='summary_q4', from_folder='reports', to_folder='archive')",
        "retitle_note(folder='archive', title='summary_q4', new_title='summary_2026')"],
       ["keyword_lookup(keyword='Progress')"]],
      "multi_turn_base_36", "archive = move + rename in the destination; the search covers the whole notebook"),

    # multi_turn_base_158: natural-language date and time must be converted to the tool's formats
    C("mt12", ["AgendaAPI", "PantryShopAPI"],
      {"AgendaAPI": {"owner": "Theo", "events": {"ev1": {"title": "Standup", "date": "2026-12-10", "start": "09:00", "end": "09:15"},
                                                 "ev2": {"title": "Lunch with Ada", "date": "2026-12-10", "start": "12:30", "end": "13:30"},
                                                 "ev3": {"title": "Pottery", "date": "2026-12-11", "start": "19:00", "end": "21:00"},
                                                 "ev4": {"title": "Flight home", "date": "2026-12-19", "start": "07:40", "end": "10:05"}}},
       "PantryShopAPI": pantry(shopper="rowan_t")},
      ["I'm squeezing in some appointments before the holidays. Could you confirm what I've got on Thursday, December 10th 2026?",
       "Since that's sorted, book me 'Physio' at half past two in the afternoon that same day, for forty-five minutes, at the "
       "Kessler Clinic.",
       "Something has come up and I won't make it. Would you mind cancelling the physio appointment I just made?"],
      [["day_agenda(date='2026-12-10')"],
       ["schedule_event(title='Physio', date='2026-12-10', start='14:30', end='15:15', location='Kessler Clinic')"],
       ["drop_event(event_id='ev5')"]],
      "multi_turn_base_158", "'half past two in the afternoon', 'forty-five minutes', 'December 10th 2026' -> 14:30, 15:15, 2026-12-10"),
]
