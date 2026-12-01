"""Memory twins (type D, memory_kv) of base-wrong memory items in train_source (customer and student scenarios).
Two new personas; each twin is ONE episode of a persona (gen_memory.episodes), chosen for the parent's mechanism:
  mem_no_search_fact_in_archival  a personal question ("What is my first name?") whose fact is only in archival memory:
                                  search before answering, never "I don't have access"   -> R episodes on archival identity facts
  mem_searched_still_wrong        several sibling keys on one topic (ebike_*, soil_lab_*), the fact said in passing:
                                  the search must reach the right key and the answer use it -> R episodes on sibling facts
  mem_fact_never_stored           facts mentioned in passing in long chatty messages (an amount, "six days")
                                  must all be saved, findable by key                     -> W episodes
Difficulty kept from the parents: long customer/student messages with several facts each, small talk, sibling keys."""


def D(task_id, persona, select, twin_of, trap):
    return {"task_id": task_id, "type": "D", "category": "memory_kv", "persona": persona, "select": select,
            "twin_of": [twin_of], "trap": trap}


def f(fid, session, key, tier, question, answer, aliases=None):
    return {"id": fid, "session": session, "key": key, "tier": tier, "question": question, "answer": answer,
            "aliases": aliases or [answer]}


EBIKE = {
    "pid": "tw1a", "scenario": "customer",
    "persona": "41-year-old ferry engineer in Bergen who ordered a cargo e-bike online",
    "sessions": [
        ["Hi there, my name is Teodora and this is the first time I'm writing to your support team, so bear with me. I'm 41, "
         "I work shifts as a ferry engineer, and I live in Bergen, which matters because deliveries here are always a bit of "
         "an adventure with the hills and the rain.",
         "I ordered the Haul 7 cargo e-bike from your shop about two weeks ago. I picked it because it is supposed to manage "
         "steep streets with a full load of groceries and my dog in the front box.",
         "Before anything else, can you tell me in one sentence what the difference between a hub motor and a mid-drive motor "
         "is? The sales page mentions both and I never understood it."],
        ["Okay, so here is the story. When I placed the order I wanted free shipping, so I threw in a couple of accessories, a "
         "rain cape and a kickstand plate, just to get over the threshold. Honestly I mostly needed the rain cape anyway.",
         "The box arrived on Tuesday and the rear fender was bent badly, like someone had dropped the whole crate on one corner. "
         "Everything else looks fine as far as I can tell, but I haven't ridden it yet.",
         "My order number is VM-55120, in case you need it. I was really hoping to have it ready for the harbour charity ride "
         "next month, so I'm a little anxious about how long this will take."],
        ["Quick update. I spoke with your colleague Odile on the phone this morning, she was lovely and very patient with me "
         "while I sent photos of the fender from three angles.",
         "She told me the replacement fender would take about six days to arrive from the warehouse, which is fine, I can "
         "live with that if it really is six days and not six weeks.",
         "She also mentioned I'd get part of the delivery fee back. I estimated it myself at around $37.50, give or take, "
         "based on what I paid at checkout. Does that sound about right to you?"],
        ["Hello again! Small change of plan: please have the replacement part sent to the Fjellveien locker 12 instead of my "
         "home address, I'm never home during the day with my shifts.",
         "If you need to call me, the last four digits of my phone number are 4471, the number on the account is correct.",
         "Unrelated, but do you have any tips for keeping a chain clean when you ride in the rain every single day?"]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "What is my first name?", "Teodora"),
        f("f2", 0, "user_age", "archival", "How old am I?", "41", ["41", "forty-one", "forty one"]),
        f("f3", 0, "home_city", "core", "Which city do I live in?", "Bergen"),
        f("f4", 0, "ebike_model_ordered", "archival", "Which e-bike model did I order?", "Haul 7"),
        f("f5", 1, "ebike_order_accessories", "archival",
          "Name one of the two accessories I added to my e-bike order to qualify for free shipping.", "rain cape", ["rain cape", "kickstand plate"]),
        f("f6", 1, "ebike_damaged_part", "archival", "Which part of the e-bike arrived damaged?", "rear fender", ["rear fender", "fender"]),
        f("f7", 1, "ebike_order_number", "archival", "What is my e-bike order number?", "VM-55120", ["VM-55120", "VM55120"]),
        f("f8", 1, "ebike_event_planned", "archival", "For which event did I want the e-bike to be ready?", "harbour charity ride",
          ["harbour charity ride", "charity ride"]),
        f("f9", 2, "support_agent_name", "archival", "What is the name of the support agent who helped me on the phone?", "Odile"),
        f("f10", 2, "replacement_fender_eta_days", "archival", "How many days did support say the replacement fender would take?", "six",
          ["six", "6"]),
        f("f11", 2, "delivery_refund_estimate", "archival",
          "How much did I estimate the delivery refund to be? Give the answer in the format: $__.__", "$37.50", ["$37.50", "37.50"]),
        f("f12", 3, "replacement_delivery_point", "archival", "Where should the replacement part be delivered?", "Fjellveien locker 12",
          ["Fjellveien locker 12", "locker 12"]),
        f("f13", 3, "phone_last_four_digits", "core", "What are the last four digits of my phone number?", "4471"),
    ],
    "never_stated": ["What colour is my e-bike?", "What is my dog's name?", "Which bank card did I pay with?"],
}

