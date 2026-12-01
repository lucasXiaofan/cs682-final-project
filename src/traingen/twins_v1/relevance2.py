"""Relevance twins, batch 2 (2026-11-29). Batch 1's near misses were all easy for the base (7 of 8 at base 3/3) because each
tool SAID what it could not do. The train_source parents do not: the one tool is simply adjacent to the request (current
weather for a time question, a high-score tool for a lowest-score question, a standard-deviation tool for a probability), or a
required value is missing from a request that a multi-tool live schema would otherwise fit. These twins copy that: plain BFCL
descriptions with no limitation sentence, the same 1-4 tools, short requests."""
from ..tasks_v2.helpers import F, P

PY = " Note that the provided function is in Python 3 syntax."
CS = "in the format of 'City, State', such as 'Berkeley, CA'"
DC = "dontcare"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


def NM(tid, cat, functions, query, why):
    return {"task_id": tid, "category": cat, "type": "B", "kind": "near_miss", "functions": functions, "query": query, "why_no_tool": why}


def ASK(tid, cat, functions, query, missing, terms):
    return {"task_id": tid, "category": cat, "type": "B", "kind": "ask", "functions": functions, "query": query,
            "missing": missing, "ask_terms": terms}


sun = F("daylight.get_sun_times", "Retrieve today's sunrise and sunset times for a specific location." + PY,
        location=P("string", "The city or place, e.g. 'Oslo'."))
laps = F("race_records.fastest_lap", "Retrieves the fastest lap ever recorded at the specified circuit." + PY,
         circuit=P("string", "Name of the circuit."), series=P("string", "Racing series, e.g. 'Formula 1'.", default="Formula 1"))
markdown = F("computePriceAfterMarkdown", "Calculate the price of an item after a markdown has been applied and then VAT added. "
             "Price should be positive and the rates can be between 0 and 1" + PY,
             price=P("float", "The original price of the item."), markdown_rate=P("float", "The markdown rate, between 0 and 1."),
             vat_rate=P("float", "The VAT rate, between 0 and 1.", default=0.0))
median = F("get_median", "Calculates the median of a list of numbers." + PY,
           numbers=P("array", "The numbers.", items="float"))
court = F("courtroom_records.find_cases", "Search for court cases about a particular subject matter in a given state." + PY,
          state=P("string", "The US state, e.g. 'Ohio'."), topic=P("string", "The subject matter of the cases."),
          year_from=P("integer", "Earliest year of the cases.", default=2000))
siege = F("get_siege_details", "Retrieve the details of a historical siege, such as the forces involved and its outcome." + PY,
          siege_name=P("string", "Name of the siege."), year=P("integer", "Year in which it began."))
top_films = F("film_db.top_rated", "Retrieves the highest-rated films released in a given year." + PY,
              year=P("integer", "Release year."), limit=P("integer", "How many films to return.", default=10))
variance = F("get_variance", "Calculates the variance of a series of numbers." + PY,
             data=P("array", "The numbers.", items="float"), sample=P("boolean", "Sample variance if True.", default=True))
fines = F("traffic_fine_lookup", "Look up the amount due on a traffic ticket in a state by its ticket number." + PY,
          state=P("string", "The US state."), ticket_number=P("string", "The ticket number printed on the citation."))
vertex = F("parabola_vertex", "Find the vertex of the parabola y = ax^2 + bx + c." + PY,
           coef_x2=P("float", "Coefficient of x^2."), coef_x=P("float", "Coefficient of x."), constant=P("float", "Constant term."))
results = F("get_election_results", "Retrieve the national election results of a country for a given year." + PY,
            country=P("string", "Country name."), year=P("integer", "Election year."))
netpay = F("compute_net_pay", "Compute monthly take-home pay from a gross monthly salary after income tax and pension "
           "contributions." + PY,
           gross_monthly=P("float", "Gross monthly salary."), tax_rate=P("float", "Income tax rate, between 0 and 1."),
           pension_rate=P("float", "Pension contribution rate, between 0 and 1.", default=0.05))

