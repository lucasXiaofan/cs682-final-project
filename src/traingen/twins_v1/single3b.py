"""Single-turn twins, batch 3b (2026-11-30): type_slip parents. A boolean must be the Python literal True / False (an explicit
False where the user says 'no smoking' or 'public'), a number list holds floats, and several parallel calls each carry their own
boolean. Same tool counts and schema styles as the parents; new domains, names and values."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."
CS = "in the format of 'City, State', such as 'Berkeley, CA' or 'Austin, TX'"
CC = "in the format of 'City, State' for the United States or 'City, Country' elsewhere, such as 'Denver, CO' or 'Oslo, Norway'"
DC = "dontcare"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- live_multiple_165-65-1: 'both open and closed' = include_closed True; integer id; 4 tools
ord_list = F("get_customer_orders", "Retrieve the list of orders placed by a customer, including open and closed orders when requested." + PY,
             customer_id=P("integer", "The unique identifier of the customer whose orders are to be listed."),
             include_closed=P("boolean", "A flag to determine whether to include closed orders in the list. By default only open orders are returned.", default=False),
             sort_order=P("string", "The order in which the list is sorted. It can be sorted by order date or by order total.",
                          enum=["order_date", "total"], default="order_date"))
ord_cancel = F("cancel_customer_order", "Cancel a single open order of a customer by its order number." + PY,
               order_number=P("integer", "The number of the order to cancel."), reason=P("string", "The reason for the cancellation.", default="not given"))
cust_find = F("find_customer_by_email", "Look up a customer record by e-mail address." + PY,
              email=P("string", "The e-mail address of the customer."))
cust_notes = F("add_customer_note", "Attach a short internal note to a customer record." + PY,
               customer_id=P("integer", "The unique identifier of the customer."), note=P("string", "The text of the note."))

# ---- live_multiple_223-97-0: include hidden = True and a sort enum word; 3 tools
log_list = F("list_log_files", "List the log files within the specified directory path, optionally including compressed archives." + PY,
             dir_path=P("string", "The file system path to the directory whose log files are to be listed."),
             include_compressed=P("boolean", "A flag to determine whether compressed archives (.gz) should be included in the list.", default=False),
             sort_order=P("string", "The order in which the log files are listed. Newest first or oldest first.", enum=["newest", "oldest"], default="oldest"))
log_read = F("read_log_file", "Read the last lines of one log file." + PY,
             file_path=P("string", "The path of the log file."), lines=P("integer", "Number of lines to read from the end.", default=50))
log_purge = F("purge_log_file", "Delete one log file permanently." + PY, file_path=P("string", "The path of the log file to delete."))

# ---- live_multiple_285-129-0: a 'who accepts insurance' request is insurance_accepted True (literal); city + state; 3 tools
care_find = F("Care_4_FindSpecialist", "Discover a dental specialist based on the user's specific needs and location." + PY,
              city=P("string", f"The city where the user is looking for a specialist, {CS}."),
              specialty=P("string", "The specialization of the dentist the user is seeking.", enum=["Orthodontist", "Periodontist", "Endodontist"]),
              insurance_accepted=P("boolean", "Indicates whether the dentist should accept insurance, true or false.", default=True))
care_book = F("Care_4_BookVisit", "Book a visit with a dental specialist at a given date and time." + PY,
              specialist_name=P("string", "The name of the specialist."), visit_date=P("string", "The date of the visit, in the format 'YYYY-MM-DD'."),
              visit_time=P("string", "The time of the visit, in the format 'HH:MM'."))
care_cancel = F("Care_4_CancelVisit", "Cancel a booked visit by its confirmation code." + PY,
                confirmation_code=P("string", "The confirmation code of the visit."))

# ---- live_multiple_539-152-1: two booleans (parking, kitchenette) among ints and an enum; 4 tools
off_find = F("Offices_2_FindOfficeByArea", "Search for an office to rent or buy in a specified city, filtering by number of rooms and "
             "amenities such as parking and a kitchenette." + PY,
             area=P("string", f"The city where the office is located, {CS}."),
             intent=P("string", "The intent of the search, whether the user is looking to rent or to buy.", enum=["rent", "buy"]),
             number_of_rooms=P("integer", "The number of rooms required in the office."),
             has_parking=P("boolean", "Indicates if the office must come with parking.", default=False),
             has_kitchenette=P("boolean", "Indicates if the office must come with a kitchenette.", default=False))
off_visit = F("Offices_2_ScheduleVisit", "Schedule a visit to an office on a given date." + PY,
              office_name=P("string", "The name of the office building."), visit_date=P("string", "The date of the visit, in the format 'YYYY-MM-DD'."))
mover_find = F("Movers_1_FindMover", "Find a moving company in a city by the size of the load." + PY,
               city=P("string", f"The city of the move, {CS}."), size=P("string", "Size of the load.", enum=["small", "medium", "large"]))
mover_book = F("Movers_1_BookMover", "Book a moving company on a given date." + PY,
               company_name=P("string", "The name of the company."), move_date=P("string", "The date of the move, in the format 'YYYY-MM-DD'."))

# ---- live_multiple_594-158-0: 'non-smoking' is smoking_allowed False, written out; the foreign city as 'City, Country'; 2 tools
gh_book = F("Guesthouses_4_ReserveGuesthouse", "Reserve rooms at a selected guesthouse for given dates." + PY,
            guesthouse_name=P("string", "The name of the guesthouse."), arrival_date=P("string", "The arrival date, in the format 'YYYY-MM-DD'."),
            nights=P("integer", "The length of the stay, in number of nights."),
            town=P("string", f"The location of the guesthouse, {CC}."),
            rooms=P("string", "The number of rooms to reserve.", enum=["1", "2", "3", DC], default=DC))
gh_find = F("Guesthouses_4_SearchGuesthouse", "Search for guesthouses based on specified criteria in a desired location." + PY,
            location=P("string", f"The city or town where the guesthouse is located, {CC}."),
            star_rating=P("string", "The star rating of the guesthouse (1 to 5 stars). Select 'dontcare' if there is no preference.",
                          enum=["1", "2", "3", "4", "5", DC], default=DC),
            smoking_allowed=P("boolean", "Indicates whether smoking is allowed in the guesthouse. Select 'true' for smoking rooms.", default=False),
            room_count=P("string", "How many rooms are wanted. Can be a positive integer or 'dontcare'.", enum=["1", "2", "3", DC], default=DC))

# ---- live_multiple_74-34-0: a help topic enum, an empty optional subtopic and include_examples True; 3 tools
help_tool = F("nimbus_help", "Provides detailed help, assistance or guidance on a specific topic within the Nimbus cloud console." + PY,
              topic=P("string", "The topic for which help is requested. Examples include 'billing', 'storage', 'networking'.",
                      enum=["billing", "storage", "networking", "access_control", "support"]),
              area=P("string", "An optional sub-area for more granular help within the main topic.", default=""),
              with_examples=P("boolean", "A flag to indicate whether to include practical examples in the help content.", default=False))
nimbus_status = F("nimbus_service_status", "Retrieve the current status of a Nimbus service." + PY,
                  service=P("string", "The name of the service."))
nimbus_quota = F("nimbus_get_quota", "Retrieve the resource quota of a project in the Nimbus console." + PY,
                 project_id=P("string", "The id of the project."))

# ---- live_multiple_767-171-0: 'a groomer that takes cats and dogs alike' = a boolean True; 'raleigh' lower case -> 'Raleigh, NC'; 4 tools
groom_find = F("Pets_1_FindGroomer", "Search for a pet groomer within a specified city, with the option to filter by whether the groomer "
               "treats every kind of pet." + PY,
               city=P("string", f"The city where the search for a groomer is targeted, {CS}."),
               treats_all_species=P("boolean", "Indicates if the groomer should treat all species. A value of 'true' limits the results "
                                               "to groomers who take dogs, cats and small animals alike.", default=False))
groom_book = F("Pets_1_BookGroomer", "Book an appointment with a pet groomer at a date and time." + PY,
               groomer_name=P("string", "The name of the groomer."), appointment_date=P("string", "The date, in the format 'YYYY-MM-DD'."),
               appointment_time=P("string", "The time, in the format 'HH:MM'."))
vet_find = F("Pets_1_FindVet", "Search for a veterinarian within a specified city." + PY,
             city=P("string", f"The city of the search, {CS}."))
vet_book = F("Pets_1_BookVet", "Book an appointment with a veterinarian at a date and time." + PY,
             vet_name=P("string", "The name of the veterinarian."), appointment_date=P("string", "The date, in the format 'YYYY-MM-DD'."),
             appointment_time=P("string", "The time, in the format 'HH:MM'."))

# ---- live_multiple_890-185-0: 'public' means the hidden flag is False; amount as a float; 4 tools
tab_req = F("Tab_1_RequestMoney", "Initiates a request for money from a specified person for a certain amount. It also allows the "
            "user to choose whether the request is hidden from the shared feed." + PY,
            payer=P("string", "The name or identifier of the person who is asked to pay."),
            amount=P("float", "The monetary value to be requested, specified in dollars."),
            hide_from_feed=P("boolean", "Indicates if the request should be hidden from the shared feed.", default=False))
tab_send = F("Tab_1_SendMoney", "Send money to a person from a chosen source." + PY,
             source=P("string", "The source of the money.", enum=["balance", "debit card", "credit card"]),
             amount=P("float", "The amount of money to send, in dollars."), payee=P("string", "The name of the person receiving the money."),
             hide_from_feed=P("boolean", "Whether the transfer is hidden from the shared feed.", default=False))
tab_hist = F("Tab_1_ListHistory", "List the latest entries of the tab history." + PY, count=P("integer", "Number of entries.", default=10))
tab_bal = F("Tab_1_GetBalance", "Get the current balance of the tab account." + PY)

# ---- live_simple_116-72-0: the numbers list holds floats, three of them
prod = F("multiply_numbers", "Calculates the product of all the numbers provided in the list." + PY,
         numbers_list=P("array", "A list of floating-point numbers to be multiplied.", items="float"))

# ---- live_simple_248-130-0: two booleans True and an id kept as a string
tix = F("helpdesk_api.HelpdeskApi.retrieve_tickets", "Retrieve the list of tickets assigned to a specified queue, with options to "
        "exclude closed tickets and to return only urgent ones." + PY,
        queue_id=P("string", "The id of the queue for which to retrieve the tickets."),
        excludeClosed=P("boolean", "If set to true, closed tickets will be excluded from the response.", default=False),
        onlyUrgent=P("boolean", "If set to true, only urgent tickets will be returned.", default=False))

# ---- parallel_162: each parallel call carries its own boolean: decimal = False, 'as a ratio' = True
odds = F("event_odds.compute", "Calculates the odds of an event from the favourable and the possible outcomes." + PY,
         favorable=P("integer", "The number of favourable outcomes."), possible=P("integer", "The total number of possible outcomes."),
         as_fraction=P("boolean", "When true, formats the result as a fraction instead of a decimal."))

# ---- parallel_5: calls grouped per service; a boolean sort flag in every call; lists keep the request's order
albums = F("music_services.albums_list_and_ratings", "Get a list of albums and their ratings on specific streaming services." + PY,
           streaming_service=P("string", "Name of the streaming service. E.g., Spotify, Tidal, etc."),
           album_list=P("array", "List of album names to search for on the platform.", items="string"),
           sort_by_rating=P("boolean", "If set to true, returns the list sorted by ratings. Defaults to false."))

TASKS = [
    tw(A("st112", "live_multiple", [ord_list, ord_cancel, cust_find, cust_notes],
         "show me all orders of the customer with id 4521, both the open ones and the closed ones?",
         [G(ord_list, customer_id=4521, include_closed=True, sort_order=alt("", "order_date"))]),
       "live_multiple_165-65-1", "'both open and closed' sets include_closed to the literal True; the id is an integer"),
    tw(A("st113", "live_multiple", [log_list, log_read, log_purge],
         "list the log files in the '/srv/app/logs' directory, with the compressed archives too and the newest first",
         [G(log_list, dir_path="/srv/app/logs", include_compressed=True, sort_order="newest")]),
       "live_multiple_223-97-0", "'with the compressed archives too' is the literal True; 'newest first' is the enum value 'newest'"),
    tw(A("st114", "live_multiple", [care_find, care_book, care_cancel], "I'm looking for an orthodontist in Tucson who accepts insurance.",
         [G(care_find, city="Tucson, AZ", specialty="Orthodontist", insurance_accepted=alt(True, ""))]),
       "live_multiple_285-129-0", "'who accepts insurance' is the literal True (not 'true'); the city needs its state"),
    tw(A("st115", "live_multiple", [off_find, off_visit, mover_find, mover_book],
         "I'm looking to rent a 3-room office in Austin, and it would be great if it came with parking and a kitchenette.",
         [G(off_find, area="Austin, TX", intent="rent", number_of_rooms=3, has_parking=True, has_kitchenette=True)]),
       "live_multiple_539-152-1", "two amenity booleans, both the literal True; the city needs its state"),
    tw(A("st116", "live_multiple", [gh_book, gh_find],
         "We are travelling to Seville, Spain next spring, so please look up guesthouses in that city. A non-smoking room is a must; "
         "stars and room count are all the same to me.",
         [G(gh_find, location="Seville, Spain", star_rating=alt("", "dontcare"), smoking_allowed=False,
            room_count=alt("", "dontcare"))]),
       "live_multiple_594-158-0", "'non-smoking' is the explicit literal smoking_allowed=False; 'don't mind' leaves the other filters at dontcare"),
    tw(A("st117", "live_multiple", [help_tool, nimbus_status, nimbus_quota],
         "Could you give me guidance on the topic of 'billing' within the Nimbus console, and include practical examples?",
         [G(help_tool, topic="billing", area="", with_examples=True)]),
       "live_multiple_74-34-0", "'include practical examples' is the literal True; the optional subtopic stays empty"),
    tw(A("st118", "live_multiple", [groom_find, groom_book, vet_find, vet_book],
         "Both my dog and my two cats badly need a trim in raleigh. Can you help me find a groomer who takes all of them?",
         [G(groom_find, city="Raleigh, NC", treats_all_species=True)]),
       "live_multiple_767-171-0", "'takes all of them' is the literal True; 'raleigh' is written 'Raleigh, NC'"),
    tw(A("st119", "live_multiple", [tab_req, tab_send, tab_hist, tab_bal], "Send a payment request to Dalia for $28.50? I'd like it to be visible to everyone",
         [G(tab_req, payer="Dalia", amount=28.5, hide_from_feed=alt(False, ""))]),
       "live_multiple_890-185-0", "'visible to everyone' means hide_from_feed is False; the request tool, not the send tool"),
    tw(A("st120", "live_simple", [prod], "What is the product of 12, 7 and 3?",
         [G(prod, numbers_list=[12.0, 7.0, 3.0])]),
       "live_simple_116-72-0", "the numbers are passed as one list of floats: [12.0, 7.0, 3.0]"),
    tw(A("st121", "live_simple", [tix], "What are the open urgent tickets of the QUEUE with ID '47'?",
         [G(tix, queue_id="47", excludeClosed=True, onlyUrgent=True)]),
       "live_simple_248-130-0", "'open' means excludeClosed True and 'urgent' means onlyUrgent True, both literals; the id stays a string"),
    tw(A("st122", "parallel", [odds], "I'm explaining odds to my class with a deck of 52 cards. First, the odds of drawing a king "
         "(4 favourable outcomes out of 52) as a decimal. Then the odds of drawing a heart (13 out of 52), also as a decimal. Finally, "
         "the odds of drawing a red card (26 out of 52) as a fraction.",
         [G(odds, favorable=4, possible=52, as_fraction=False), G(odds, favorable=13, possible=52, as_fraction=False),
          G(odds, favorable=26, possible=52, as_fraction=True)]),
       "parallel_162", "each parallel call carries its own boolean: decimal = False, 'as a fraction' = True"),
    tw(A("st123", "parallel", [albums], "Find the albums and their ratings on Spotify for 'Abbey Road', and on Tidal for 'Revolver' "
         "and 'Rubber Soul', and sort them by rating.",
         [G(albums, streaming_service="Spotify", album_list=["Abbey Road"], sort_by_rating=True),
          G(albums, streaming_service="Tidal", album_list=alt(["Revolver", "Rubber Soul"], ["Rubber Soul", "Revolver"]), sort_by_rating=True)]),
       "parallel_5", "one call per service, the albums of one service in one list, and sort_by_rating the literal True in each"),
]
