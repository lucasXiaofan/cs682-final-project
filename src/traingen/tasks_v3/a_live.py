"""v3 type-A tasks, live style: live_simple 27, live_multiple 78, live_parallel 6, live_parallel_multiple 11. Written by
Claude Code. Real-user wording (lowercase, typos-free but casual), dotted service APIs, distractor functions in *_multiple."""
from ..tasks_v2.helpers import A, G, alt
from .lib import *  # noqa: F403

T = []
add = T.append

# ------------------------------------------------------------------------------------------------ live_simple (27)
LS = [
    (lib_renew, "renew all my library books pls, card 2900 4471 8823", dict(card_number=alt("2900 4471 8823", "290044718823"))),
    (gym_freeze, "pause my gym membership for 2 months, I'm having knee surgery. member id M-40981", dict(member_id="M-40981", months=2)),
    (util_bill, "how much is my latest electric bill? account 77-310-4425", dict(account_number="77-310-4425")),
    (ride_fare, "how much would a ride from 18 Dover St to the central bus station cost",
     dict(pickup="18 Dover St", dropoff=alt("central bus station", "the central bus station", "Central Bus Station"))),
    (food_track, "where's my food?? order FD-30918", dict(order_id="FD-30918")),
    (flight_status, "is KL1342 on time today 2026-12-02?", dict(flight_number="KL1342", date="2026-12-02")),
    (permit, "any update on my parking permit application PP-7731?", dict(application_id="PP-7731")),
    (pothole, "there's a massive pothole at Grant Ave and 5th St, please report it",
     dict(issue="pothole", location=alt("Grant Ave and 5th St", "Grant Ave & 5th St", "Grant Avenue and 5th Street"))),
    (grades, "what grades did i get in Fall 2026? student id 20419983", dict(student_id="20419983", term="Fall 2026")),
    (oncall, "who's on call for the payments team right now", dict(team=alt("payments", "payments team"))),
    (shop_track, "track my package for order 114-9920183-55", dict(order_number="114-9920183-55")),
    (insure_card, "can you email me my insurance card? policy HX-882140", dict(policy_number="HX-882140")),
    (podcast, "follow the podcast Deep Field Notes for me", dict(show="Deep Field Notes")),
    (music_play, "play lo-fi study beats in the kitchen", dict(query=alt("lo-fi study beats", "lo-fi study beats playlist"), speaker="kitchen")),
    (vacuum, "vacuum the hallway and the kitchen on quiet mode", dict(rooms=alt(["hallway", "kitchen"], ["kitchen", "hallway"]), mode="quiet")),
    (thermostat, "set upstairs to 19.5 degrees", dict(zone="upstairs", celsius=19.5)),
    (smart_lock, "lock the back door, I forgot when I left", dict(door="back door", locked=True)),
    (budget, "how much did i spend on groceries in 2026-10?", dict(category="groceries", month="2026-10")),
    (fx, "convert 250 euros to japanese yen", dict(amount=250.0, source_code="EUR", target_code="JPY")),
    (ci_status, "is the pipeline green on acme/checkout-web main?", dict(repo="acme/checkout-web", branch=alt("main", ""))),
    (lib_search, "do you have any audiobooks by Ursula Le Guin", dict(query=alt("Ursula Le Guin", "Le Guin"), format="audiobook")),
    (util_outage, "power is out at 42 Fenwick Road since 18:20", dict(address="42 Fenwick Road", since="18:20")),
    (course_drop, "drop CHEM 101 for me, student 20387741", dict(student_id="20387741", course_code="CHEM 101")),
    (bag_add, "add 1 checked bag to booking QW7T2M", dict(booking_ref="QW7T2M", bags=1)),
    (gym_timetable, "what classes are at the Riverside gym on 2026-12-04", dict(location=alt("Riverside", "Riverside gym"), date="2026-12-04")),
    (price_alert, "tell me when https://shop.example.com/p/espresso-grinder-x9 drops to 199 or less",
     dict(product_url="https://shop.example.com/p/espresso-grinder-x9", target_price=199.0)),
    (vet_rx, "set up auto delivery of Northfield Senior Chicken, 6 kg bag, every 3 weeks",
     dict(brand="Northfield Senior Chicken", bag_kg=6.0, every_weeks=3)),
]
for i, (f, q, v) in enumerate(LS, 1): add(A(f"ls{i}", "live_simple", [f], q, [G(f, **v)]))

