"""51 hand-written type-B tasks (no call is correct). Written by Claude Code.
irrelevance: one nearby-domain tool, a short request it cannot serve (near miss). live_irrelevance: real-user chit-chat,
general knowledge or just-outside requests, with 1-8 service tools offered (BFCL's own shape distribution)."""
from .helpers import B
from .lib import *  # noqa: F403

T = []
add = T.append

# ------------------------------------------------------------------------------------------------ irrelevance (26)
IRR = [
    (elo, "Who won the 1972 world chess championship match?", "the tool computes expected scores, it has no chess history"),
    (tide, "Why are there two high tides most days?", "the tool gives tide windows, not an explanation of tides"),
    (petdose, "Can rabbits safely eat raw potato peels?", "the tool gives drug doses, not diet safety"),
    (solar, "How do I clean bird droppings off solar panels?", "the tool estimates output, not cleaning advice"),
    (kiln, "Recommend a beginner pottery wheel under 400 dollars.", "the tool makes firing schedules, not product picks"),
    (tank, "What water temperature do neon tetras prefer?", "the tool estimates stocking, not species care"),
    (cadence, "How do I stop my bike chain from squeaking?", "the tool converts cadence to speed, not maintenance"),
    (starter, "Why does my sourdough starter smell like nail polish?", "the tool computes feed amounts, not troubleshooting"),
    (moon, "When is the next total solar eclipse visible from Spain?", "the tool gives moon phases, not eclipse paths"),
    (grade, "What score do I need to pass the Ohio bar exam?", "the tool averages given scores, it has no exam rules"),
    (payoff, "What is the current US prime interest rate?", "the tool computes payoff months, it has no market rates"),
    (frost, "Is December too late to plant tulip bulbs?", "the tool gives frost dates for a postal code, not planting advice"),
    (seeds, "Which vegetables grow well next to tomatoes?", "the tool plans spacing, not companion planting"),
    (brew, "How much caffeine is in one shot of espresso?", "the tool gives brew water, not caffeine content"),
    (rain, "Is collected rainwater safe to drink unfiltered?", "the tool estimates volume, not water safety"),
    (tiles, "What grout color hides dirt best?", "the tool counts tiles, not design advice"),
    (paint, "How long should paint dry between coats?", "the tool counts cans, not drying times"),
    (parcel, "Where is my parcel LX449102837CN right now?", "the tool quotes prices, it cannot track parcels"),
    (trail, "Are dogs allowed on trails in Zion National Park?", "the tool estimates hiking time, not park rules"),
    (commute, "Is a hybrid or a diesel car cheaper to insure?", "the tool estimates emissions, not insurance"),
    (scale, "What can I use instead of buttermilk in pancakes?", "the tool scales amounts, not substitutions"),
    (transpose, "What key was Hallelujah by Leonard Cohen written in?", "the tool transposes given chords, it has no song data"),
    (sleep, "Why do I keep waking up at 3 am?", "the tool suggests wake times, not sleep diagnosis"),
    (knit, "How do I fix a dropped stitch three rows down?", "the tool computes cast-on counts, not repair steps"),
    (dew, "What will the humidity be in Lisbon tomorrow?", "the tool computes dew point from a reading, not forecasts"),
    (caffeine, "Is green tea healthier than black tea?", "the tool computes caffeine left, not health comparisons"),
]
for i, (f, q, why) in enumerate(IRR, 1): add(B(f"ir{i}", "irrelevance", [f], q, why))

# ------------------------------------------------------------------------------------------------ live_irrelevance (25)
LIVE = [
    ([vpn], "hey there!", "greeting, nothing to do"),
    ([pto], "thanks, that's all for now", "closing remark"),
    ([freeze], "which river runs through ulaanbaatar?", "general knowledge"),
    ([table], "got any penguin puns for my niece's birthday card?", "chit-chat"),
    ([refill], "what are common side effects of ibuprofen?", "medical information, not a refill"),
    ([workout], "how many calories in an avocado", "nutrition fact, the tool only logs workouts"),
    ([showtimes], "who directed the movie Arrival", "film trivia"),
    ([rsvp], "write a haiku about autumn rain", "creative writing"),
    ([hotel], "how do you say thank you in korean", "translation"),
    ([parking], "can I park in front of a fire hydrant for 5 minutes?", "legal question, not a reservation"),
    ([seats_lic], "what's 17 times 23", "arithmetic, not license seats"),
    ([storehours], "good morning! how's your day going?", "small talk"),
    ([ticket], "explain what DNS is in simple words", "explanation, not a ticket"),
    ([weekly], "recommend a podcast about ancient history", "recommendation"),
    ([transfer, txns], "what's a good savings interest rate these days?", "market information"),
    ([train, hotel], "best time of year to visit iceland?", "travel advice"),
    ([allergen, table], "give me a recipe for vegan lasagna", "recipe"),
    ([pto, leave, colleague, vpn, ticket], "how should I ask my manager for a raise?", "career advice"),
    ([table, allergen, rsvp, parking, showtimes], "ok cool", "acknowledgement"),
    ([transfer, freeze, txns, pto, leave], "summarize the plot of Hamlet in two sentences", "literature summary"),
    ([train, hotel, parking, table, showtimes, rsvp], "what's the weather in bristol right now", "no weather tool"),
    ([workout, weekly, refill, storehours, vetvisit, pto], "which cat breeds shed the least?", "pet trivia, not a booking"),
    ([vpn, ticket, seats_lic, printjob, colleague, pto], "translate 'good night' into portuguese", "translation"),
    ([transfer, freeze, txns, pto, leave, colleague, vpn, ticket], "can you recommend a good book on stoicism?", "book recommendation"),
    ([table, allergen, rsvp, parking, showtimes, train, hotel, buyseats], "how old is the eiffel tower?", "general knowledge"),
]
for i, (fs, q, why) in enumerate(LIVE, 1): add(B(f"li{i}", "live_irrelevance", fs, q, why))

TASKS = T
