"""Relevance twins, batch 3b (2026-11-30): mostly ASK (fitting tool, a required value missing) plus plain near misses."""
from ..tasks_v2.helpers import F, P
from .relevance2 import PY, CS, DC, tw, NM, ASK

stay = F("lodging_lookup.find", "Search for guesthouses by place and a list of amenities." + PY,
         place=P("string", "The city and state, e.g. Asheville, NC."),
         amenity_list=P("array", "Amenities wanted.", items="string", default=[]))
organelle = F("bio_ref.organelle_role", "Describe the role of a named organelle in a cell." + PY,
              organelle=P("string", "Name of the organelle, e.g. 'ribosome'."), depth=P("string", "Detail.", enum=["short", "long"], default="short"))
doc_search = F("docstore.search", "Search a named document collection for entries that match a phrase." + PY,
               phrase=P("string", "The phrase to look for."), collection=P("string", "Name of the collection."))
post = F("send_get", "Issue a GET request to the given address and return what the server sends back." + PY,
         address=P("string", "The full address, e.g. 'https://svc.example.org/check'."),
         tags=P("array", "Optional tags to send along.", items="string", default=[]))
post2 = F("webhook_ping", "Ping an HTTPS address and report the status code it returns." + PY,
          address=P("string", "The HTTPS address to ping."), timeout_s=P("integer", "Seconds to wait.", default=10))
meet = [F("search_meetings", "Search the schedule by words in the meeting subject and return meeting ids." + PY,
          subject_words=P("string", "Words from the subject.")),
        F("reschedule_meeting", "Change the start time of a meeting." + PY,
          meeting_id=P("string", "The unique id of the meeting."), start_at=P("string", "New start 'YYYY-MM-DD HH:MM'."))]
bus = [F("show_stop_picker", "Display a picker of bus stops to the rider." + PY,
         prompt=P("string", "Prompt text."), stops=P("array", "Stops offered.", items="string")),
       F("find_buses", "Find buses between two stops at a given date." + PY,
         from_stop=P("string", "Boarding stop."), to_stop=P("string", "Alighting stop."), ride_date=P("string", "Date 'YYYY-MM-DD'."))]
infra = [F("noop", "A placeholder that does nothing." + PY),
         F("register_node", "Register a compute node with a nickname and its hostname." + PY,
           nickname=P("string", "Nickname for the node."), hostname=P("string", "Hostname of the node.")),
         F("list_nodes", "List the registered compute nodes." + PY,
           tier=P("string", "Filter by tier.", enum=["gpu", "cpu", DC], default=DC))]
fun = [F("Gigs_2_Search", "Find concerts, plays and comedy nights in a city on a date." + PY,
         genre=P("string", "Kind of show.", enum=["Music", "Theater", "Comedy"]),
         town=P("string", f"The city, {CS}."), when=P("string", "Date 'YYYY-MM-DD', or 'dontcare'.", default=DC)),
       F("Gigs_2_Reserve", "Reserve seats for a show." + PY,
         show=P("string", "Show name."), seats=P("integer", "Seats."), town=P("string", "City."))]
rent = [F("Rentals_4_Search", "Search rental homes in a city by bedrooms and price." + PY,
          town=P("string", f"The city, {CS}."), beds=P("integer", "Number of bedrooms."),
          max_rent=P("integer", "Maximum monthly rent.", default=0)),
        F("Rentals_4_Visit", "Schedule a visit to a rental home." + PY,
          address=P("string", "Address of the home."), visit_date=P("string", "Date 'YYYY-MM-DD'."))]
tide = F("tide_chart.height", "Return the predicted tide height at a harbour for a date." + PY,
         harbour=P("string", "Harbour name."), on_date=P("string", "Date 'YYYY-MM-DD'."))
tip = F("calc_tip_split", "Split a restaurant bill and a tip among diners." + PY,
        bill=P("float", "Bill total before tip."), tip_rate=P("float", "Tip rate, between 0 and 1."), diners=P("integer", "Number of diners."))