# ------------------------------------------------------------------------------------------------ live_multiple (78)
LIB = [lib_hold, lib_renew, lib_search]
GYM = [gym_class, gym_freeze, gym_timetable]
UTIL_S = [util_read, util_bill, util_outage]
RIDE = [ride, ride_fare]
FOOD = [food_order, food_track]
AIR = [flight_status, seat_change, bag_add]
CITY = [dmv, permit, trash, pothole]
CAMPUS = [course_enroll, course_drop, room_book, grades]
DEV = [repo_issue, deploy, ci_status, oncall]
SHOP = [shop_return, shop_track, price_alert]
INS = [insure_claim, insure_card]
MUSIC = [music_play, music_playlist, podcast]
PET = [vet_rx, groom]
FIN = [hr_expense, fx, budget]
HOME = [smart_lock, thermostat, vacuum]

LM = [
    (LIB, "put a hold on The Overstory for me at the Eastgate branch, card 2900 1188 4402",
     G(lib_hold, card_number=alt("2900 1188 4402", "290011884402"), title="The Overstory", branch=alt("Eastgate", "Eastgate branch"))),
    (LIB, "search the catalog for ebooks about sourdough baking", G(lib_search, query=alt("sourdough baking", "sourdough"), format="ebook")),
    (LIB + RIDE, "renew everything on card 2900 6634 1209", G(lib_renew, card_number=alt("2900 6634 1209", "290066341209"))),
    (GYM, "book me into Power Yoga on 2026-12-08 at 07:15, member M-22918",
     G(gym_class, member_id="M-22918", class_name="Power Yoga", date="2026-12-08", time="07:15")),
    (GYM, "only strength classes at Harbor Point on 2026-12-09 please",
     G(gym_timetable, location=alt("Harbor Point", "Harbor Point gym"), date="2026-12-09", category="strength")),
    (GYM + PET, "freeze my membership M-50023 for 3 months, moving abroad for a while", G(gym_freeze, member_id="M-50023", months=3)),
    (UTIL_S, "gas meter says 04815, account 55-902-1177", G(util_read, account_number="55-902-1177", meter="gas", reading=4815)),
    (UTIL_S, "submit electricity reading 23901 for account 55-902-1177", G(util_read, account_number="55-902-1177", meter="electricity", reading=23901)),
    (UTIL_S + HOME, "whole street lost power at 9 Birchwood Close", G(util_outage, address="9 Birchwood Close")),
    (RIDE, "get me an xl ride from the airport terminal 2 to 300 Harbor Blvd, we have 6 people",
     G(ride, pickup=alt("airport terminal 2", "Airport Terminal 2", "terminal 2"), dropoff="300 Harbor Blvd", ride_type="xl")),
    (RIDE + FOOD, "comfort ride from 12 Elm Court to Union Station please",
     G(ride, pickup="12 Elm Court", dropoff="Union Station", ride_type="comfort")),
    (RIDE + AIR, "rough price for a ride from Pier 39 to the Moscone Center?", G(ride_fare, pickup="Pier 39", dropoff="Moscone Center")),
    (FOOD, "order the pad see ew and the spring rolls from Bangkok Corner, 15 percent tip",
     G(food_order, restaurant="Bangkok Corner", items=["pad see ew", "spring rolls"], tip_pct=15)),
    (FOOD + RIDE, "get me a margherita and a caesar salad from Nonna Pia", G(food_order, restaurant="Nonna Pia", items=alt(["margherita", "caesar salad"], ["margherita pizza", "caesar salad"]))),
    (FOOD + SHOP, "status of order FD-55102?", G(food_track, order_id="FD-55102")),
    (AIR, "switch my seat to 22A on booking LK9P0Q", G(seat_change, booking_ref="LK9P0Q", seat="22A")),
    (AIR, "add 2 bags to my booking ZZ81RT", G(bag_add, booking_ref="ZZ81RT", bags=2)),
    (AIR + RIDE, "is BA287 delayed on 2026-12-20?", G(flight_status, flight_number="BA287", date="2026-12-20")),
    (AIR + LIB + MUSIC, "move me to seat 3C please, ref NB55XE", G(seat_change, booking_ref="NB55XE", seat="3C")),
    (CITY, "need a road test appointment at the Westfield office on 2027-01-12",
     G(dmv, office=alt("Westfield", "Westfield office"), service="road test", date="2027-01-12")),
    (CITY, "schedule bulk pickup at 71 Larch Lane on 2026-12-15 for an old mattress and a broken desk",
     G(trash, address="71 Larch Lane", items=alt(["old mattress", "broken desk"], ["mattress", "desk"]), date="2026-12-15")),
    (CITY, "report a broken streetlight at Mercer St and Pine Ave",
     G(pothole, issue="streetlight", location=alt("Mercer St and Pine Ave", "Mercer St & Pine Ave"), )),
    (CITY + UTIL_S, "a tree came down across Holloway Rd near number 88",
     G(pothole, issue="fallen tree", location=alt("Holloway Rd near number 88", "88 Holloway Rd", "Holloway Rd"), note=alt("", "near number 88"))),
    (CITY + HOME, "check my parking permit, PP-9120", G(permit, application_id="PP-9120")),
    (CITY + CAMPUS, "book license renewal at Downtown office for 2026-12-29", G(dmv, office=alt("Downtown", "Downtown office"), service="license renewal", date="2026-12-29")),
    (CAMPUS, "enroll me in BIO 214 section 02, id 20511873", G(course_enroll, student_id="20511873", course_code="BIO 214", section="02")),
    (CAMPUS, "book study room L3-07 for 2 hours from 14:00 on 2026-12-07, student 20511873",
     G(room_book, student_id="20511873", room="L3-07", date="2026-12-07", start="14:00", hours=2)),
    (CAMPUS, "what were my grades in Spring 2026, id 20177420", G(grades, student_id="20177420", term="Spring 2026")),
    (CAMPUS + LIB, "drop HIST 330, i'm 20662091", G(course_drop, student_id="20662091", course_code="HIST 330")),
    (CAMPUS + GYM, "sign me up for MATH 241 section 05, student 20733154", G(course_enroll, student_id="20733154", course_code="MATH 241", section="05")),
    (DEV, "open an issue in acme/mobile-app titled 'Crash on login with SSO', label it bug",
     G(repo_issue, repo="acme/mobile-app", title="Crash on login with SSO", labels=["bug"])),
    (DEV, "deploy release/4.2 of billing-api to staging", G(deploy, service="billing-api", branch="release/4.2", environment="staging")),
    (DEV, "how's CI on the feature/dark-mode branch of acme/web-console",
     G(ci_status, repo="acme/web-console", branch="feature/dark-mode")),
    (DEV, "who's on call for infra", G(oncall, team=alt("infra", "infrastructure"))),
    (DEV + CAMPUS, "ship main of search-indexer to production", G(deploy, service="search-indexer", branch="main", environment="production")),
    (DEV + SHOP, "file an issue on acme/docs: 'Broken link in quickstart', labels docs and good first issue",
     G(repo_issue, repo="acme/docs", title="Broken link in quickstart", labels=alt(["docs", "good first issue"], ["good first issue", "docs"]))),
    (SHOP, "start a return for the hiking boots in order 778-2209, too small",
     G(shop_return, order_number="778-2209", item=alt("hiking boots", "boots"), reason="too small")),
    (SHOP, "return the blender from order 455-1093, it arrived damaged", G(shop_return, order_number="455-1093", item="blender", reason="damaged")),
    (SHOP, "where's my package, order 902-5531", G(shop_track, order_number="902-5531")),
    (SHOP + FIN, "alert me if https://shop.example.com/p/rain-jacket-m goes under 89.99",
     G(price_alert, product_url="https://shop.example.com/p/rain-jacket-m", target_price=89.99)),
    (SHOP + FOOD + RIDE, "they sent me the wrong lamp in order 331-7782, I want to return it",
     G(shop_return, order_number="331-7782", item="lamp", reason="wrong item")),
    (INS, "file a claim on policy HX-552019: hail dented my car roof on 2026-11-28",
     G(insure_claim, policy_number="HX-552019", incident_date="2026-11-28", description=alt("hail dented my car roof", "hail dented the car roof", "hail damage to car roof"))),
    (INS + CITY, "email me the id card for policy AU-301177", G(insure_card, policy_number="AU-301177")),
    (INS + SHOP, "water leak from the upstairs neighbor on 2026-12-01 damaged my ceiling, policy HM-770412, file it",
     G(insure_claim, policy_number="HM-770412", incident_date="2026-12-01", description=alt("water leak from the upstairs neighbor damaged my ceiling", "water leak from upstairs neighbor damaged ceiling", "ceiling water damage from upstairs leak"))),
    (MUSIC, "add Holocene by Bon Iver to my Rainy Day playlist", G(music_playlist, track=alt("Holocene by Bon Iver", "Holocene - Bon Iver", "Holocene"), playlist="Rainy Day")),
    (MUSIC, "shuffle my Road Trip 2026 playlist on the car speaker",
     G(music_play, query=alt("Road Trip 2026", "Road Trip 2026 playlist"), speaker=alt("car", "car speaker"), shuffle=True)),
    (MUSIC + PET, "play the album Blue by Joni Mitchell", G(music_play, query=alt("Blue by Joni Mitchell", "Blue Joni Mitchell", "Blue"))),
    (MUSIC + HOME, "follow the Slow Burn podcast", G(podcast, show="Slow Burn")),
    (PET, "book a full groom for Biscuit on 2026-12-10", G(groom, pet_name="Biscuit", service="full groom", date="2026-12-10")),
    (PET, "nail trim for Olive on 2026-12-03", G(groom, pet_name="Olive", service="nail trim", date="2026-12-03")),
    (PET + SHOP, "auto order Coastline Grain-Free Salmon, the 2.5 kg bag", G(vet_rx, brand="Coastline Grain-Free Salmon", bag_kg=2.5)),
    (FIN, "submit 86.40 USD of team lunch as a meals expense", G(hr_expense, amount=86.4, currency="USD", category="meals", note=alt("", "team lunch"))),
    (FIN, "expense 1240 EUR for the conference flight, travel",
     G(hr_expense, amount=1240.0, currency="EUR", category="travel", note=alt("", "conference flight"))),
    (FIN, "what's 1800 swiss francs in us dollars", G(fx, amount=1800.0, source_code="CHF", target_code="USD")),
    (FIN + SHOP, "how much went on dining out in 2026-11?", G(budget, category=alt("dining out", "dining"), month="2026-11")),
    (FIN + INS + CITY, "turn 50000 yen into british pounds", G(fx, amount=50000.0, source_code="JPY", target_code="GBP")),
    (HOME, "unlock the garage side door for the plumber", G(smart_lock, door=alt("garage side door", "garage side"), locked=False)),
    (HOME, "set downstairs to 21", G(thermostat, zone="downstairs", celsius=21.0)),
    (HOME, "max vacuum in the living room after the party", G(vacuum, rooms=["living room"], mode="max")),
    (HOME + MUSIC, "turn the nursery down to 18.5", G(thermostat, zone="nursery", celsius=18.5)),
    (HOME + UTIL_S + CITY, "lock the front door", G(smart_lock, door="front door", locked=True)),
    (LIB + CAMPUS + MUSIC, "is there a dvd of Spirited Away in the catalog?", G(lib_search, query="Spirited Away", format="dvd")),
    (GYM + FIN + HOME, "pause membership M-61200 for 1 month", G(gym_freeze, member_id="M-61200", months=1)),
    (UTIL_S + FIN, "latest water bill for account 40-118-7720 please", G(util_bill, account_number="40-118-7720")),
    (RIDE + AIR + FOOD, "standard ride from 5 Quay St to the ferry terminal", G(ride, pickup="5 Quay St", dropoff=alt("the ferry terminal", "ferry terminal"), ride_type=alt("standard", ""))),
    (AIR + FIN + INS, "flight status for UA902 on 2026-12-23", G(flight_status, flight_number="UA902", date="2026-12-23")),
    (CITY + DEV + SHOP, "graffiti on the underpass at Kemp Rd, report it", G(pothole, issue="graffiti", location=alt("Kemp Rd underpass", "the underpass at Kemp Rd", "Kemp Rd"), note=alt("", "underpass"))),
    (CAMPUS + DEV + MUSIC, "book room G1-12 on 2026-12-14 from 10:00 for 3 hours, student 20844017",
     G(room_book, student_id="20844017", room="G1-12", date="2026-12-14", start="10:00", hours=3)),
    (DEV + INS + PET, "who is on call for the mobile team", G(oncall, team=alt("mobile", "mobile team"))),
    (SHOP + LIB + GYM, "track order 660-0045", G(shop_track, order_number="660-0045")),
    (PET + HOME + MUSIC, "bath for Pepper on 2026-12-19", G(groom, pet_name="Pepper", service="bath", date="2026-12-19")),
    (FIN + DEV + CAMPUS, "submit 349 GBP for the data course as training, note 'Spark fundamentals'",
     G(hr_expense, amount=349.0, currency="GBP", category="training", note="Spark fundamentals")),
    (HOME + PET + UTIL_S, "vacuum the bedroom, office and hallway", G(vacuum, rooms=alt(["bedroom", "office", "hallway"], ["bedroom", "hallway", "office"])) ),
    (MUSIC + SHOP + FOOD, "add Clair de Lune by Debussy to Sleep Sounds", G(music_playlist, track=alt("Clair de Lune by Debussy", "Clair de Lune - Debussy", "Clair de Lune"), playlist="Sleep Sounds")),
    (INS + AIR + RIDE, "bike was stolen from my porch on 2026-11-30, policy HM-118803, file a claim",
     G(insure_claim, policy_number="HM-118803", incident_date="2026-11-30", description=alt("bike was stolen from my porch", "bike stolen from porch", "stolen bike from porch"))),
    (LIB + GYM + CITY + CAMPUS, "hold Braiding Sweetgrass at Northside, card 2900 3310 7756",
     G(lib_hold, card_number=alt("2900 3310 7756", "290033107756"), title="Braiding Sweetgrass", branch=alt("Northside", "Northside branch"))),
    (UTIL_S + CITY + HOME + FIN, "electric meter reading 51207, account 61-440-2093", G(util_read, account_number="61-440-2093", meter="electricity", reading=51207)),
    (DEV + SHOP + INS + PET, "deploy hotfix/cart-total of checkout-api to production", G(deploy, service="checkout-api", branch="hotfix/cart-total", environment="production")),
]
for i, (fs, q, g) in enumerate(LM, 1): add(A(f"lm{i}", "live_multiple", fs, q, [g]))

