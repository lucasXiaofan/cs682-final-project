"""Relevance twins, batch 4b (2026-11-30): ASK only. A tool fits, one required value is missing from an otherwise specific request."""
from ..tasks_v2.helpers import F, P
from .relevance2 import PY, tw, ASK

tutors = [F("tutor_match.find_tutor", "Find language tutors for a subject, level and city." + PY,
            subject=P("string", "The subject or language."), level=P("string", "Learner level.", enum=["beginner", "intermediate", "advanced"]),
            city=P("string", "City where lessons take place.")),
          F("tutor_match.book_session", "Book a session with a tutor at a start time." + PY,
            tutor_id=P("string", "The tutor's id."), session_start=P("string", "Start 'YYYY-MM-DD HH:MM'."))]
court = F("court_booking.reserve", "Reserve a sports court for a member." + PY,
          sport=P("string", "Sport.", enum=["squash", "tennis", "badminton"]), court_date=P("string", "Date 'YYYY-MM-DD'."),
          start_time=P("string", "Start time 'HH:MM'."), member_id=P("string", "The member's id."))
alert = F("alert_rules.create_rule", "Create a monitoring alert rule." + PY,
          rule_name=P("string", "Name of the rule."), metric=P("string", "Metric to watch.", enum=["cpu", "memory", "disk"]),
          threshold=P("integer", "Percent value that triggers the alert."), notify_email=P("string", "Email that receives the alert."))
feed = F("rss_reader.pull_feed", "Pull the newest items from a syndicated feed." + PY,
         feed_url=P("string", "The full URL of the feed."), max_items=P("integer", "How many items to return.", default=10))
texts = [F("sms_gateway.send_text", "Send a text message to a phone number." + PY,
           phone_number=P("string", "Recipient phone number with country code."), body=P("string", "Text of the message.")),
         F("sms_gateway.schedule_text", "Schedule a text message for later." + PY,
           phone_number=P("string", "Recipient phone number with country code."), body=P("string", "Text of the message."),
           send_at=P("string", "Send time 'YYYY-MM-DD HH:MM'."))]
ride = F("ride_share.request", "Request a ride between two addresses." + PY,
         pickup_address=P("string", "Where the rider is picked up."), dropoff_address=P("string", "Where the rider is dropped."),
         vehicle_class=P("string", "Class of car.", enum=["standard", "premium", "van"], default="standard"))
lab = [F("lab_booking.list_instruments", "List the instruments that can be booked." + PY),
       F("lab_booking.reserve_instrument", "Reserve a lab instrument for a time window." + PY,
         instrument=P("string", "Instrument name."), start=P("string", "Start 'YYYY-MM-DD HH:MM'."), end=P("string", "End 'YYYY-MM-DD HH:MM'."))]
scale = F("recipe_scaler.scale", "Scale the ingredient amounts of a recipe to a new number of servings." + PY,
          recipe_name=P("string", "Name of the recipe."), original_servings=P("integer", "Servings the recipe makes as written."),
          target_servings=P("integer", "Servings wanted."))
hold = F("library_hold.place_hold", "Place a hold on a book at a library branch." + PY,
         book_title=P("string", "Title of the book."), branch=P("string", "Branch to collect from."),
         patron_card=P("string", "The patron's library card number."))
kennel = [F("kennel.search_boarding", "Search dog boarding kennels in a city for a stay." + PY,
            city=P("string", "City and country, e.g. 'Bergen, Norway'."), dog_size=P("string", "Size of the dog.", enum=["small", "medium", "large"]),
            check_in=P("string", "Check-in date 'YYYY-MM-DD'."), nights=P("integer", "Number of nights.")),
          F("kennel.book_stay", "Book a stay at a named kennel." + PY,
            kennel_name=P("string", "Kennel name."), dog_name=P("string", "Name of the dog."), check_in=P("string", "Check-in date 'YYYY-MM-DD'."))]

TASKS = [
    tw(ASK("rv210", "live_irrelevance", tutors, "I want to learn conversational Portuguese, beginner level.", "city",
           ["city", "where", "location", "town"]), "live_irrelevance_248-49-0", "find tool needs a city, none given"),
    tw(ASK("rv211", "live_irrelevance", [court], "Reserve a squash court on 2026-12-05 at 15:00.", "member_id",
           ["member", "id", "number", "name"]), "live_irrelevance_252-53-0", "sport, date and time given, the member id is missing"),
    tw(ASK("rv212", "live_irrelevance", [alert], "Create an alert rule called disk-watch on the disk metric with a threshold of 85.", "notify_email",
           ["email", "notify", "who", "address", "recipient"]), "live_irrelevance_254-53-2", "rule fully specified except who gets notified"),
    tw(ASK("rv213", "live_irrelevance", [feed], "Pull the latest 5 headlines from the Gazette news feed.", "feed_url",
           ["url", "link", "address", "feed"]), "live_irrelevance_428-103-0", "item count given, the feed URL is never given"),
    tw(ASK("rv214", "live_irrelevance", texts, "Text Daniel that I'll be twenty minutes late.", "phone_number",
           ["number", "phone", "contact", "reach"]), "live_irrelevance_520-157-1", "message is given, the recipient's number is not"),
    tw(ASK("rv215", "live_irrelevance", [ride], "Get me a premium ride to 12 Harbour Street.", "pickup_address",
           ["pick", "from", "where", "start"]), "live_irrelevance_589-184-0", "destination and class given, the pickup is missing"),
    tw(ASK("rv216", "live_irrelevance", lab, "Reserve the confocal microscope from 10:00 to 12:00.", "start",
           ["date", "day", "when", "which"]), "live_irrelevance_765-274-1", "times given without a date, which the format requires"),
    tw(ASK("rv217", "irrelevance", [scale], "Scale my lasagna recipe up to feed 12 people.", "original_servings",
           ["original", "servings", "currently", "makes", "how many"]), "irrelevance_133", "target given, the recipe's base servings missing"),
    tw(ASK("rv218", "irrelevance", [hold], "Place a hold on 'The Salt Path' at the Eastgate branch.", "patron_card",
           ["card", "patron", "number", "id"]), "irrelevance_4", "title and branch given, the card number is missing"),
    tw(ASK("rv219", "live_irrelevance", kennel, "Find me boarding for my labrador in Dunedin, New Zealand for 4 nights.", "check_in",
           ["date", "when", "check", "arrive", "start"]), "live_irrelevance_596-191-0", "size and nights given, the check-in date is missing"),
]
