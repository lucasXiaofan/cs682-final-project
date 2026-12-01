"""Single-turn twins, batch 4f (2026-11-30): type_slip parents. An amount is a float, a method comes from the enum, and a
'private', 'anonymous' or 'nobody should see it' wish is the literal True of a boolean flag. Same tool counts and schema styles as the parents; new domains, names and values."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."
CS = "in the format of 'City, State', such as 'Berkeley, CA' or 'Austin, TX'"
CC = "in the format of 'City, State' for the United States or 'City, Country' elsewhere, such as 'Denver, CO' or 'Oslo, Norway'"
DC = "dontcare"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- payment parents 742/744/891/892/894/895/896/898/899: a request or a send tool, an amount as a float, a method from the enum,
# ---- and a 'private' wish as the literal True; two unrelated tools beside the payment pair (4 tools)
def pay(pre, ask, send, who, flag, methods, what, flagdesc, whodesc="The name of the person who receives the money."):
    req = F(f"{pre}_{ask}", f"Send a request for {what} to another user of the app." + PY,
            **{who: P("string", "The name of the person who is asked to pay."),
               "amount": P("float", "The amount of money requested, in dollars."),
               flag: P("boolean", flagdesc, default=False)})
    snd = F(f"{pre}_{send}", f"Send {what} to another user of the app from a chosen source." + PY,
            **{"payment_method": P("string", "The source of the money.", enum=methods),
               "amount": P("float", "The amount of money to send, in dollars."),
               who: P("string", whodesc),
               flag: P("boolean", flagdesc, default=False)})
    return req, snd


ride_find = F("Rides_1_FindRide", "Find a shared ride between two places." + PY,
              origin=P("string", f"The pick-up place, {CS}."), destination=P("string", f"The drop-off place, {CS}."))
ride_book = F("Rides_1_BookRide", "Book a shared ride by its id." + PY, ride_id=P("string", "The id of the ride."))
dine_find = F("Dining_3_FindTable", "Find restaurants with a free table in a city." + PY,
              city=P("string", f"The city of the search, {CS}."),
              cuisine=P("string", "The kind of food.", enum=["Italian", "Thai", "Mexican", "Indian", DC], default=DC))
dine_res = F("Dining_3_ReserveTable", "Reserve a table at a restaurant." + PY,
             restaurant=P("string", "The name of the restaurant."), reservation_time=P("string", "The time, in the format 'HH:MM'."),
             party_size=P("integer", "The number of guests.", default=2))
lib_find = F("Library_2_SearchBook", "Search the library catalogue for a book." + PY, title=P("string", "The title of the book."),
             language=P("string", "The language of the book.", enum=["English", "Spanish", "French", DC], default=DC))
lib_hold = F("Library_2_PlaceHold", "Place a hold on a book by its catalogue number." + PY,
             catalogue_number=P("string", "The catalogue number of the book."))
gym_find = F("Gym_1_FindClass", "Find fitness classes in a city." + PY, city=P("string", f"The city of the gym, {CS}."),
             class_type=P("string", "The type of class.", enum=["yoga", "spin", "boxing", "pilates", DC], default=DC))
gym_join = F("Gym_1_JoinClass", "Join a fitness class on a date." + PY, class_name=P("string", "The name of the class."),
             class_date=P("string", "The date of the class, in the format 'YYYY-MM-DD'."))
ev_find = F("Events_4_FindEvents", "Find cultural events in a city." + PY,
            event_type=P("string", "The type of event.", enum=["Music", "Theater", "Film", "Dance"]),
            city=P("string", f"The city of the event, {CS}."))
ev_buy = F("Events_4_BuyTickets", "Buy tickets for an event on a date." + PY, event_name=P("string", "The name of the event."),
           number_of_tickets=P("integer", "The number of tickets."), event_date=P("string", "The date, in the format 'YYYY-MM-DD'."))

sp_req, sp_send = pay("Splitly_1", "CollectShare", "PayShare", "roommate", "unlisted", ["splitly balance", "bank account", "prepaid card"],
                      "a share of the bills", "Indicates whether the payment is kept off the shared household feed.",
                      "The name of the roommate who receives the money.")
rn_req, rn_send = pay("Rent_4", "RequestRent", "PayRent", "landlord", "confidential", ["in-app wallet", "checking account", "credit line"],
                      "rent", "Indicates whether the payment is confidential and hidden from the building's community board.",
                      "The name of the landlord who receives the rent.")
iv_req, iv_send = pay("Invoice_2", "RequestPayment", "PayInvoice", "client", "hidden_from_team", ["company card", "bank account", "paypal"],
                      "an invoice", "Indicates whether the payment is hidden from the rest of the team.",
                      "The name of the client or vendor who receives the money.")
gf_req, gf_send = pay("GiftPay_1", "AskGift", "SendGift", "friend", "secret", ["gift balance", "credit card", "debit card"],
                      "a gift of money", "Indicates whether the gift stays secret and is not shown to mutual friends.",
                      "The name of the friend who receives the gift.")
tu_req, tu_send = pay("Tutoring_3", "RequestFee", "PayTutor", "tutor_name", "private_receipt", ["debit card", "credit card", "school account"],
                      "a tutoring fee", "Indicates whether the receipt is private and not shown in the study group.",
                      "The name of the tutor who is paid.")
tp_req, tp_send = pay("Tip_2", "RequestTip", "LeaveTip", "guide", "anonymous", ["credit card", "debit card", "cash app"],
                      "a tip", "Indicates whether the tip is left anonymously, without the sender's name.",
                      "The name of the guide who receives the tip.")
ch_req, ch_send = pay("Charity_1", "RequestPledge", "Donate", "charity", "private_gift", ["debit card", "credit card", "bank transfer"],
                      "a donation", "Indicates whether the gift is private and left off the public donor list.",
                      "The name of the charity that receives the donation.")
du_req, du_send = pay("Dues_1", "RequestDues", "PayDues", "treasurer", "private", ["debit", "credit", "club balance"],
                      "club dues", "Indicates whether the payment is private and not posted to the member wall.",
                      "The name of the club treasurer who receives the dues.")
rm_req, rm_send = pay("Remit_1", "AskRemittance", "SendRemittance", "recipient", "hidden", ["app balance", "bank transfer", "card"],
                      "a remittance", "Indicates whether the transaction is hidden from other users.",
                      "The name of the person who receives the remittance.")

TASKS = [
    tw(A("st259", "live_multiple", [sp_req, sp_send, ride_find, ride_book],
         "Could you pay 84 bucks from my Splitly balance to my roommate Ishaan? Please keep the transaction off the household feed.",
         [G(sp_send, payment_method="splitly balance", amount=84.0, roommate="Ishaan", unlisted=True)]),
       "live_multiple_742-168-4", "'keep it off the feed' is the literal True; 'bucks' is a float; the method is the enum 'splitly balance'"),
    tw(A("st260", "live_multiple", [rn_req, rn_send, dine_find, dine_res],
         "I need to pay $1200 to my landlord Mr. Okafor using my checking account. Could you make it confidential as well?",
         [G(rn_send, payment_method="checking account", amount=1200.0, landlord="Mr. Okafor", confidential=True)]),
       "live_multiple_744-168-6", "'make it confidential' is the literal True; the amount is the float 1200.0; the send tool, not the request tool"),
    tw(A("st261", "live_multiple", [iv_req, iv_send, lib_find, lib_hold],
         "I'd like to request a payment of $480 from Ms. Hannah Whitfield, and the team shouldn't see it.?",
         [G(iv_req, client="Ms. Hannah Whitfield", amount=480.0, hidden_from_team=True)]),
       "live_multiple_891-185-1", "a request (no payment method) with 'the team shouldn't see it' = the literal True; the amount is a float"),
    tw(A("st262", "live_multiple", [gf_req, gf_send, gym_find, gym_join],
         "Quietly send 60 dollars to my friend Tomas from my gift balance, I want it to stay a secret.",
         [G(gf_send, payment_method="gift balance", amount=60.0, friend="Tomas", secret=True)]),
       "live_multiple_892-185-2", "'stay a secret' is the literal True; 'gift balance' is the enum value; the send tool"),
    tw(A("st263", "live_multiple", [tu_req, tu_send, ev_find, ev_buy],
         "Can you help me pay my tutor Priya $95 with my school account? No one else in the study group should see the receipt.",
         [G(tu_send, payment_method="school account", amount=95.0, tutor_name="Priya", private_receipt=True)]),
       "live_multiple_894-185-4", "'no one else should see' is the literal True; the amount is a float; the method is 'school account'"),
    tw(A("st264", "live_multiple", [tp_req, tp_send, ride_find, ride_book],
         "Hi, could you leave a tip of 20 bucks with my credit card for Lorenzo, our tour guide? Please don't put my name on it.",
         [G(tp_send, payment_method="credit card", amount=20.0, guide="Lorenzo", anonymous=True)]),
       "live_multiple_895-185-5", "'don't put my name on it' is the literal True on anonymous; the amount is a float"),
    tw(A("st265", "live_multiple", [ch_req, ch_send, dine_find, dine_res],
         "I need to donate $75 to the Green Harbor Foundation with my debit card, privately",
         [G(ch_send, payment_method="debit card", amount=75.0, charity="Green Harbor Foundation", private_gift=True)]),
       "live_multiple_896-185-6", "'privately' at the end is the literal True; the amount is a float; the donate tool"),
    tw(A("st266", "live_multiple", [du_req, du_send, gym_find, gym_join],
         "I need to privately pay $45 to our club treasurer Rosalind using my debit.",
         [G(du_send, payment_method="debit", amount=45.0, treasurer="Rosalind", private=True)]),
       "live_multiple_898-185-8", "'privately' before the verb is the literal True; the method is the enum value 'debit'"),
    tw(A("st267", "live_multiple", [rm_req, rm_send, lib_find, lib_hold],
         "Could you set up a hidden transaction to Elena for $80? Transfer through the app balance.",
         [G(rm_send, payment_method="app balance", amount=80.0, recipient="Elena", hidden=True)]),
       "live_multiple_899-185-9", "'a hidden transaction' is the literal True; the amount is a float; 'the app balance' is the enum value"),
]