salons = [F("Salons_1_BookSlot", "Book a slot at a named salon for a service at a date and time." + PY,
            salon_name=P("string", "Name of the salon."), service_type=P("string", "Service.", enum=["Haircut", "Colour", "Manicure", "Massage"]),
            slot_date=P("string", "Date 'YYYY-MM-DD'."), slot_time=P("string", "Time 'HH:MM'.")),
          F("Salons_1_FindSalon", "Search for salons offering a service in a city, with an optional price range." + PY,
            service_type=P("string", "The service wanted.", enum=["Haircut", "Colour", "Manicure", "Massage"]),
            city=P("string", f"The city of the salon, {CS}."),
            price_band=P("string", "Price range.", enum=["cheap", "moderate", "pricey", DC], default=DC)),
          F("Cabs_3_RequestCab", "Request a cab to a destination with a number of seats and a ride class." + PY,
            drop_off=P("string", "Destination address."), seats=P("integer", "Number of seats.", default=1))]
gigs = [F("Shows_3_FindShows", "Find live shows, such as concerts and theatre plays, in a city on a given date." + PY,
          show_type=P("string", "The kind of show.", enum=["Music", "Theater", "Comedy"]),
          city=P("string", f"The city, {CS} or 'City, Country' outside the US."),
          show_date=P("string", "Date 'YYYY-MM-DD', or 'dontcare'.", default=DC)),
        F("Shows_3_BuyTickets", "Buy tickets for a named show in a city on a date." + PY,
          show_name=P("string", "Name of the show."), seats=P("integer", "Number of tickets."),
          show_date=P("string", "Date 'YYYY-MM-DD'."), city=P("string", "City.")),
        F("Cabs_3_RequestCab", "Request a cab to a destination with a number of seats and a ride class." + PY,
          drop_off=P("string", "Destination address."), seats=P("integer", "Number of seats.", default=1))]
kit = [F("__list_equipment", "Retrieve a list of all lab equipment with its name and location." + PY),
       F("__get_equipment_bookings", "Retrieve the bookings of the given equipment between a start and an end time." + PY,
         equipment=P("array", "Equipment names.", items="string"), start=P("string", "Start 'YYYY-MM-DD HH:MM'."),
         end=P("string", "End 'YYYY-MM-DD HH:MM'.")),
       F("__book_equipment", "Book a piece of lab equipment for a time range and register the users." + PY,
         equipment=P("string", "Equipment name."), start=P("string", "Start 'YYYY-MM-DD HH:MM'."),
         end=P("string", "End 'YYYY-MM-DD HH:MM'."), users=P("array", "User names.", items="string")),
       F("__list_lab_members", "Retrieve the names of all lab members." + PY)]
dining = [F("Dining_2_BookTable", "Make a table reservation at a restaurant, giving its name, city, date, time and party size." + PY,
            restaurant_name=P("string", "Name of the restaurant."), city=P("string", f"City {CS}."),
            booking_date=P("string", "Date 'YYYY-MM-DD'."), booking_time=P("string", "Time 'HH:MM'."),
            party_size=P("integer", "Number of seats.", default=2)),
          F("Dining_2_FindPlaces", "Search for restaurants in a city by cuisine and price range." + PY,
            cuisine=P("string", "Cuisine.", enum=["Italian", "Thai", "Mexican", "Indian", "American"]),
            city=P("string", f"The city, {CS}."), price_band=P("string", "Price range.", enum=["cheap", "moderate", "pricey"], default="moderate")),
          F("Cabs_3_RequestCab", "Request a cab to a destination with a number of seats and a ride class." + PY,
            drop_off=P("string", "Destination address."), seats=P("integer", "Number of seats.", default=1))]

