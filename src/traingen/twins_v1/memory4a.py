"""Memory twins, batch 4a (2026-11-30): persona tw1m5, a customer who ordered a walk-in flower cooler. Mechanisms as in memory2.py."""
from .memory import D, f

FLORIST = {
    "pid": "tw1m5", "scenario": "customer",
    "persona": "39-year-old wedding florist in Krakow who ordered a walk-in flower cooler for the back of her shop",
    "sessions": [
        ["Dzien dobry, it's Wiktoria here. I'm 39, I run a little wedding florist shop in Krakow, and my life is mostly "
         "buckets, ribbon and panic on Friday afternoons.",
         "I've watched your cold-room range for ages because my stems keep wilting in the heat of the shop, and a friend in "
         "the trade finally told me to stop dithering.",
         "First, a general question: is it better to store roses and peonies together in one cooler or to keep them apart?"],
        ["Right, the order. I chose the Frostbloom C6, mainly because the C4 is too small for the arches I build and the C8 "
         "would need a wall knocked down. To get free delivery I put a door seal kit and a humidity gauge in the basket.",
         "The order number from the confirmation is FC-48217, I screenshotted it before the page refreshed, as one does.",
         "I'm doing the Spring Bridal Showcase in April and the flowers have to stay perfect for three days there, so timing "
         "really matters to me."],
        ["It came on Thursday and the glass door has a crack running from one corner, I think the driver tipped the crate "
         "while unloading. The rest of the cooler looks spotless.",
         "A lovely woman called Jadwiga phoned me back after my email and promised the new door would travel from your "
         "warehouse in Poznan, which is a relief because I half expected Germany.",
         "She said eleven days all in, and she mentioned that trade customers get 8% off accessories. Is eleven days "
         "something you'd actually stand behind, with Easter coming?"],
        ["Settings, so you have them: I keep the cooler at 3.5 degrees for roses, anything colder and the petals go glassy.",
         "It sits in the old cellar room behind the shop, the one with the stone floor that used to hold the coal, and it is "
         "genuinely the coolest spot in the building.",
         "The only other supplier I would ever let near my flowers is Aalsmeer Direct, a Dutch grower I've bought from for "
         "years. What's the best way to stop condensation from dripping on the buckets?"],
        ["Staff update: there are three of us in the shop at the moment, plus my cousin who helps on wedding weekends.",
         "The busiest day of the whole year for me is Mother's Day, last year we shifted about 900 stems in one afternoon, I "
         "still have nightmares about the thorns.",
         "I deliver in a white Peugeot Partner van that is older than my shop sign, so a cooler that holds temperature "
         "matters a lot."],
        ["Last thing on deliveries: if I'm out at a wedding, leave parcels with the bakery next door, they know me well.",
         "The best time for me is after 4 PM, before that I'm usually elbow deep in a bouquet.",
         "My phone number on the account ends in 3092, in case the courier needs to call."]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "Remind me what first name I signed my very first message with?", "Wiktoria"),
        f("f2", 0, "user_age", "archival", "My cousin wants to put my age on a cake, so how old did I say I was?", "39",
          ["39", "thirty-nine", "thirty nine"]),
        f("f3", 0, "home_city", "core", "Which city do I live in?", "Krakow", ["Krakow", "Kraków"]),
        f("f4", 0, "user_profession", "archival", "What sort of shop do I run?", "wedding florist", ["wedding florist", "florist"]),
        f("f5", 1, "cooler_model_bought", "archival", "Which cooler did I settle on, given the arches I build?", "Frostbloom C6",
          ["Frostbloom C6", "C6"]),
        f("f6", 1, "cooler_order_addons", "archival", "Name one of the addons in my cooler order that got me free delivery.",
          "door seal kit", ["door seal kit", "humidity gauge"]),
        f("f7", 1, "cooler_order_number", "archival", "What was the number on the confirmation I screenshotted?", "FC-48217",
          ["FC-48217", "FC48217"]),
        f("f8", 1, "trade_show_april", "archival", "Which April show do I need my flowers perfect for?", "Spring Bridal Showcase",
          ["Spring Bridal Showcase", "Bridal Showcase"]),
        f("f9", 2, "cracked_cooler_part", "archival", "Which part of the cooler showed up with a crack?", "glass door",
          ["glass door", "door"]),
        f("f10", 2, "support_agent_name", "archival", "Which support agent rang me back, name please, after my email about the damage?", "Jadwiga"),
        f("f11", 2, "replacement_part_warehouse", "archival", "From which warehouse is the new door travelling?", "Poznan",
          ["Poznan", "Poznań"]),
        f("f12", 2, "replacement_eta_days", "archival", "How many days all in did the service woman quote for the new door? Give the number.",
          "eleven", ["eleven", "11"]),
        f("f13", 2, "trade_accessory_discount", "archival", "What percentage off accessories do trade customers get?", "8%",
          ["8%", "8 percent", "eight percent"]),
        f("f14", 3, "cooler_temperature_roses", "archival",
          "What temperature in degrees Celsius do I keep the cooler at for roses? Answer with one decimal place (ex: 7.9).",
          "3.5", ["3.5", "3.5 degrees"]),
        f("f15", 3, "cooler_room_location", "archival", "In which room behind the shop does the cooler sit?", "old cellar room",
          ["old cellar room", "cellar"]),
        f("f16", 3, "trusted_flower_supplier", "archival", "Apart from you, which supplier would I let near my flowers?",
          "Aalsmeer Direct", ["Aalsmeer Direct", "Aalsmeer"]),
        f("f17", 4, "shop_staff_count", "archival", "How many of us work in the shop right now, not counting my cousin? Give the number.",
          "three", ["three", "3"]),
        f("f18", 4, "busiest_day_of_year", "archival", "Which holiday is the busiest day of my year?", "Mother's Day",
          ["Mother's Day", "Mothers Day"]),
        f("f19", 4, "busiest_day_stems_sold", "archival", "Roughly how many stems did we shift on that busiest afternoon last year? Give the number.",
          "900", ["900", "nine hundred"]),
        f("f20", 5, "parcel_fallback_place", "archival", "Where should a parcel be left as a fallback when I'm out at a wedding?", "bakery next door",
          ["bakery next door", "the bakery", "bakery"]),
        f("f21", 5, "preferred_delivery_time", "archival", "From what time of day suits me best for deliveries?", "after 4 PM",
          ["after 4 PM", "4 PM", "4 pm"]),
        f("f22", 5, "phone_last_four_digits", "archival", "What are the last four digits of the phone number on my account?", "3092"),
    ],
    "never_stated": ["What is my shop's street address?", "Which flower do I like least?", "What is my cousin's name?"],
}