bmi = F("body_metrics.bmi", "Calculate body mass index from weight in kilograms and height in metres." + PY,
        weight_kg=P("float", "Weight in kilograms."), height_m=P("float", "Height in metres."))
capital = F("country_facts.get_capital", "Return the capital city of a named country." + PY,
            country=P("string", "Country name."))
mines = F("mining_stats.annual_output", "Return the annual output of a named mine for a year." + PY,
          mine=P("string", "Mine name."), year=P("integer", "Year."))
ids = [F("__list_projects", "Retrieve the names of all projects in the workspace." + PY),
       F("__project_tasks", "Retrieve the open tasks of the named projects within a date range." + PY,
         projects=P("array", "Project names.", items="string"), from_date=P("string", "Start 'YYYY-MM-DD'."),
         to_date=P("string", "End 'YYYY-MM-DD'."))]

TASKS = [
    tw(ASK("rv112", "irrelevance", [stay], "I'd love a guesthouse with a hot tub and a vegan breakfast.", "place",
           ["where", "city", "location", "which"]), "irrelevance_232",
       "the search fits but the required place is missing: ask"),
    tw(NM("rv113", "irrelevance", [organelle], "How many ribosomes are in a typical liver cell?",
          "the tool describes an organelle's role, not counts"), "irrelevance_29",
       "adjacent biology tool, a counting question it does not answer: no call"),
    tw(ASK("rv114", "live_irrelevance", [doc_search], "Search for mentions of the Kepler mission.", "collection",
           ["collection", "which", "where", "source"]), "live_irrelevance_406-88-0",
       "the phrase is given, the required collection is not"),
    tw(ASK("rv115", "live_irrelevance", [post], "Send a GET for me and see which of these tags come back: beta, stable, nightly.", "address",
           ["url", "address", "endpoint", "which"]), "live_irrelevance_428-103-0",
       "an HTTP tool fits but the address is never given"),
    tw(ASK("rv116", "live_irrelevance", [post2], "Can you ping our payments service and tell me the status code?", "address",
           ["url", "address", "endpoint", "which"]), "live_irrelevance_430-105-0",
       "a ping tool fits but the address is not given"),
    tw(ASK("rv117", "live_irrelevance", meet, "Find my next budget review and move it to Friday the 12th at 2pm.", "meeting_id",
           ["meeting", "id", "which", "review"]), "live_irrelevance_520-157-1",
       "a subject search cannot name the meeting uniquely: do not invent an id"),
    tw(NM("rv118", "irrelevance", [tide], "What is the water temperature at Pier 9 right now?",
          "the tool predicts tide height, not water temperature"), "irrelevance_103",
       "same place and domain, different quantity: no call"),
    tw(ASK("rv119", "live_irrelevance", bus, "Hello, I'd like help catching a bus.", "from_stop",
           ["from", "stop", "where", "board", "depart"]), "live_irrelevance_248-49-0",
       "a picker and a search tool; the search needs both stops and a date, none given"),
    tw(ASK("rv120", "live_irrelevance", infra, "I want to add a new node to the cluster.", "hostname",
           ["hostname", "host", "address", "name"]), "live_irrelevance_254-53-2",
       "the registration tool fits but the required hostname and nickname are missing"),
    tw(ASK("rv121", "live_irrelevance", fun, "Get me something to see in Bristol, England.", "genre",
           ["music", "theater", "comedy", "kind", "type"]), "live_irrelevance_596-191-0",
       "two live tools; the genre is required and not given"),
    tw(NM("rv122", "live_irrelevance", ids, "mostrar",
          "a one-word request names no project or date to act on"), "live_irrelevance_765-274-1",
       "two workspace tools and a one-word request: no call"),
    tw(NM("rv123", "irrelevance", [mines], "Who owns the largest copper mine in Chile?",
          "the tool reports a mine's output, not ownership"), "irrelevance_133",
       "an adjacent tool for the same subject: no call"),
]
