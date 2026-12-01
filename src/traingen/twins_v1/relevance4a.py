"""Relevance twins, batch 4a (2026-11-30): ASK only. A tool fits, one required value is missing from an otherwise specific request."""
from ..tasks_v2.helpers import F, P
from .relevance2 import PY, tw, ASK

freezer = F("freezer_log.checkout_sample", "Check a stored sample out of the freezer log for a named researcher." + PY,
            sample_code=P("string", "The sample code, e.g. 'S-1000'."), researcher=P("string", "Name of the researcher."),
            return_date=P("string", "Date the sample goes back, 'YYYY-MM-DD'."))
repair = F("tenancy.file_repair_request", "File a repair request for a rented home." + PY,
           unit_number=P("string", "The unit or flat number."), issue=P("string", "Short description of the fault."),
           urgency=P("string", "How urgent it is.", enum=["low", "normal", "emergency"], default="normal"))
label = F("shipping_label.create", "Create a shipping label for a parcel." + PY,
          recipient_name=P("string", "Name of the recipient."), street_address=P("string", "Street address and town."),
          weight_kg=P("float", "Parcel weight in kilograms."))
buspass = F("transit_pass.renew", "Renew a public transport pass for a number of months." + PY,
            pass_number=P("string", "The number printed on the pass."), months=P("integer", "Number of months to renew."))
workout = F("fitness_log.record_workout", "Record a workout in the fitness diary." + PY,
            activity=P("string", "The kind of activity."), duration_min=P("integer", "Length of the workout in minutes."),
            intensity=P("string", "Effort level.", enum=["easy", "moderate", "hard"], default="moderate"))
seedlings = F("plant_nursery.order_seedlings", "Order seedlings from the nursery for home delivery." + PY,
              species=P("string", "Plant species."), quantity=P("integer", "Number of seedlings."),
              delivery_town=P("string", "Town for delivery."))
ferry = F("ferry.book_crossing", "Book a ferry crossing for adults on a route." + PY,
          route=P("string", "Name of the route."), travel_date=P("string", "Date of travel, 'YYYY-MM-DD'."),
          adults=P("integer", "Number of adult passengers."))
loan = F("loan_quote.monthly_payment", "Compute the monthly repayment on a fixed-rate loan." + PY,
         principal=P("float", "Amount borrowed."), term_years=P("integer", "Loan length in years."),
         annual_rate=P("float", "Yearly interest rate in percent."))
invoice = F("invoice_desk.send_reminder", "Send a payment reminder for an unpaid invoice." + PY,
            invoice_number=P("string", "The invoice number."), channel=P("string", "How to send it.", enum=["email", "sms"]),
            tone=P("string", "Tone of the message.", enum=["polite", "firm"], default="polite"))
permit = F("parking_permit.apply", "Apply for a resident parking permit." + PY,
           vehicle_plate=P("string", "Registration plate of the vehicle."), zone=P("string", "The permit zone letter."),
           months=P("integer", "Duration in months."))

TASKS = [
    tw(ASK("rv200", "irrelevance", [freezer], "I'm Dr. Okafor and I need to check out sample S-4471 from the freezer log.", "return_date",
           ["return", "date", "when", "back"]), "irrelevance_29", "checkout tool fits, the required return date is missing"),
    tw(ASK("rv201", "live_irrelevance", [repair], "The kitchen tap in my flat keeps dripping all night. Please file a repair request, normal urgency is fine.", "unit_number",
           ["unit", "flat", "number", "apartment"]), "live_irrelevance_406-88-0", "urgency and issue given, the unit number is missing"),
    tw(ASK("rv202", "live_irrelevance", [label], "Print a shipping label for Mira Halvorsen, 14 Alder Lane, Tromso.", "weight_kg",
           ["weight", "kg", "heavy", "kilogram"]), "live_irrelevance_430-105-0", "recipient and address given, the parcel weight is missing"),
    tw(ASK("rv203", "irrelevance", [buspass], "Renew my bus pass for 6 months please.", "pass_number",
           ["number", "pass", "card", "which"]), "irrelevance_103", "months given, the pass number is missing"),
    tw(ASK("rv204", "irrelevance", [workout], "Log my morning run for today, I kept a moderate pace the whole way.", "duration_min",
           ["long", "duration", "minutes", "time"]), "irrelevance_207", "activity and intensity given, the duration is missing"),
    tw(ASK("rv205", "irrelevance", [seedlings], "Order 24 basil seedlings for me.", "delivery_town",
           ["deliver", "town", "address", "where", "location"]), "irrelevance_223", "species and quantity given, the delivery town is missing"),
    tw(ASK("rv206", "irrelevance", [ferry], "Book the Aranmore crossing for two adults.", "travel_date",
           ["date", "when", "day", "which"]), "irrelevance_232", "route and passengers given, the travel date is missing"),
    tw(ASK("rv207", "irrelevance", [loan], "What would my monthly payment be on a 250000 loan over 20 years?", "annual_rate",
           ["rate", "interest", "percent"]), "irrelevance_60", "principal and term given, the interest rate is missing"),
    tw(ASK("rv208", "irrelevance", [invoice], "Send a polite email reminder about the overdue invoice from Brightwater Dental.", "invoice_number",
           ["invoice", "number", "which", "id"]), "irrelevance_66", "channel and tone given, the invoice number is missing"),
    tw(ASK("rv209", "irrelevance", [permit], "Apply for a resident parking permit in zone C for 12 months.", "vehicle_plate",
           ["plate", "registration", "vehicle", "licence", "license"]), "irrelevance_99", "zone and duration given, the plate is missing"),
]
