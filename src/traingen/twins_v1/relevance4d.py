"""Relevance twins, batch 4d (2026-11-30): ASK only. A tool fits, one required value is missing from an otherwise specific request."""
from ..tasks_v2.helpers import F, P
from .relevance2 import PY, tw, ASK

bikes = [F("bike_rental.find_bikes", "Find rental bikes in a city." + PY,
           city=P("string", "The city."), bike_type=P("string", "Type of bike.", enum=["electric", "road", "mountain"])),
         F("bike_rental.reserve", "Reserve a bike by its id." + PY,
           bike_id=P("string", "The bike id."), pickup_date=P("string", "Date 'YYYY-MM-DD'."), days=P("integer", "Rental days."))]
dental = F("dental_clinic.schedule_visit", "Schedule a dental visit for a patient." + PY,
           patient_name=P("string", "Patient name."), procedure=P("string", "Visit type.", enum=["cleaning", "filling", "checkup"]),
           preferred_date=P("string", "Date 'YYYY-MM-DD'."))
build = F("ci_pipeline.trigger_build", "Trigger a build of a repository." + PY,
          repo=P("string", "Repository name."), branch=P("string", "Branch to build."),
          environment=P("string", "Target environment.", enum=["staging", "prod"], default="staging"))
tables = F("pdf_extract.fetch_tables", "Extract the tables from a PDF document." + PY,
           document_url=P("string", "URL of the PDF."), first_page=P("integer", "First page."), last_page=P("integer", "Last page."))
rx = F("pharmacy.refill", "Request a prescription refill for pickup." + PY,
       prescription_number=P("string", "Number printed on the prescription label."), pickup_store=P("string", "Store for pickup."))
move = F("moving_quote.estimate", "Estimate the cost of a household move." + PY,
         origin_city=P("string", "City moving from."), destination_city=P("string", "City moving to."),
         rooms=P("integer", "Number of rooms."), move_date=P("string", "Date of the move 'YYYY-MM-DD'."))
badge = [F("badge_access.grant", "Grant an employee access to a door group until an expiry date." + PY,
           employee_id=P("string", "Employee id."), door_group=P("string", "Door group.", enum=["server room", "lab", "archive"]),
           expires_on=P("string", "Expiry date 'YYYY-MM-DD'.")),
         F("badge_access.revoke", "Revoke an employee's access to a door group." + PY,
           employee_id=P("string", "Employee id."), door_group=P("string", "Door group.", enum=["server room", "lab", "archive"]))]
seats = F("concert_hall.hold_seats", "Hold seats for a concert in a section of the hall." + PY,
          show_title=P("string", "Title of the concert."), seat_count=P("integer", "Number of seats."),
          section=P("string", "Hall section.", enum=["stalls", "circle", "balcony"]))
xlate = F("translation_job.submit", "Submit a document translation job." + PY,
          source_lang=P("string", "Language of the original."), target_lang=P("string", "Language wanted."),
          word_count=P("integer", "Approximate number of words."))
hikes = [F("trail_info.find_hikes", "Find hiking trails in a region." + PY,
           region=P("string", "Region name."), difficulty=P("string", "Difficulty.", enum=["easy", "moderate", "hard"])),
         F("trail_info.log_hike", "Log a completed hike in the journal." + PY,
           trail_name=P("string", "Trail name."), hike_date=P("string", "Date 'YYYY-MM-DD'."), distance_km=P("float", "Distance walked in km."))]

TASKS = [
    tw(ASK("rv230", "live_irrelevance", bikes, "I'd like to rent a bike in Ghent for the weekend.", "bike_type",
           ["type", "kind", "electric", "road", "mountain", "which"]), "live_irrelevance_248-49-0", "city given, the bike type is missing"),
    tw(ASK("rv231", "live_irrelevance", [dental], "Schedule a cleaning for Anneke Visser.", "preferred_date",
           ["date", "when", "day", "prefer"]), "live_irrelevance_252-53-0", "patient and visit type given, the date is missing"),
    tw(ASK("rv232", "live_irrelevance", [build], "Kick off a staging build of the payments-api repo.", "branch",
           ["branch", "which"]), "live_irrelevance_254-53-2", "repo and environment given, the branch is missing"),
    tw(ASK("rv233", "live_irrelevance", [tables], "Pull the tables out of pages 3 to 5 of the quarterly filing.", "document_url",
           ["url", "link", "address", "document", "where"]), "live_irrelevance_428-103-0", "pages given, the document URL is missing"),
    tw(ASK("rv234", "live_irrelevance", [rx], "Refill my blood pressure prescription, I'll pick it up at the Oak Street store.", "prescription_number",
           ["prescription", "number", "rx", "label"]), "live_irrelevance_520-157-1", "store given, the prescription number is missing"),
    tw(ASK("rv235", "live_irrelevance", [move], "Estimate a move of a three-room apartment from Lyon to Bordeaux.", "move_date",
           ["date", "when", "day"]), "live_irrelevance_589-184-0", "route and size given, the move date is missing"),
    tw(ASK("rv236", "live_irrelevance", badge, "Give employee E-2291 access to the server room.", "expires_on",
           ["expire", "until", "how long", "end", "date"]), "live_irrelevance_765-274-1", "employee and door group given, the expiry is missing"),
    tw(ASK("rv237", "irrelevance", [seats], "Hold six seats for the Mahler evening.", "section",
           ["section", "stalls", "circle", "balcony", "where", "which"]), "irrelevance_133", "count and show given, the section is missing"),
    tw(ASK("rv238", "irrelevance", [xlate], "Translate our product brochure into Danish, it's about 2000 words.", "source_lang",
           ["source", "from", "language", "original", "written"]), "irrelevance_4", "target and size given, the source language is missing"),
    tw(ASK("rv239", "live_irrelevance", hikes, "Log our hike at Ridgeback Loop on 2026-11-28.", "distance_km",
           ["distance", "km", "far", "long", "kilomet"]), "live_irrelevance_596-191-0", "trail and date given, the distance is missing"),
]