# ------------------------------------------------------------------------------------------------ live_parallel (6)
LP = [
    (flight_status, "check KL1342 and KL1343 for 2026-12-02", [dict(flight_number="KL1342", date="2026-12-02"), dict(flight_number="KL1343", date="2026-12-02")]),
    (fx, "convert 100 usd to eur and 100 usd to gbp", [dict(amount=100.0, source_code="USD", target_code="EUR"), dict(amount=100.0, source_code="USD", target_code="GBP")]),
    (oncall, "who's on call for payments and for search", [dict(team=alt("payments", "payments team")), dict(team=alt("search", "search team"))]),
    (shop_track, "track orders 220-1180 and 220-1194", [dict(order_number="220-1180"), dict(order_number="220-1194")]),
    (budget, "groceries spend for 2026-09, 2026-10 and 2026-11",
     [dict(category="groceries", month="2026-09"), dict(category="groceries", month="2026-10"), dict(category="groceries", month="2026-11")]),
    (thermostat, "set upstairs to 18 and downstairs to 20.5", [dict(zone="upstairs", celsius=18.0), dict(zone="downstairs", celsius=20.5)]),
]
for i, (f, q, vs) in enumerate(LP, 1): add(A(f"lp{i}", "live_parallel", [f], q, [G(f, **v) for v in vs]))

