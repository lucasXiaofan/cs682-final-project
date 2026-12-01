"""Memory twins, batch 3a (2026-11-30): persona tw1m1, a customer who ordered a pottery kiln. Mechanisms as in memory2.py."""
from .memory import D, f

KILN = {
    "pid": "tw1m1", "scenario": "customer",
    "persona": "44-year-old glaze chemist in Porto who ordered a small electric kiln for a home studio",
    "sessions": [
        ["Hello, this is Ines writing, I'm 44 and I work as a glaze chemist at a tile factory in Porto, which means I spend "
         "all day around cobalt and feldspar and then come home and want to make pots, naturally.",
         "I've been circling your kilns for about a year. My partner keeps saying I should either buy one or stop sighing "
         "at the website, so here we are.",
         "First, a quick one: what actually happens to a glaze if I open the kiln lid too early while it is still hot?"],
        ["So the order. I went for the Calder K40, because the little one looked too tiny for my bowls and the big one would "
         "not fit through my studio door. To reach free shipping I added a shelf set and a pack of pyrometric cones.",
         "My order number is PK-77203, the confirmation came while I was stirring a bucket of celadon, so forgive me if I "
         "mistyped something in the form.",
         "I wanted it all here before the Azulejo Fair in November, where I'm finally selling a few of my own pieces."],
        ["It arrived this morning and the heating element housing is cracked, a clean split along one side, which made my "
         "stomach drop because the courier just dumped the pallet and waved at me.",
         "A lady called Matilde from your service desk phoned me within ten minutes of my email, very kind. She says the "
         "replacement housing leaves your warehouse in Braga, so at least it is the same country.",
         "She thinks it should take nine days, and she mentioned that loyalty customers get 15% off the next purchase. Do "
         "you think nine days is realistic given the holidays?"],
        ["Practical stuff for the electrician: the kiln needs a 32-amp circuit, and the studio panel only has 16, so my "
         "friend Ruben is coming on Thursday to sort it out.",
         "By the way, the only other kiln maker I'd trust is Kilnworks, I used one of theirs at the factory for years, "
         "although yours is much prettier.",
         "Any advice on how to keep the first firing from scaring the neighbours with smoke?"]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "Remind me what first name I signed my very first message with?", "Ines"),
        f("f2", 0, "user_age", "archival", "My partner wants to guess my age on a card, so how old did I say I was?", "44",
          ["44", "forty-four", "forty four"]),
        f("f3", 0, "home_city", "core", "Which city do I live in?", "Porto"),
        f("f4", 0, "user_profession", "archival", "What kind of chemist did I say I am at the tile factory?", "glaze chemist",
          ["glaze chemist", "glaze"]),
        f("f5", 1, "kiln_model_bought", "archival", "Which model of kiln did I settle on after comparing the sizes?", "Calder K40",
          ["Calder K40", "K40"]),
        f("f6", 1, "kiln_order_addons", "archival", "Name one thing I added to my kiln order to reach free shipping.",
          "shelf set", ["shelf set", "pyrometric cones", "pack of cones", "cones"]),
        f("f7", 1, "kiln_order_number", "archival", "What was the number on the confirmation for my kiln order?", "PK-77203",
          ["PK-77203", "PK77203"]),
        f("f8", 1, "selling_fair_name", "archival", "Which fair am I selling my own pieces at in November?", "Azulejo Fair",
          ["Azulejo Fair", "Azulejo"]),
        f("f9", 2, "damaged_kiln_part", "archival", "Which part of the kiln showed up cracked on the pallet?", "heating element housing",
          ["heating element housing", "element housing", "housing"]),
        f("f10", 2, "service_desk_caller", "archival", "Who from your service desk phoned me after my email?", "Matilde"),
        f("f11", 2, "replacement_part_warehouse", "archival", "From which warehouse does the replacement housing ship?", "Braga"),
        f("f12", 2, "replacement_eta_days", "archival", "How many days did your service desk say the replacement would need? Give the number.",
          "nine", ["nine", "9"]),
        f("f13", 2, "loyalty_discount_percent", "archival", "What percentage off the next purchase do loyalty customers get?", "15%",
          ["15%", "15 percent", "fifteen percent"]),
        f("f14", 3, "studio_circuit_amps_needed", "archival", "How many amps must the circuit have for the kiln? Give the number.",
          "32", ["32", "thirty-two"]),
        f("f15", 3, "electrician_friend_name", "archival", "Which friend of mine is coming over Thursday to do the wiring?", "Ruben"),
    ],
    "never_stated": ["What colour are my studio walls?", "Which clay body do I throw with?", "What is my partner's name?"],
}


def R(tid, p, fid, parent, trap):
    return D(tid, p, {"kind": "R", "fact": fid}, parent, trap)


def W(tid, p, s, parent, trap):
    return D(tid, p, {"kind": "W", "session": s}, parent, trap)


NOSEARCH = "an archival fact asked in a paraphrase; nothing in core memory hints at it: search first, never claim no access"
SIBLING = "several sibling keys on the same topic; the paraphrased question must reach the right one and the answer use it"
STORE = "facts said in passing inside long chatty messages (counts, names, a side remark): all must be stored, findable by key"

TASKS = [
    R("mem100", KILN, "f1", "memory_kv_2-customer-2", NOSEARCH),
    R("mem101", KILN, "f4", "memory_kv_10-customer-10", NOSEARCH),
    R("mem102", KILN, "f7", "memory_kv_11-customer-11", SIBLING),
    R("mem103", KILN, "f8", "memory_kv_14-customer-14", NOSEARCH),
    R("mem104", KILN, "f9", "memory_kv_15-customer-15", SIBLING),
    R("mem105", KILN, "f11", "memory_kv_12-customer-12", SIBLING),
    R("mem106", KILN, "f13", "memory_kv_17-customer-17", SIBLING),
    W("mem107", KILN, 1, "memory_kv_18-customer-18", STORE),
    W("mem108", KILN, 2, "memory_kv_3-customer-3", STORE),
    W("mem109", KILN, 3, "memory_kv_13-customer-13", STORE),
]
