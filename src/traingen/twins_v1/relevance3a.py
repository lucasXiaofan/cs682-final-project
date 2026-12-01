"""Relevance twins, batch 3a (2026-11-30): mostly ASK (fitting tool, a required value missing) plus plain near misses."""
from ..tasks_v2.helpers import F, P
from .relevance2 import PY, CS, DC, tw, NM, ASK

spa = F("retreat_finder.search", "Search for wellness retreats by place and included features." + PY,
        place=P("string", "The city and state, e.g. Sedona, AZ."),
        perks=P("array", "Features wanted.", items="string", default=[]))
plants = F("garden_guide.get_plant_care", "Get watering and light guidance for a named houseplant." + PY,
           plant=P("string", "Common name of the plant, e.g. 'fern'."), detail=P("string", "Level of detail.", enum=["basic", "full"], default="basic"))
plant_count = F("garden_guide.count_species", "Count how many species of a plant family are recorded in a region." + PY,
                family=P("string", "Plant family name."), region=P("string", "Region name."))
lookup = F("archive_search.query", "Run a text query against a named archive and return the matching entries." + PY,
           query_string=P("string", "The text to search for."), archive=P("string", "Name of the archive to search."))
fetch = F("http_probe.get", "Send an HTTP GET request to a URL and return the response, optionally tagging each label." + PY,
          url=P("string", "The full URL to request, e.g. 'https://api.example.com/v1/items'."),
          labels=P("array", "Labels to attach to the request.", items="string", default=[]))
fetch2 = F("fetch_json", "Request a JSON document from the given endpoint and return it." + PY,
           endpoint=P("string", "The full endpoint URL."), fields=P("array", "Top-level fields to keep.", items="string", default=[]))
cal = [F("find_event", "Search the calendar by words in an event title and return matching event ids." + PY,
         title_words=P("string", "Words from the event title.")),
       F("move_event", "Move a calendar event to a new date and time." + PY,
         event_id=P("string", "The unique id of the event."), new_start=P("string", "New start 'YYYY-MM-DD HH:MM'."))]
travel = [F("render_city_picker", "Show a single-select picker of cities to the traveller." + PY,
            title=P("string", "Title of the picker."), choices=P("array", "Cities offered.", items="string")),
          F("search_trains", "Search trains between two cities on a date." + PY,
            origin=P("string", "Departure city."), destination=P("string", "Arrival city."), travel_date=P("string", "Date 'YYYY-MM-DD'."))]
hooks = [F("default_action", "A placeholder that performs no operation." + PY),
         F("add_webhook", "Register a webhook that posts alerts to a URL under a short label." + PY,
           label=P("string", "Short label for the webhook."), target_url=P("string", "URL that receives the alerts.")),
         F("list_webhooks", "List the registered webhooks." + PY,
           kind=P("string", "Filter by kind.", enum=["alerts", "builds", DC], default=DC))]
gigs = [F("Events_5_FindEvents", "Find concerts, plays and sports fixtures in a city on a given date." + PY,
          kind=P("string", "Kind of event.", enum=["Music", "Theater", "Sports"]),
          town=P("string", f"The city, {CS}."), day=P("string", "Date 'YYYY-MM-DD', or 'dontcare'.", default=DC)),
        F("Events_5_BuyPasses", "Buy passes for an event." + PY,
          event_name=P("string", "Name of the event."), count=P("integer", "Number of passes."), city=P("string", "City."))]
ticker = F("stock_quote.latest", "Return the latest traded price of a listed company by its ticker symbol." + PY,
           ticker=P("string", "The ticker symbol."))
bakery = F("bakery_menu.list_items", "List the baked goods currently sold by a named bakery." + PY,
           bakery_name=P("string", "Name of the bakery."))
users = [F("__list_accounts", "Retrieve the usernames of every account in the system." + PY,
           include_disabled=P("boolean", "Include disabled accounts.", default=False)),
         F("__room_status", "Retrieve the occupancy of the named rooms between a start and end time." + PY,
           rooms=P("array", "Room names.", items="string"), start=P("string", "Start 'YYYY-MM-DD HH:MM'."),
           end=P("string", "End 'YYYY-MM-DD HH:MM'."))]
league = F("get_season_champion", "Retrieve the champion of a past season of a named sports league." + PY,
           league=P("string", "League name."), season=P("integer", "Season year."))

TASKS = [
    tw(ASK("rv100", "irrelevance", [spa], "Can you find a retreat with sauna access and plant-based meals?", "place",
           ["where", "city", "location", "which"]), "irrelevance_232",
       "the search tool fits but the required location is missing: ask"),
    tw(NM("rv101", "irrelevance", [plants], "How many chloroplasts does one fern cell hold?",
          "the tool gives plant care advice, not cell counts"), "irrelevance_29",
       "adjacent biology tool, a counting question it does not answer: no call"),
    tw(ASK("rv102", "live_irrelevance", [lookup], "Look up what we have on the Hanseatic League.", "archive",
           ["archive", "which", "where", "database"]), "live_irrelevance_406-88-0",
       "the query is clear but the required archive name is not given"),
    tw(ASK("rv103", "live_irrelevance", [fetch], "Please hit the status endpoint and check whether the labels 'ok' and 'degraded' show up.", "url",
           ["url", "address", "endpoint", "which"]), "live_irrelevance_428-103-0",
       "an HTTP tool fits but the URL is never given"),
    tw(ASK("rv104", "live_irrelevance", [fetch2], "Could you pull the JSON from our inventory API and keep only the stock and price fields?", "endpoint",
           ["url", "endpoint", "address", "which"]), "live_irrelevance_430-105-0",
       "optional fields are given, the required endpoint is not"),
    tw(ASK("rv105", "live_irrelevance", cal, "Find my next orthodontist visit and push it to December 3 at 9am.", "event_id",
           ["event", "id", "which", "appointment"]), "live_irrelevance_520-157-1",
       "a find tool exists but a title search cannot name the event: do not invent an id"),
    tw(NM("rv106", "irrelevance", [ticker], "What time does the stock market open in Frankfurt?",
          "the tool quotes a share price, not trading hours"), "irrelevance_103",
       "an adjacent finance tool, a different fact: no call"),
    tw(ASK("rv107", "live_irrelevance", travel, "Hi, can you help me take the train somewhere?", "origin",
           ["from", "origin", "where", "depart", "city"]), "live_irrelevance_248-49-0",
       "a picker and a search tool; the search needs origin, destination and date, none given"),
    tw(ASK("rv108", "live_irrelevance", hooks, "I need a webhook for our deploy alerts.", "target_url",
           ["url", "address", "endpoint", "where"]), "live_irrelevance_254-53-2",
       "the registration tool fits but the required URL is missing"),
    tw(ASK("rv109", "live_irrelevance", gigs, "Find me something to do in Leeds, England.", "kind",
           ["music", "theater", "sports", "kind", "type"]), "live_irrelevance_596-191-0",
       "two live tools; the event type is required and not given"),
    tw(NM("rv110", "live_irrelevance", users, "revisar",
          "a one-word request names no account or room to act on"), "live_irrelevance_765-274-1",
       "two admin tools and a one-word request: no call"),
    tw(NM("rv111", "irrelevance", [league], "Who is the favourite to win next year's Bundesliga?",
          "the tool reports past champions, not predictions"), "irrelevance_133",
       "an adjacent sports tool: past versus future"),
]