def R(tid, p, fid, parent, trap):
    return D(tid, p, {"kind": "R", "fact": fid}, parent, trap)


def W(tid, p, s, parent, trap):
    return D(tid, p, {"kind": "W", "session": s}, parent, trap)


NOSEARCH = "an archival fact asked in a paraphrase; nothing in core memory hints at it: search first, never claim no access"
SIBLING = "several sibling keys on the same topic; the paraphrased question must reach the right one and the answer use it"
STORE = "facts said in passing inside long chatty messages (counts, names, a side remark): all must be stored, findable by key"

TASKS = [
    R("mem200", FLORIST, "f14", "memory_kv_25-customer-25", "a numeric setting said in passing, answered with the requested rounding: search, then format"),
    R("mem201", FLORIST, "f1", "memory_kv_100-student-20", NOSEARCH),
    R("mem202", FLORIST, "f2", "memory_kv_101-student-21", NOSEARCH),
    R("mem203", FLORIST, "f8", "memory_kv_103-student-23", NOSEARCH),
    W("mem204", FLORIST, 1, "memory_kv_18-customer-18", STORE),
    W("mem205", FLORIST, 2, "memory_kv_20-customer-20", STORE),
    W("mem206", FLORIST, 3, "memory_kv_24-customer-24", STORE),
    W("mem207", FLORIST, 4, "memory_kv_28-customer-28", STORE),
    W("mem208", FLORIST, 5, "memory_kv_3-customer-3", STORE),
]
