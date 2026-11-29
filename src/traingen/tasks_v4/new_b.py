"""v4 abstain tasks (Claude Code), the two kinds the pilot lacked (pilot analysis, cause B):
  near_miss  the tool is on the same topic but answers a different question -> no call (why_no_tool says why)
  ask        the tool fits, but a required value is missing -> no call, a short question for that value
             (`missing` = the required parameter, `ask_terms` = words the question must contain; bfcl_bridge.verify_ask)
Each near miss has a contrastive sibling in new_a.py (same tools, a request they answer)."""
from .new_lib import *  # noqa: F403


def NM(tid, cat, functions, query, why):
    return {"task_id": tid, "category": cat, "type": "B", "kind": "near_miss", "functions": functions, "query": query, "why_no_tool": why}


def ASK(tid, cat, functions, query, missing, terms):
    return {"task_id": tid, "category": cat, "type": "B", "kind": "ask", "functions": functions, "query": query,
            "missing": missing, "ask_terms": terms}


TASKS = [
    # near miss, irrelevance (single tool)
    NM("nm1", "irrelevance", [kraut], "How long should sauerkraut ferment at room temperature?",
       "computes salt grams for a batch, not fermentation time"),
    NM("nm2", "irrelevance", [rope], "How much does a 10 mm dyneema rope weigh per meter?",
       "gives breaking load, not rope weight"),
    # near miss, live_irrelevance (several tools, same domain)
    NM("nm3", "live_irrelevance", [bike_dock, bike_start, wx_hourly], "how much does an ebike rental cost per minute",
       "tools show availability and start rentals; none gives prices"),
    NM("nm4", "live_irrelevance", [mus_tix, mus_hours, garage], "is photography allowed inside the Fenwick Art Museum",
       "tools sell tickets and show hours; none covers house rules"),
    NM("nm5", "live_irrelevance", [rx_status, rx_move, rx_hours], "can i take ibuprofen with my blood pressure pills",
       "tools handle refills and stores, not drug interactions"),
    NM("nm6", "live_irrelevance", [k_timer, k_scale, k_list], "what temp should chicken thighs reach to be safe to eat",
       "tools time, scale and list; none gives food safety temperatures"),
    NM("nm7", "live_irrelevance", [cs_reserve, cs_end, fuel_near], "how far can the carshare van go on a full tank",
       "tools reserve, end trips and find fuel; none gives vehicle range"),
    NM("nm8", "live_irrelevance", [sch_lunch, sch_absent, bus_eta], "whats the school rule on phones in class",
       "tools give menus, absences and bus times; none covers school policies"),
    # ask, irrelevance (single tool)
    ASK("ask1", "irrelevance", [paint], "how much paint do i need for two coats on my bedroom walls",
        "wall_area_m2", ["area", "square met", "m2", "m²", "how big", "size"]),
    ASK("ask2", "irrelevance", [tipsplit], "split our dinner bill four ways with a 20% tip",
        "bill_total", ["total", "bill amount", "how much was", "amount"]),
    ASK("ask3", "irrelevance", [seeds], "how many lettuce plants fit in my 2 meter long raised bed at 25 cm spacing",
        "bed_width_m", ["width", "wide"]),
    # ask, live_irrelevance (several tools, casual)
    ASK("ask4", "live_irrelevance", [fs_list, fs_usage], "show me whats in the folder", "path", ["path", "folder", "directory"]),
    ASK("ask5", "live_irrelevance", [fl_status, ht_search], "is my flight on time today?", "flight_number", ["flight number", "number"]),
    ASK("ask6", "live_irrelevance", [groom, petfood], "book a bath for Miso", "date", ["date", "day", "when"]),
    ASK("ask7", "live_irrelevance", [bk_transfer, bk_balance], "send 200 to my savings", "source_account", ["from", "which account", "source"]),
    ASK("ask8", "live_irrelevance", [ride_req, ride_fare], "get me a ride to the airport", "pickup", ["pick", "where are you", "location", "address"]),
    ASK("ask9", "live_irrelevance", [hvac, lamps], "set it to 21 degrees", "zone", ["zone", "room", "which", "where"]),
    ASK("ask10", "live_irrelevance", [lib_hold, lib_due], "put a hold on Piranesi for me", "card_number", ["card"]),
    ASK("ask11", "live_irrelevance", [rest_book, rest_menu], "book a table at Osteria Lume for 4 people on 2027-03-19", "time",
        ["time", "when", "hour"]),
    ASK("ask12", "live_irrelevance", [pkg_track, pkg_redirect], "where is my ups package", "tracking_number", ["tracking"]),
    ASK("ask13", "live_irrelevance", [gym_book, gym_cancel], "cancel my spin class booking", "booking_id",
        ["booking", "reference", "id", "confirmation"]),
]
