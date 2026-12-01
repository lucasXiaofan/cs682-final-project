"""Single-turn twins, batch 4e (2026-11-30): type_slip parents. An id said as a number stays a string, an amenity wish is the
literal True (a refusal the literal False), a count said in words is an integer, an amount is a float, and a 'private' wish is a
boolean flag. Same tool counts and schema styles as the parents; new domains, names and values."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."
CS = "in the format of 'City, State', such as 'Berkeley, CA' or 'Austin, TX'"
CC = "in the format of 'City, State' for the United States or 'City, Country' elsewhere, such as 'Denver, CO' or 'Oslo, Norway'"
DC = "dontcare"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- live_multiple_1027-255-1: the owner id is said as a number but is a string; the revoked/disabled flag stays default; 3 tools
vl_links = F("FileVaultApi.get_shared_links", "Retrieve the list of shared download links created from a user's file vault." + PY,
             owner_id=P("string", "The unique identifier of the owner whose shared links are to be retrieved."),
             include_disabled=P("boolean", "A flag to determine whether to include disabled links in the list.", default=False))
vl_keys = F("vault_api.VaultApi.list_access_keys", "Retrieve the list of access keys of the vault." + PY,
            include_stale=P("boolean", "Whether to include stale keys in the response.", default=False),
            page_number=P("integer", "The page number of the key list to retrieve, starting from 1.", default=1),
            per_page=P("integer", "The number of keys to retrieve per page. Maximum is 100.", default=20))
vl_new = F("vault_api.VaultApi.create_access_key", "Generate a new access key to authorize later uploads to the vault." + PY,
           username=P("string", "The username of the account for which the key is to be created."),
           password=P("string", "The password of the account."),
           key_label=P("string", "A descriptive label for the key being created.", default="default_key"),
           valid_until=P("string", "The expiration date of the key in the format 'YYYY-MM-DD'. If not provided, the key is valid for one year.", default=""),
           scope=P("string", "The level of access the key provides.", enum=["upload", "download", "manage"], default="upload"))

# ---- Homes_2 parents 540/542/544/548/549: same four-tool shape (two unrelated tools, a finder with an integer pair and two booleans, a visit)
cab_a = F("Ferry_1_GetSchedule", "Retrieves the ferry sailings that the user has saved in the system." + PY,
          user_id=P("string", "The unique identifier of the user whose sailings are to be retrieved."),
          include_cancelled=P("boolean", "A flag indicating whether cancelled sailings should be included in the response.", default=False),
          route_type=P("string", "The type of route to retrieve, such as 'island', 'river' or 'coastal'.", enum=["island", "river", "coastal"], default="island"))
cab_b = F("Ferry_1_AddReminder", "This function sets a new reminder for a sailing with a specified time and an optional custom name." + PY,
          reminder_time=P("string", "The time to set for the reminder in 24-hour format 'HH:MM'."),
          reminder_name=P("string", "The name to assign to the reminder. Helps identify reminders easily.", default="New reminder"))
cab_find = F("Cabins_3_FindCabin", "Search for a cabin to rent or buy in a specified city, filtering by number of bedrooms, number of "
             "bathrooms, fireplace availability, and a private pier." + PY,
             area=P("string", f"The city where the cabin is located, {CS}."),
             intent=P("string", "The intent of the search, whether the user is looking to rent or to buy.", enum=["rent", "buy"]),
             number_of_beds=P("integer", "The number of bedrooms required in the cabin."),
             number_of_baths=P("integer", "The number of bathrooms required in the cabin."),
             has_fireplace=P("boolean", "Indicates if the cabin must come with a fireplace.", default=False),
             has_pier=P("boolean", "Indicates if the cabin must come with a private pier.", default=False))
cab_visit = F("Cabins_3_ScheduleVisit", "Schedules a visit to a cabin on a given date." + PY,
              listing_name=P("string", "The name of the cabin or the lodge it belongs to."),
              viewing_date=P("string", "The date of the visit, in the format 'YYYY-MM-DD'."))

stu_a = F("Notes_1_GetNotes", "Retrieves a list of notes that the user has saved in the system." + PY,
          user_id=P("string", "The unique identifier of the user whose notes are to be retrieved."),
          include_archived=P("boolean", "A flag indicating whether archived notes should be included in the response.", default=False),
          note_type=P("string", "The type of notes to retrieve, such as 'idea', 'todo' or 'quote'.", enum=["idea", "todo", "quote"], default="idea"))
stu_b = F("Notes_1_AddNote", "This function saves a new note with a specified text and an optional title." + PY,
          note_text=P("string", "The text of the note to save."),
          note_title=P("string", "The title to assign to the note. Helps identify notes easily.", default="New note"))
stu_find = F("Studios_2_FindStudio", "Search for an art studio to rent or buy in a specified city, filtering by number of rooms, number of "
             "skylights, kiln availability, and a darkroom." + PY,
             area=P("string", f"The city where the studio is located, {CS}."),
             intent=P("string", "The intent of the search, whether the user is looking to rent or to buy.", enum=["rent", "buy"]),
             number_of_rooms=P("integer", "The number of rooms required in the studio."),
             number_of_skylights=P("integer", "The number of skylights required in the studio."),
             has_kiln=P("boolean", "Indicates if the studio must come with a kiln.", default=False),
             has_darkroom=P("boolean", "Indicates if the studio must come with a photo darkroom.", default=False))
stu_visit = F("Studios_2_ScheduleVisit", "Schedules a visit to an art studio on a given date." + PY,
              listing_name=P("string", "The name of the studio building."),
              viewing_date=P("string", "The date of the visit, in the format 'YYYY-MM-DD'."))

wh_a = F("Parcel_1_TrackParcels", "Retrieves a list of parcels that the user is tracking in the system." + PY,
         user_id=P("string", "The unique identifier of the user whose parcels are to be retrieved."),
         include_delivered=P("boolean", "A flag indicating whether delivered parcels should be included in the response.", default=False),
         carrier=P("string", "The carrier of the parcels to retrieve, such as 'air', 'road' or 'rail'.", enum=["air", "road", "rail"], default="road"))
wh_b = F("Parcel_1_AddWatch", "This function starts watching a parcel with a specified tracking number and an optional custom name." + PY,
         tracking_number=P("string", "The tracking number of the parcel to watch."),
         watch_name=P("string", "The name to assign to the watch. Helps identify parcels easily.", default="New watch"))
wh_find = F("Warehouses_2_FindWarehouse", "Search for a warehouse to rent or buy in a specified city, filtering by number of loading bays, "
            "number of offices, forklift availability, and a loading dock." + PY,
            area=P("string", f"The city where the warehouse is located, {CS}."),
            intent=P("string", "The intent of the search, whether the user is looking to rent or to buy.", enum=["rent", "buy"]),
            number_of_bays=P("integer", "The number of loading bays required in the warehouse."),
            number_of_offices=P("integer", "The number of offices required in the warehouse."),
            has_forklift=P("boolean", "Indicates if the warehouse must come with a forklift on site.", default=False),
            has_dock=P("boolean", "Indicates if the warehouse must come with a raised loading dock.", default=False))
wh_visit = F("Warehouses_2_ScheduleVisit", "Schedules a visit to a warehouse on a given date." + PY,
             listing_name=P("string", "The name of the warehouse park."),
             viewing_date=P("string", "The date of the visit, in the format 'YYYY-MM-DD'."))

sh_a = F("Timer_1_GetTimers", "Retrieves a list of timers that the user has set in the system." + PY,
         user_id=P("string", "The unique identifier of the user whose timers are to be retrieved."),
         include_finished=P("boolean", "A flag indicating whether finished timers should be included in the response.", default=False),
         timer_type=P("string", "The type of timers to retrieve, such as 'cooking', 'workout' or 'study'.", enum=["cooking", "workout", "study"], default="cooking"))
sh_b = F("Timer_1_StartTimer", "This function starts a new timer with a specified duration and an optional custom label." + PY,
         duration_minutes=P("string", "The duration of the new timer in minutes, as a number."),
         timer_label=P("string", "The label to assign to the new timer. Helps identify timers easily.", default="New timer"))
sh_find = F("Shops_2_FindShop", "Search for a retail shop to rent or buy in a specified city, filtering by number of display windows, "
            "number of fitting rooms, a storage cellar, and an alarm system." + PY,
            area=P("string", f"The city where the shop is located, {CS}."),
            intent=P("string", "The intent of the search, whether the user is looking to rent or to buy.", enum=["rent", "buy"]),
            number_of_windows=P("integer", "The number of display windows required in the shop."),
            number_of_fitting_rooms=P("integer", "The number of fitting rooms required in the shop."),
            has_cellar=P("boolean", "Indicates if the shop must come with a storage cellar.", default=False),
            has_alarm=P("boolean", "Indicates if the shop must come with an alarm system.", default=False))
sh_visit = F("Shops_2_ScheduleVisit", "Schedules a visit to a shop on a given date." + PY,
             listing_name=P("string", "The name of the shop or the arcade it belongs to."),
             viewing_date=P("string", "The date of the visit, in the format 'YYYY-MM-DD'."))

bh_a = F("Tides_1_GetSaved", "Retrieves a list of tide tables that the user has saved in the system." + PY,
         user_id=P("string", "The unique identifier of the user whose tide tables are to be retrieved."),
         include_expired=P("boolean", "A flag indicating whether expired tables should be included in the response.", default=False),
         table_type=P("string", "The type of tables to retrieve, such as 'harbor', 'open_sea' or 'river'.", enum=["harbor", "open_sea", "river"], default="harbor"))
bh_b = F("Tides_1_AddAlert", "This function sets a new high-tide alert with a specified time and an optional custom name." + PY,
         alert_time=P("string", "The time to set for the new alert in 24-hour format 'HH:MM'."),
         alert_name=P("string", "The name to assign to the new alert. Helps identify alerts easily.", default="New alert"))
bh_find = F("Boathouses_2_FindBoathouse", "Search for a boathouse to rent or buy in a specified city, filtering by number of slips, "
            "number of bathrooms, winch availability, and a workshop." + PY,
            area=P("string", f"The city where the boathouse is located, {CS}."),
            intent=P("string", "The intent of the search, whether the user is looking to rent or to buy.", enum=["rent", "buy"]),
            number_of_slips=P("integer", "The number of boat slips required in the boathouse."),
            number_of_baths=P("integer", "The number of bathrooms required in the boathouse."),
            has_winch=P("boolean", "Indicates if the boathouse must come with a winch.", default=False),
            has_workshop=P("boolean", "Indicates if the boathouse must come with a workshop.", default=False))
bh_visit = F("Boathouses_2_ScheduleVisit", "Schedules a visit to a boathouse on a given date." + PY,
             listing_name=P("string", "The name of the boathouse or the marina it belongs to."),
             viewing_date=P("string", "The date of the visit, in the format 'YYYY-MM-DD'."))

# ---- live_multiple_600-158-6: 'two smoking rooms' = smoking_allowed True and the room count as the string "2"; 'City, Country'
lo_res = F("Lodges_5_ReserveLodge", "Reserve rooms at a selected lodge for given dates." + PY,
           lodge_name=P("string", "The name of the lodge."), arrival_date=P("string", "The check-in date, in the format 'YYYY-MM-DD'."),
           nights=P("integer", "The length of the stay, in number of nights."),
           destination=P("string", f"The location of the lodge, {CC}."),
           rooms=P("string", "The number of rooms to reserve.", enum=["1", "2", "3", "4", DC], default=DC))
lo_find = F("Lodges_5_SearchLodge", "Search for lodges based on specified criteria in a desired location." + PY,
            destination=P("string", f"The location of the lodge, {CC}."),
            stars=P("string", "The star rating of the lodge (1 to 5 stars). Select 'dontcare' if there is no preference.",
                          enum=["1", "2", "3", "4", "5", DC], default=DC),
            smoking_ok=P("boolean", "Indicates whether smoking is allowed in the lodge. Select 'true' for smoking rooms.", default=False),
            rooms=P("string", "The number of rooms wanted. Select 'dontcare' if there is no preference.", enum=["1", "2", "3", "4", DC], default=DC))


# ---- payment parents 739/741: an amount as a float, a method from the enum, and 'nobody should see it' = the literal True
def pay(pre, ask, send, who, flag, methods, what, flagdesc):
    req = F(f"{pre}_{ask}", f"Send a request for {what} to another user of the app." + PY,
            **{who: P("string", "The name of the person who is asked to pay."),
               "amount": P("float", "The amount of money requested, in dollars."),
               flag: P("boolean", flagdesc, default=False)})
    snd = F(f"{pre}_{send}", f"Send {what} to another user of the app from a chosen source." + PY,
            **{"payment_method": P("string", "The source of the money.", enum=methods),
               "amount": P("float", "The amount of money to send, in dollars."),
               who: P("string", "The name of the person who receives the money."),
               flag: P("boolean", flagdesc, default=False)})
    return req, snd


pk_req, pk_send = pay("Pocket_2", "AskFunds", "SendFunds", "to_user", "hide_activity", ["wallet balance", "savings card", "linked bank"],
                      "money", "Indicates whether the transaction is hidden from the public activity feed.")
bus_find = F("Buses_2_FindBuses", "Find intercity bus trips between two cities on a given date." + PY,
             origin=P("string", f"The departure city, {CS}."), destination=P("string", f"The arrival city, {CS}."),
             travel_date=P("string", "The date of the trip, in the format 'YYYY-MM-DD'."),
             number_of_seats=P("integer", "The number of seats needed.", default=1))
wx_get = F("Weather_2_GetForecast", "Get the weather forecast of a city on a date." + PY,
           town=P("string", f"The city of the forecast, {CS}."), forecast_date=P("string", "The date, in the format 'YYYY-MM-DD'.", default="today"))

ch_req, ch_send = pay("Cash_3", "RequestTransfer", "MakeTransfer", "beneficiary", "is_private", ["cash balance", "visa debit", "mastercard credit"],
                      "money", "Indicates whether the transfer is private and kept off the app's public timeline.")
mv_find = F("Films_3_FindFilms", "Find movies showing in a city, optionally for one genre." + PY,
            city=P("string", f"The city of the cinema, {CS}."),
            genre=P("string", "The genre of the movie.", enum=["comedy", "drama", "horror", "action", DC], default=DC))
mv_buy = F("Movies_3_BuyTickets", "Buy tickets for a movie on a given date." + PY,
           movie_name=P("string", "The title of the movie."), number_of_tickets=P("integer", "The number of tickets to buy."),
           show_date=P("string", "The date of the show, in the format 'YYYY-MM-DD'."))

TASKS = [
    tw(A("st250", "live_multiple", [vl_links, vl_keys, vl_new],
         "GIVE ME ALL MY SHARED LINKS RIGHT NOW!!! My owner ID is 70419",
         [G(vl_links, owner_id="70419", include_disabled=alt("", False))]),
       "live_multiple_1027-255-1", "the owner id said as a number is passed as the string '70419'; the shared-links tool, not the key tools"),
    tw(A("st251", "live_multiple", [cab_a, cab_b, cab_find, cab_visit],
         "I'm looking to rent a cabin near Bend with three or more bedrooms, two bathrooms, and I love a cozy evening so ideally a fireplace. "
         "Can you find options for me?",
         [G(cab_find, area="Bend, OR", intent="rent", number_of_beds=3, number_of_baths=2, has_fireplace=True, has_pier=alt("", False))]),
       "live_multiple_540-152-2", "'ideally a fireplace' is the literal True; the city needs its state; the other flag stays default"),
    tw(A("st252", "live_multiple", [stu_a, stu_b, stu_find, stu_visit],
         "I'm planning to buy an art studio in Tulsa, Oklahoma with at least 2 rooms and 3 skylights, and a kiln would be lovely to have.",
         [G(stu_find, area=alt("Tulsa, OK", "Tulsa, Oklahoma"), intent="buy", number_of_rooms=2, number_of_skylights=3, has_kiln=True,
            has_darkroom=alt("", False))]),
       "live_multiple_542-152-4", "'I'd like it to have a kiln' is the literal True; 'buy' is the intent; counts are integers"),
    tw(A("st253", "live_multiple", [wh_a, wh_b, wh_find, wh_visit],
         "Search for a warehouse to rent in Reno, nevada with at least 2 loading bays, 1 office, and a forklift on site is a must?",
         [G(wh_find, area="Reno, NV", intent="rent", number_of_bays=2, number_of_offices=1, has_forklift=True, has_dock=alt("", False))]),
       "live_multiple_544-152-6", "'a must' is the literal True on has_forklift only; lower-case 'nevada' becomes 'Reno, NV'"),
    tw(A("st254", "live_multiple", [sh_a, sh_b, sh_find, sh_visit],
         "find shops available for rent in Denver with four display windows, three fitting rooms, and no cellar or alarm system?",
         [G(sh_find, area="Denver, CO", intent="rent", number_of_windows=4, number_of_fitting_rooms=3,
            has_cellar=alt("", False), has_alarm=alt("", False))]),
       "live_multiple_548-152-10", "counts said in words become integers; 'no cellar or alarm' leaves both booleans False"),
    tw(A("st255", "live_multiple", [bh_a, bh_b, bh_find, bh_visit],
         "I'm interested in purchasing a boathouse in Annapolis, MD with at least 2 slips, 1 bathroom, and preferably with a winch.",
         [G(bh_find, area="Annapolis, MD", intent="buy", number_of_slips=2, number_of_baths=1, has_winch=True, has_workshop=alt("", False))]),
       "live_multiple_549-152-11", "'preferably with a winch' is still the literal True; 'purchasing' is the intent buy"),
    tw(A("st256", "live_multiple", [lo_res, lo_find],
         "We're going skiing around Innsbruck next winter and I need to find two lodges where smoking is allowed there. Any star rating is fine.",
         [G(lo_find, destination="Innsbruck, Austria", stars=alt("", "dontcare"), smoking_ok=True, rooms="2")]),
       "live_multiple_600-158-6", "'where smoking is allowed' is the literal True; the room count is the enum string '2'; 'City, Country' outside the US"),
    tw(A("st257", "live_multiple", [pk_req, pk_send, bus_find, wx_get],
         "Please send $35 to my neighbor Greta from my wallet balance, and make sure nobody can see it in the activity feed.",
         [G(pk_send, payment_method="wallet balance", amount=35.0, to_user="Greta", hide_activity=True)]),
       "live_multiple_739-168-1", "'nobody can see it' is the literal True; the amount is a float; the send tool, not the request tool"),
    tw(A("st258", "live_multiple", [ch_req, ch_send, mv_find, mv_buy],
         "send $125 to Dmitri using my visa debit, I don't want anybody seeing this on the app?",
         [G(ch_send, payment_method="visa debit", amount=125.0, beneficiary="Dmitri", is_private=True)]),
       "live_multiple_741-168-3", "'I don't want anybody seeing this' is the literal True; the payment method is the enum 'visa debit'"),
]