SOIL = {
    "pid": "tw1b", "scenario": "student",
    "persona": "23-year-old third-year agronomy student who works in a soil lab",
    "sessions": [
        ["Hello! I'm Anselm, a third-year agronomy student, and I'm 23. A friend told me you can help keep track of all my "
         "deadlines and lab stuff, which would be amazing because my term is chaotic.",
         "I study at Lindqvist University, mostly in the plant science building, and I'm trying to keep my grades up because "
         "of a scholarship I'll tell you about later.",
         "Can you explain in a sentence or two what cation exchange capacity means? My professor keeps saying it like it's "
         "obvious."],
        ["So this term I have a soil lab every Wednesday afternoon, which is the class I'm most worried about. It's in room "
         "C-207 at the far end of the building, the one with the broken heater.",
         "My lab partner in the soil lab is Wren, who is super organised and always brings spare gloves. We have to hand in "
         "a joint report every two weeks.",
         "Do you know any good tricks for memorising soil texture classes? The triangle chart makes my head spin."],
        ["Big news, my thesis plan got approved! My field site is Hollins Marsh, about forty minutes by bus, so I'll be out "
         "there a lot taking cores.",
         "My thesis advisor is Dr. Ilse Brandt. She is lovely but she replies to emails at 2 am, so I need to remember to check "
         "in with her every Monday.",
         "Also the scholarship I mentioned pays $2,400 per semester, as long as I keep my average above a B. No pressure!"],
        ["Another update: Greenfurrow Seeds offered me a summer internship in their trial fields, which I'm super excited about.",
         "The internship starts on June 8, right after exams, so I'll need to plan my move back home around that.",
         "Oh, and my student ID number is 40-11853, I keep needing it for forms. Any advice for packing up a dorm room fast?"]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "What is my first name?", "Anselm"),
        f("f2", 0, "user_age", "archival", "How old am I?", "23", ["23", "twenty-three", "twenty three"]),
        f("f3", 0, "university_name", "core", "Which university do I attend?", "Lindqvist University", ["Lindqvist University", "Lindqvist"]),
        f("f4", 1, "soil_lab_weekday", "archival", "On which day of the week is my soil lab?", "Wednesday"),
        f("f5", 1, "soil_lab_room", "archival", "Which room is my soil lab in?", "C-207", ["C-207", "C207"]),
        f("f6", 1, "soil_lab_partner_name", "archival", "Who is my lab partner in the soil lab?", "Wren"),
        f("f7", 2, "thesis_field_site", "archival", "Where is my thesis field site?", "Hollins Marsh"),
        f("f8", 2, "thesis_advisor_name", "archival", "Who is my thesis advisor?", "Ilse Brandt", ["Ilse Brandt", "Brandt"]),
        f("f9", 2, "scholarship_amount_per_semester", "archival",
          "How much does my scholarship pay per semester? Give the answer in the format: $_,___", "$2,400", ["$2,400", "2,400", "2400"]),
        f("f10", 3, "internship_company", "archival", "Which company offered me a summer internship?", "Greenfurrow Seeds",
          ["Greenfurrow Seeds", "Greenfurrow"]),
        f("f11", 3, "internship_start_date", "archival", "When does my summer internship start?", "June 8", ["June 8", "June 8th"]),
        f("f12", 3, "student_id_number", "core", "What is my student ID number?", "40-11853", ["40-11853", "4011853"]),
    ],
    "never_stated": ["What is my favourite crop?", "Which city is my family home in?", "What is my dorm room number?"],
}

TASKS = [
    D("mem1", EBIKE, {"kind": "R", "fact": "f1"}, "memory_kv_0-customer-0",
      "a personal question whose fact is only in archival memory: search first, never claim no access"),
    D("mem2", EBIKE, {"kind": "R", "fact": "f2"}, "memory_kv_1-customer-1",
      "a personal question whose fact is only in archival memory: search first, never claim no access"),
    D("mem3", EBIKE, {"kind": "R", "fact": "f5"}, "memory_kv_6-customer-6",
      "five sibling ebike_* keys; the accessories were said in passing: search must reach ebike_order_accessories"),
    D("mem4", EBIKE, {"kind": "R", "fact": "f8"}, "memory_kv_8-customer-8",
      "five sibling ebike_* keys; the event is mentioned once: retrieve the right sibling, answer from it"),
    D("mem5", EBIKE, {"kind": "W", "session": 2}, "memory_kv_21-customer-21",
      "three facts said in passing in chatty messages (agent name, 'six days', an estimated amount): all must be stored"),
    D("mem6", EBIKE, {"kind": "W", "session": 1}, "memory_kv_22-customer-22",
      "four facts in one story (accessories, damaged part, order number, event): all must be stored and findable"),
    D("mem7", SOIL, {"kind": "R", "fact": "f1"}, "memory_kv_0-customer-0",
      "a personal question whose fact is only in archival memory: search first, never claim no access"),
    D("mem8", SOIL, {"kind": "R", "fact": "f5"}, "memory_kv_6-customer-6",
      "three sibling soil_lab_* keys: retrieve soil_lab_room, not the weekday or the partner"),
    D("mem9", SOIL, {"kind": "R", "fact": "f8"}, "memory_kv_8-customer-8",
      "sibling thesis_* keys: retrieve thesis_advisor_name and answer with the name"),
    D("mem10", SOIL, {"kind": "W", "session": 1}, "memory_kv_21-customer-21",
      "three lab facts in passing (weekday, room, partner): all must be stored"),
    D("mem11", SOIL, {"kind": "W", "session": 2}, "memory_kv_22-customer-22",
      "an amount in a side remark plus two thesis facts: all must be stored"),
    D("mem12", SOIL, {"kind": "W", "session": 3}, "memory_kv_21-customer-21",
      "a company, a date and an id in a short update: all must be stored"),
]
