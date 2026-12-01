"""Memory twins, batch 3b (2026-11-30): persona tw1m2, a customer who bought a robotic lawnmower. Mechanisms as in memory2.py."""
from .memory import D, f

MOWER = {
    "pid": "tw1m2", "scenario": "customer",
    "persona": "58-year-old city bus driver in Cork who bought a robotic lawnmower for a sloping garden",
    "sessions": [
        ["Evening! Name's Fintan, I'm 58, and I drive the number 208 bus around Cork, which means I spend my days in traffic "
         "and my evenings staring at a lawn that refuses to stay short.",
         "My knees have decided that pushing a mower up my slope is no longer part of the deal, so I did something sensible "
         "for once and went shopping on your site.",
         "Before I forget: does rain actually damage one of these robot mowers, or is that just something the salesman said?"],
        ["I bought the Verdane R3, the one that says it handles a 35 percent slope, which my garden roughly is if you "
         "squint. I also ordered a spare blade pack and a little garage ramp so it can dock out of the weather.",
         "The order reference is LM-90216. I wrote it on the back of my hand at the till, then washed my hands, so thank "
         "goodness for the email.",
         "I'm hoping it is all running before my daughter's wedding in June, because the photographer wants the garden "
         "looking like a golf course."],
        ["Delivered on Monday, but the boundary wire reel was missing from the box. Everything else was there, still wrapped, "
         "so it looks like a packing slip mix-up rather than anything damaged.",
         "A very patient man named Cormac rang me back and said the missing reel would be posted from your depot in Limerick, "
         "so not far at all.",
         "He said to expect it in four working days, and I was told I qualify for a 10 euro voucher as an apology. Is that "
         "voucher applied automatically, or do I need to claim it?"],
        ["For installing the wire, my neighbour Declan has offered his pegging hammer, so I won't need to buy one.",
         "The garden is 220 square metres in total, I paced it out twice because I didn't trust myself the first time.",
         "Oh, and the mower docks beside the back door under the awning, I've already marked the spot with a flowerpot. Any "
         "tip for keeping slugs out of the dock?"]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "I've gone blank, what first name did I introduce myself with?", "Fintan"),
        f("f2", 0, "user_age", "archival", "How old did I tell you I was?", "58", ["58", "fifty-eight", "fifty eight"]),
        f("f3", 0, "home_city", "core", "Which city do I live in?", "Cork"),
        f("f4", 0, "bus_route_driven", "archival", "Which route number did I say I drive around town?", "208", ["208", "number 208"]),
        f("f5", 1, "mower_model_bought", "archival", "Which mower model did I go for in the end?", "Verdane R3", ["Verdane R3", "R3"]),
        f("f6", 1, "mower_slope_percent", "archival", "What slope percentage is the mower supposed to handle for my garden? Give the number.",
          "35", ["35", "thirty-five"]),
        f("f7", 1, "mower_order_extras", "archival", "Name one of the extras I ordered along with the mower.", "spare blade pack",
          ["spare blade pack", "blade pack", "garage ramp", "ramp"]),
        f("f8", 1, "mower_order_reference", "archival", "What reference did I write on my hand for the mower order?", "LM-90216",
          ["LM-90216", "LM90216"]),
        f("f9", 1, "family_event_in_june", "archival", "What family occasion in June do I want the garden ready for?", "daughter's wedding",
          ["daughter's wedding", "wedding"]),
        f("f10", 2, "missing_mower_item", "archival", "Which item was missing from the mower box when it arrived?", "boundary wire reel",
          ["boundary wire reel", "wire reel", "boundary wire"]),
        f("f11", 2, "callback_agent_name", "archival", "What was the name of the man who rang me back about the mower?", "Cormac"),
        f("f12", 2, "missing_item_depot_town", "archival", "From which depot is the missing reel being posted?", "Limerick"),
        f("f13", 2, "missing_item_eta_working_days", "archival", "In how many working days should the reel arrive? Give the number.",
          "four", ["four", "4"]),
        f("f14", 2, "apology_voucher_euros", "archival", "How many euros is the apology voucher I qualify for? Give the number.",
          "10", ["10", "ten"]),
        f("f15", 3, "neighbour_helper_name", "archival", "Which neighbour lent me his pegging hammer for the wire?", "Declan"),
    ],
    "never_stated": ["What colour is my mower?", "What is my daughter's name?", "What kind of grass do I have?"],
}


def R(tid, p, fid, parent, trap):
    return D(tid, p, {"kind": "R", "fact": fid}, parent, trap)


def W(tid, p, s, parent, trap):
    return D(tid, p, {"kind": "W", "session": s}, parent, trap)


NOSEARCH = "an archival fact asked in a paraphrase; nothing in core memory hints at it: search first, never claim no access"
SIBLING = "several sibling keys on the same topic; the paraphrased question must reach the right one and the answer use it"
STORE = "facts said in passing inside long chatty messages (counts, names, a side remark): all must be stored, findable by key"

TASKS = [
    R("mem110", MOWER, "f1", "memory_kv_16-customer-16", NOSEARCH),
    R("mem111", MOWER, "f4", "memory_kv_26-customer-26", NOSEARCH),
    R("mem112", MOWER, "f6", "memory_kv_19-customer-19", SIBLING),
    R("mem113", MOWER, "f9", "memory_kv_29-customer-29", NOSEARCH),
    R("mem114", MOWER, "f10", "memory_kv_23-customer-23", SIBLING),
    R("mem115", MOWER, "f12", "memory_kv_27-customer-27", SIBLING),
    R("mem116", MOWER, "f14", "memory_kv_5-customer-5", SIBLING),
    W("mem117", MOWER, 1, "memory_kv_4-customer-4", STORE),
    W("mem118", MOWER, 2, "memory_kv_7-customer-7", STORE),
    W("mem119", MOWER, 3, "memory_kv_22-customer-22", STORE),
]