# ------------------------------------------------------------------------------------------------ live_parallel_multiple (11)
LPM = [
    (AIR + RIDE, "status of DL44 on 2026-12-21 and a fare estimate from 1 Main St to the airport",
     [G(flight_status, flight_number="DL44", date="2026-12-21"), G(ride_fare, pickup="1 Main St", dropoff=alt("the airport", "airport"))]),
    (HOME + MUSIC, "lock the front door and play my Bedtime playlist in the bedroom",
     [G(smart_lock, door="front door", locked=True), G(music_play, query=alt("Bedtime", "Bedtime playlist"), speaker="bedroom")]),
    (CAMPUS + LIB, "drop ECON 101 and renew my library loans, student 20990012, card 2900 7713 0045",
     [G(course_drop, student_id="20990012", course_code="ECON 101"), G(lib_renew, card_number=alt("2900 7713 0045", "290077130045"))]),
    (DEV, "check CI for acme/api main and tell me who's on call for api",
     [G(ci_status, repo="acme/api", branch=alt("main", "")), G(oncall, team=alt("api", "api team"))]),
    (FIN + SHOP, "expense 42.10 USD meals and start a return of the headphones from order 501-3388, no longer needed",
     [G(hr_expense, amount=42.1, currency="USD", category="meals"), G(shop_return, order_number="501-3388", item="headphones", reason="no longer needed")]),
    (PET + GYM, "groom Mochi with a bath on 2026-12-12 and book me Spin at 18:00 that day, member M-33087",
     [G(groom, pet_name="Mochi", service="bath", date="2026-12-12"), G(gym_class, member_id="M-33087", class_name="Spin", date="2026-12-12", time="18:00")]),
    (UTIL_S + CITY, "report outage at 3 Cedar Way and a pothole outside the same address",
     [G(util_outage, address="3 Cedar Way"), G(pothole, issue="pothole", location=alt("3 Cedar Way", "outside 3 Cedar Way"))]),
    (AIR + FOOD, "add a bag to booking HH2K9L and order a poke bowl from Aloha Bowls",
     [G(bag_add, booking_ref="HH2K9L", bags=1), G(food_order, restaurant="Aloha Bowls", items=["poke bowl"])]),
    (INS + HOME, "email me the card for policy AU-990215 and set the office zone to 22",
     [G(insure_card, policy_number="AU-990215"), G(thermostat, zone="office", celsius=22.0)]),
    (DEV + CAMPUS, "deploy main of grades-service to staging and show my Fall 2026 grades, id 20118803",
     [G(deploy, service="grades-service", branch="main", environment="staging"), G(grades, student_id="20118803", term="Fall 2026")]),
    (MUSIC + LIB, "follow the podcast Hidden Brain and place a hold on Piranesi at Westbrook, card 2900 5521 9903",
     [G(podcast, show="Hidden Brain"), G(lib_hold, card_number=alt("2900 5521 9903", "290055219903"), title="Piranesi", branch=alt("Westbrook", "Westbrook branch"))]),
]
for i, (fs, q, gold) in enumerate(LPM, 1): add(A(f"lpm{i}", "live_parallel_multiple", fs, q, gold))

TASKS = T