TASKS = [
    tw(NM("rv9", "irrelevance", [sun], "Could you tell me the local clock time in Auckland at the moment?",
          "the tool gives sunrise and sunset times, not the current time"), "irrelevance_103",
       "an adjacent tool (time of day) with no limitation sentence: no call"),
    tw(NM("rv10", "irrelevance", [laps], "What's the slowest lap ever recorded at Monza?",
          "the tool returns the fastest lap only"), "irrelevance_207",
       "the tool answers the opposite extreme (fastest, not slowest): no call"),
    tw(ASK("rv11", "irrelevance", [markdown], "What does a jacket cost after a 30% markdown and 8% VAT?", "price",
           ["price", "original", "how much", "cost"]), "irrelevance_60",
       "the tool fits but the original price is not given: do not invent one"),
    tw(NM("rv12", "irrelevance", [median], "What is the chance of rolling a six with one fair die?",
          "a median tool does not compute a probability"), "irrelevance_66",
       "a statistics tool that does not compute the asked quantity: no call"),
    tw(NM("rv13", "irrelevance", [court], "Tell me about the noise rules for apartments in Ohio.",
          "the tool searches court cases, not regulations"), "irrelevance_99",
       "same place and topic area (law), but cases are not rules: no call"),
    tw(NM("rv14", "irrelevance", [siege], "Who won the 2022 Stanley Cup final?",
          "the tool covers historical sieges, not sports finals"), "irrelevance_133",
       "an event-details tool for a different kind of event: no call"),
    tw(NM("rv15", "irrelevance", [top_films], "Which was the lowest-rated film released in 2019?",
          "the tool returns the highest-rated films only"), "irrelevance_207",
       "the tool ranks the other end: no call"),
    tw(NM("rv16", "irrelevance", [variance], "What's the probability of drawing an ace from a full deck?",
          "a variance tool does not compute a probability"), "irrelevance_66",
       "a statistics tool for another quantity: no call"),
    tw(NM("rv17", "irrelevance", [fines], "What are the speed limits on highways in Oregon?",
          "the tool looks up the fine on a ticket, not speed limits"), "irrelevance_99",
       "same state and topic (traffic), a different question: no call"),
    tw(NM("rv18", "irrelevance", [vertex], "Solve 4x - 9 = 0 for x.",
          "the equation is linear; a parabola-vertex tool does not solve it"), "irrelevance_4",
       "a polynomial tool that does not answer the linear equation (do not call with a zero x^2 coefficient)"),
    tw(NM("rv19", "irrelevance", [results], "Which team won the 2018 World Cup final?",
          "the tool gives election results, not sports results"), "irrelevance_133",
       "'results' of a different kind: no call"),
    tw(ASK("rv20", "irrelevance", [netpay], "How much will I take home each month after 22% tax?", "gross_monthly",
           ["salary", "gross", "how much", "earn"]), "irrelevance_60",
       "the tool fits but the salary is not given: ask, do not invent one"),
    tw(ASK("rv21", "live_irrelevance", salons, "I want to get something done at a mid-priced salon in Fresno.", "service_type",
           ["service", "haircut", "what kind", "which"]), "live_irrelevance_589-184-0",
       "three live tools; the search fits but the required service is not given"),
    tw(ASK("rv22", "live_irrelevance", gigs, "Anything entertaining I could go to in Glasgow this weekend?", "show_type",
           ["music", "theater", "comedy", "kind", "type"]), "live_irrelevance_596-191-0",
       "three live tools; the show type is required and not given"),
    tw(NM("rv23", "live_irrelevance", kit, "consultar",
          "a one-word request names no action or object to act on"), "live_irrelevance_765-274-1",
       "four lab tools and a one-word request: no call"),
    tw(ASK("rv24", "live_irrelevance", dining, "Book me a table somewhere nice tomorrow evening.", "city",
           ["city", "where", "which restaurant", "location"]), "live_irrelevance_589-184-0",
       "the booking tool fits but the restaurant and city are missing: ask"),
]
