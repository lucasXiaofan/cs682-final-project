"""Relevance twins, batch 4c (2026-11-30): ASK only. A tool fits, one required value is missing from an otherwise specific request."""
from ..tasks_v2.helpers import F, P
from .relevance2 import PY, tw, ASK

vault = F("seed_vault.deposit", "Deposit a seed lot into the vault catalogue." + PY,
          accession_id=P("string", "The accession code of the lot."), species=P("string", "Species name."),
          quantity_grams=P("integer", "Weight in grams."))
guide = F("museum_tour.book_guide", "Book a guided tour of a museum for a group." + PY,
          language=P("string", "Tour language.", enum=["English", "French", "German"]), group_size=P("integer", "Size of the group."),
          tour_date=P("string", "Date 'YYYY-MM-DD'."))
dispute = F("card_dispute.open_case", "Open a dispute for a card charge." + PY,
            merchant=P("string", "Name of the merchant."), amount=P("float", "Amount charged."),
            card_last4=P("string", "The last four digits of the card."))
berth = F("harbour_bookings.reserve_berth", "Reserve a marina berth for a boat." + PY,
          boat_length_m=P("float", "Length of the boat in metres."), arrival_date=P("string", "Arrival date 'YYYY-MM-DD'."),
          nights=P("integer", "Number of nights."))
heat = F("thermostat.set_schedule", "Set a heating schedule for a zone of the house." + PY,
         zone=P("string", "Name of the zone."), target_c=P("integer", "Target temperature in Celsius."),
         start_time=P("string", "Start 'HH:MM'."), end_time=P("string", "End 'HH:MM'."))
veg = F("farm_box.subscribe", "Subscribe to a weekly vegetable box." + PY,
        box_size=P("string", "Box size.", enum=["small", "large"]), weekday=P("string", "Delivery day.", enum=["Tuesday", "Thursday", "Saturday"]),
        delivery_address=P("string", "Where to deliver."))
belay = F("climbing_gym.book_belay_class", "Book a belay class at the climbing gym." + PY,
          level=P("string", "Class level.", enum=["beginner", "intermediate"]), session_date=P("string", "Date 'YYYY-MM-DD'."),
          participant_name=P("string", "Name of the participant."))
swap = F("currency_swap.convert_with_fee", "Convert an amount between currencies after deducting a percentage fee." + PY,
         amount=P("float", "Amount to convert."), from_ccy=P("string", "Source currency code."), to_ccy=P("string", "Target currency code."),
         fee_percent=P("float", "Fee percentage taken."))
refund = F("tax_calc.estimate_refund", "Estimate a yearly income tax refund." + PY,
           filing_status=P("string", "Filing status.", enum=["single", "married"]), gross_income=P("float", "Gross income for the year."),
           tax_withheld=P("float", "Total tax already withheld."))
noise = F("noise_complaint.file", "File a noise complaint with the city." + PY,
          incident_address=P("string", "Address where the noise came from."), incident_date=P("string", "Date 'YYYY-MM-DD'."),
          description=P("string", "What was heard."))

TASKS = [
    tw(ASK("rv220", "irrelevance", [vault], "Deposit the 40 grams of heirloom barley seed into the seed vault.", "accession_id",
           ["accession", "code", "id", "lot"]), "irrelevance_29", "species and weight given, the accession code is missing"),
    tw(ASK("rv221", "live_irrelevance", [guide], "Book an English-speaking guide for our group of 15 at the maritime museum.", "tour_date",
           ["date", "when", "day", "which"]), "live_irrelevance_406-88-0", "language and group size given, the date is missing"),
    tw(ASK("rv222", "live_irrelevance", [dispute], "Open a dispute against Lakeshore Cycles for the 129.99 charge.", "card_last4",
           ["card", "digits", "last", "four"]), "live_irrelevance_430-105-0", "merchant and amount given, the card digits are missing"),
    tw(ASK("rv223", "irrelevance", [berth], "Reserve a berth for my 11 metre sloop for 3 nights.", "arrival_date",
           ["date", "arrive", "arrival", "when"]), "irrelevance_103", "boat and nights given, the arrival date is missing"),
    tw(ASK("rv224", "irrelevance", [heat], "Heat the nursery to 21 degrees starting at 6:00.", "end_time",
           ["end", "until", "when", "stop", "how long"]), "irrelevance_207", "zone, temperature and start given, the end time is missing"),
    tw(ASK("rv225", "irrelevance", [veg], "Sign me up for the large veg box every Thursday.", "delivery_address",
           ["address", "deliver", "where"]), "irrelevance_223", "size and weekday given, the delivery address is missing"),
    tw(ASK("rv226", "irrelevance", [belay], "Book the intermediate belay class on 2026-12-12.", "participant_name",
           ["name", "who", "participant"]), "irrelevance_232", "level and date given, the participant's name is missing"),
    tw(ASK("rv227", "irrelevance", [swap], "Convert 800 euros into Swiss francs, minus the bank's fee.", "fee_percent",
           ["fee", "percent", "rate", "how much"]), "irrelevance_60", "amounts and currencies given, the fee percentage is missing"),
    tw(ASK("rv228", "irrelevance", [refund], "Estimate my tax refund; I'm single and earned 54000 this year.", "tax_withheld",
           ["withheld", "withholding", "paid", "already"]), "irrelevance_66", "status and income given, the tax withheld is missing"),
    tw(ASK("rv229", "irrelevance", [noise], "File a noise complaint about the late-night drilling next door on 2026-11-22.", "incident_address",
           ["address", "where", "location", "which"]), "irrelevance_99", "date and description given, the address is missing"),
]
