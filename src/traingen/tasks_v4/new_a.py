"""v4 contrastive siblings (Claude Code): the same tools as a near-miss abstain task in new_b.py, with a request they DO answer,
so the model learns where the tool's boundary is instead of the topic (contrast sets, Gardner et al. 2020)."""
from ..tasks_v2.helpers import A, G, alt
from .new_lib import *  # noqa: F403

TASKS = [
    A("sib1", "simple_python", [kraut], "How much salt do I need for 3.2 kg of cabbage at 2.5 percent?",
      [G(kraut, cabbage_kg=3.2, salt_pct=2.5)]),
    A("sib2", "simple_python", [rope], "What's the breaking load of a 12 mm polyester rope?",
      [G(rope, diameter_mm=12.0, fiber="polyester")]),
    A("sib3", "live_multiple", [bike_dock, bike_start, wx_hourly], "unlock an electric bike at the Harbor Square dock",
      [G(bike_start, station=alt("Harbor Square", "Harbor Square dock"), bike_type="electric")]),
    A("sib4", "live_multiple", [mus_tix, mus_hours, garage], "get 2 adult tickets for the Fenwick Art Museum on 2027-03-20",
      [G(mus_tix, museum="Fenwick Art Museum", date="2027-03-20", adults=2)]),
    A("sib5", "live_multiple", [rx_status, rx_move, rx_hours], "move prescription RX-55120 to the Elm Street store",
      [G(rx_move, rx_number="RX-55120", to_store=alt("Elm Street", "Elm Street store"))]),
    A("sib6", "live_multiple", [k_timer, k_scale, k_list], "scale my lentil soup recipe to 6 servings",
      [G(k_scale, recipe_name=alt("lentil soup", "Lentil soup", "lentil soup recipe"), servings=6)]),
    A("sib7", "live_multiple", [cs_reserve, cs_end, fuel_near], "reserve a carshare van for 2027-03-21 09:00, 3 hours",
      [G(cs_reserve, vehicle_type="van", start="2027-03-21 09:00", hours=3)]),
    A("sib8", "live_multiple", [sch_lunch, sch_absent, bus_eta], "report Arlo absent on 2027-03-22, he has a fever",
      [G(sch_absent, student_name="Arlo", date="2027-03-22", reason=alt("fever", "he has a fever", "has a fever", "Fever"))]),
]
