"""84 hand-written type-A tasks (a call is the answer). Written by Claude Code; gold built with helpers.G.
Shapes follow BFCL's own per-category distribution (functions offered / calls needed)."""
from .helpers import A, G, alt
from .lib import *  # noqa: F403

printjob["parameters"]["properties"]["options"]["properties"] = {
    "copies": {"type": "integer", "description": "Number of copies."},
    "duplex": {"type": "boolean", "description": "Print on both sides."}}

T = []
add = T.append

# ------------------------------------------------------------------------------------------------ simple_python (6)
add(A("sp1", "simple_python", [kiln], "Make a firing schedule for porcelain pieces going to cone 10 with two layers of glaze.",
      [G(kiln, cone=10, clay_body="porcelain", glaze_count=2)]))
add(A("sp2", "simple_python", [tank], "How many fish that grow to 4.5 cm can live in a 120 liter planted aquarium?",
      [G(tank, volume_liters=120.0, fish_length_cm=4.5, planted=True)]))
add(A("sp3", "simple_python", [elo], "What is the expected score of a 1840-rated player facing an opponent rated 2015?",
      [G(elo, rating_a=1840, rating_b=2015)]))
add(A("sp4", "simple_python", [rain], "Estimate the rainwater a 64 square meter roof collects from 22 mm of rain.",
      [G(rain, roof_area_m2=64.0, rainfall_mm=22.0)]))
add(A("sp5", "simple_python", [dew], "Find the dew point when the air is 27.5 degrees Celsius at 68 percent relative humidity.",
      [G(dew, temp_c=27.5, relative_humidity_pct=68.0)]))
add(A("sp6", "simple_python", [payoff], "How many months will it take to clear a 4300 dollar card balance at 19.9% APR if I pay 250 a month?",
      [G(payoff, balance=4300.0, apr_pct=19.9, monthly_payment=250.0)]))

# ------------------------------------------------------------------------------------------------ multiple (2)
add(A("mu1", "multiple", [brew, caffeine, sleep], "I had 180 mg of caffeine three hours ago. How much of it is still in my body?",
      [G(caffeine, mg=180.0, hours_elapsed=3.0)]))
add(A("mu2", "multiple", [paint, tiles, rain], "How many 30 cm square tiles do I need for a kitchen floor that is 4.2 m long and 3.6 m wide?",
      [G(tiles, floor_length_m=4.2, floor_width_m=3.6, tile_cm=30)]))

# ------------------------------------------------------------------------------------------------ parallel (21)
add(A("pa1", "parallel", [dew], "I logged two readings on my balcony today: in the morning it was 14 degrees Celsius with 91 percent humidity, and at noon "
      "it was 23.5 degrees with 52 percent humidity. Work out the dew point for each reading so I can see when condensation was likely.",
      [G(dew, temp_c=14.0, relative_humidity_pct=91.0), G(dew, temp_c=23.5, relative_humidity_pct=52.0)]))
add(A("pa2", "parallel", [elo], "Our club ladder has two matches tonight. Give me the expected score for a 1420 player against a 1675 player, and for "
      "a 2210 player against a 2188 player, using Elo.",
      [G(elo, rating_a=1420, rating_b=1675), G(elo, rating_a=2210, rating_b=2188)]))
add(A("pa3", "parallel", [trail], "I'm choosing a hike for Saturday. Estimate the time at a relaxed pace for three options: the 9.5 km ridge loop "
      "with 640 m of ascent, the 14 km lake trail with 310 m of ascent, and the 6.2 km summit path with 880 m of ascent.",
      [G(trail, distance_km=9.5, ascent_m=640, pace="relaxed"), G(trail, distance_km=14.0, ascent_m=310, pace="relaxed"),
       G(trail, distance_km=6.2, ascent_m=880, pace="relaxed")]))
add(A("pa4", "parallel", [commute], "Compare the weekly CO2 of two ways I could get to work four days a week: driving a car for a 38 km round trip, "
      "or taking the train for the same 38 km.",
      [G(commute, mode="car", km_per_day=38.0, days_per_week=4), G(commute, mode="train", km_per_day=38.0, days_per_week=4)]))
add(A("pa5", "parallel", [scale], "My stew recipe serves 4 but I'm cooking for 10. Scale these three ingredients for me: 600 g of beef, "
      "2.5 cups of stock, and 3 tbsp of tomato paste.",
      [G(scale, amount=600.0, unit="g", servings_from=4, servings_to=10), G(scale, amount=2.5, unit="cup", servings_from=4, servings_to=10),
       G(scale, amount=3.0, unit="tbsp", servings_from=4, servings_to=10)]))
add(A("pa6", "parallel", [transpose], "Our singer wants two songs lower. Transpose the progression Em, C, G, D down 2 semitones, and the progression "
      "A, E, F#m, D down 3 semitones, spelling with flats for both.",
      [G(transpose, chords=["Em", "C", "G", "D"], semitones=-2, prefer_flats=True),
       G(transpose, chords=["A", "E", "F#m", "D"], semitones=-3, prefer_flats=True)]))
add(A("pa7", "parallel", [moon], "We are planning two night-sky photo trips from New Zealand, in the southern hemisphere. What will the moon "
      "phase be on 2026-12-19 and on 2027-01-08?",
      [G(moon, date="2026-12-19", hemisphere="south"), G(moon, date="2027-01-08", hemisphere="south")]))
add(A("pa8", "parallel", [solar], "Estimate the daily output for two roof setups: twelve 410 W panels with 4.8 sun hours, and eighteen 365 W panels "
      "with 3.9 sun hours. Use the default losses for both.",
      [G(solar, panel_watts=410, panel_count=12, sun_hours=4.8), G(solar, panel_watts=365, panel_count=18, sun_hours=3.9)]))
add(A("pa9", "parallel", [frost], "My cousins garden in three places and asked me when the frost dates are. Look them up for postal code 59718 "
      "in the US, for V8W 1N4 in Canada (CA), and for 3012 in Switzerland (CH).",
      [G(frost, postal_code="59718", country=alt("", "US")), G(frost, postal_code="V8W 1N4", country="CA"),
       G(frost, postal_code="3012", country="CH")]))
add(A("pa10", "parallel", [tide], "I want to launch my kayak where the water is at least 1.6 m. Check the tide windows at Port Ellery harbor for "
      "2026-08-14 and again for 2026-08-15.",
      [G(tide, harbor="Port Ellery", date="2026-08-14", min_height_m=1.6), G(tide, harbor="Port Ellery", date="2026-08-15", min_height_m=1.6)]))
add(A("pa11", "parallel", [kiln], "I have two loads to fire this week. One is stoneware mugs to cone 6 with three glaze layers, and the other "
      "is earthenware planters to cone 4 with no glaze at all. Give me a schedule for each.",
      [G(kiln, cone=6, clay_body="stoneware", glaze_count=3), G(kiln, cone=4, clay_body="earthenware", glaze_count=0)]))
add(A("pa12", "parallel", [tank], "Check stocking for two unplanted tanks I own: the 75 liter one with fish that reach 6 cm, and the 200 liter "
      "one with fish that reach 11.5 cm.",
      [G(tank, volume_liters=75.0, fish_length_cm=6.0, planted=alt("", False)),
       G(tank, volume_liters=200.0, fish_length_cm=11.5, planted=alt("", False))]))
add(A("pa13", "parallel", [starter], "I keep two starters. Feed the 40 g rye one at 1:5:5 with rye flour, and the 25 g white one at 1:2:2 "
      "with white flour. How much flour and water does each need?",
      [G(starter, starter_grams=40.0, ratio="1:5:5", flour="rye"), G(starter, starter_grams=25.0, ratio="1:2:2", flour=alt("white", ""))]))
add(A("pa14", "parallel", [parcel], "I'm sending three gifts by economy shipping: a 2.3 kg box of 40 by 30 by 20 cm to Portugal, a 0.8 kg box "
      "of 25 by 20 by 10 cm to Japan, and a 5.1 kg box of 50 by 40 by 35 cm to Chile. Quote each one.",
      [G(parcel, weight_kg=2.3, length_cm=40, width_cm=30, height_cm=20, destination_country="Portugal", service=alt("economy", "")),
       G(parcel, weight_kg=0.8, length_cm=25, width_cm=20, height_cm=10, destination_country="Japan", service=alt("economy", "")),
       G(parcel, weight_kg=5.1, length_cm=50, width_cm=40, height_cm=35, destination_country="Chile", service=alt("economy", ""))]))
add(A("pa15", "parallel", [caffeine], "I drink a 95 mg coffee at 7 am and a 160 mg energy drink at 1 pm. By 10 pm that's 15 hours after the "
      "coffee and 9 hours after the energy drink. How much caffeine is left from each one?",
      [G(caffeine, mg=95.0, hours_elapsed=15.0), G(caffeine, mg=160.0, hours_elapsed=9.0)]))
add(A("pa16", "parallel", [knit], "My swatch shows 22 stitches per 10 cm. How many stitches should I cast on for a 48 cm sweater front and for "
      "a 19 cm sleeve cuff?",
      [G(knit, target_width_cm=48.0, stitches_per_10cm=22.0), G(knit, target_width_cm=19.0, stitches_per_10cm=22.0)]))
add(A("pa17", "parallel", [paint], "We're painting three rooms with one coat each: the hallway is 31 m2, the study 42.5 m2 and the nursery 27 m2. "
      "How many cans do we need for each room?",
      [G(paint, wall_area_m2=31.0, coats=1), G(paint, wall_area_m2=42.5, coats=1), G(paint, wall_area_m2=27.0, coats=1)]))
add(A("pa18", "parallel", [grade], "Work out two weighted grades for me. In chemistry I scored 78, 91 and 85 with weights 0.2, 0.3 and 0.5. "
      "In history I scored 88 and 72 with weights 0.6 and 0.4.",
      [G(grade, scores=[78, 91, 85], weights=[0.2, 0.3, 0.5]), G(grade, scores=[88, 72], weights=[0.6, 0.4])]))
add(A("pa19", "parallel", [seeds], "I have one raised bed that is 240 cm by 90 cm. How many plants fit if I fill it with garlic, with "
      "lettuce, or with bush beans? Give me the plan for each crop.",
      [G(seeds, crop="garlic", bed_length_cm=240, bed_width_cm=90), G(seeds, crop="lettuce", bed_length_cm=240, bed_width_cm=90),
       G(seeds, crop=alt("bush beans", "bush bean"), bed_length_cm=240, bed_width_cm=90)]))
add(A("pa20", "parallel", [payoff], "I have four debts and pay a fixed amount on each: the store card has 1250 at 26.4% APR and I pay 90 a month; "
      "the car loan has 8900 at 6.1% and I pay 310; the student loan has 15400 at 4.5% and I pay 180; and the medical bill has 2100 at "
      "0% and I pay 75. How many months is each one?",
      [G(payoff, balance=1250.0, apr_pct=26.4, monthly_payment=90.0), G(payoff, balance=8900.0, apr_pct=6.1, monthly_payment=310.0),
       G(payoff, balance=15400.0, apr_pct=4.5, monthly_payment=180.0), G(payoff, balance=2100.0, apr_pct=0.0, monthly_payment=75.0)]))
add(A("pa21", "parallel", [brew], "For a tasting I'm brewing five coffees side by side: 18 g as espresso, 30 g as pour over, 55 g in the "
      "french press, 100 g as cold brew, and 22 g as pour over. How much water does each need?",
      [G(brew, coffee_grams=18.0, method="espresso"), G(brew, coffee_grams=30.0, method="pour over"),
       G(brew, coffee_grams=55.0, method="french press"), G(brew, coffee_grams=100.0, method="cold brew"),
       G(brew, coffee_grams=22.0, method="pour over")]))

# ------------------------------------------------------------------------------------------------ parallel_multiple (25)
add(A("pm1", "parallel_multiple", [rain, tiles], "We're redoing the garden shed this spring. The shed roof is 9.5 square meters, and last night we "
      "had 31 mm of rain, so tell me how much water the barrel could have caught. Inside, the shed floor measures 2.8 m by 2.4 m and I "
      "want 40 cm square tiles; how many tiles should I buy with the usual waste allowance?",
      [G(rain, roof_area_m2=9.5, rainfall_mm=31.0), G(tiles, floor_length_m=2.8, floor_width_m=2.4, tile_cm=40)]))
add(A("pm2", "parallel_multiple", [elo, sleep], "Big day tomorrow: I play a rated chess game at 9 am and need to be sharp. My rating is 1755 and "
      "my opponent's is 1912, so first tell me my expected score. Then, if I fall asleep at 23:15 tonight, what wake-up times would "
      "give me complete sleep cycles? Use the default number of cycles.",
      [G(elo, rating_a=1755, rating_b=1912), G(sleep, bedtime="23:15")]))
add(A("pm3", "parallel_multiple", [cadence, trail], "Training plan check. On the road bike I ride a 50-tooth chainring with a 17-tooth cog at 88 rpm; "
      "what speed is that with the default wheel? And on Sunday I'm walking an 11.3 km trail with 520 m of climbing at a fast pace; "
      "how long should that take me?",
      [G(cadence, chainring_teeth=50, cog_teeth=17, cadence_rpm=88), G(trail, distance_km=11.3, ascent_m=520, pace="fast")]))
add(A("pm4", "parallel_multiple", [petdose, tank], "Two pet questions from our house. Our cat Biscuit weighs 4.6 kg and the vet mentioned "
      "gabapentin; what's the standard dose for her weight? Also, my son wants to add fish that grow to 3 cm to his 54 liter planted "
      "tank. How many would that tank hold?",
      [G(petdose, drug="gabapentin", weight_kg=4.6, species="cat"), G(tank, volume_liters=54.0, fish_length_cm=3.0, planted=True)]))
add(A("pm5", "parallel_multiple", [moon, tide], "I'm planning a night fishing trip on 2026-10-26. What's the moon phase that night (we're in "
      "the northern hemisphere)? And at Gull Rock harbor on the same date, when is the water above 2.2 meters?",
      [G(moon, date="2026-10-26", hemisphere=alt("north", "")), G(tide, harbor="Gull Rock", date="2026-10-26", min_height_m=2.2)]))
add(A("pm6", "parallel_multiple", [scale, starter], "Baking marathon this weekend. My focaccia recipe uses 750 g of flour for 6 servings and I "
      "need 15 servings, so scale that. Also my 60 g whole wheat starter needs feeding at 1:3:3 with whole wheat flour; how much flour "
      "and water is that?",
      [G(scale, amount=750.0, unit="g", servings_from=6, servings_to=15), G(starter, starter_grams=60.0, ratio="1:3:3", flour="whole wheat")]))
add(A("pm7", "parallel_multiple", [solar, commute], "I'm writing a short green-living report for my building. Estimate the daily output of "
      "twenty 430 W panels at 5.2 sun hours with 11 percent losses, and also the weekly CO2 of a resident who takes the bus 24 km a day, "
      "three days a week.",
      [G(solar, panel_watts=430, panel_count=20, sun_hours=5.2, loss_pct=11.0), G(commute, mode="bus", km_per_day=24.0, days_per_week=3)]))
add(A("pm8", "parallel_multiple", [grade, payoff], "Finance and school check-in for my daughter. Her semester scores were 92, 81 and 88 with "
      "weights 0.25, 0.25 and 0.5, so compute the weighted grade. And her first credit card has 640 on it at 22.9% APR; if she pays 60 a "
      "month, how many months until it's gone?",
      [G(grade, scores=[92, 81, 88], weights=[0.25, 0.25, 0.5]), G(payoff, balance=640.0, apr_pct=22.9, monthly_payment=60.0)]))
add(A("pm9", "parallel_multiple", [paint, tiles], "Bathroom remodel numbers, please. The walls come to 18.4 m2 and I'll do three coats with paint "
      "that covers 12 m2 per liter in 1 liter cans; how many cans? Then the floor: 2.1 m by 1.7 m with 20 cm tiles and 15 percent "
      "waste, because the room has odd corners. And separately, the laundry floor is 1.8 m by 1.5 m with the same 20 cm tiles and "
      "default waste.",
      [G(paint, wall_area_m2=18.4, coats=3, coverage_m2_per_liter=12.0, can_size_liters=1.0),
       G(tiles, floor_length_m=2.1, floor_width_m=1.7, tile_cm=20, waste_pct=15.0),
       G(tiles, floor_length_m=1.8, floor_width_m=1.5, tile_cm=20)]))
add(A("pm10", "parallel_multiple", [kiln, dew], "My studio kiln room gets damp. Today the room is 19 degrees Celsius at 74 percent humidity, and "
      "yesterday it was 21 degrees at 66 percent; give me the dew point for both days. Then make a firing schedule for a stoneware "
      "load going to cone 6 with two glaze layers, and one for porcelain test tiles to cone 10 with a single glaze layer.",
      [G(dew, temp_c=19.0, relative_humidity_pct=74.0), G(dew, temp_c=21.0, relative_humidity_pct=66.0),
       G(kiln, cone=6, clay_body="stoneware", glaze_count=2), G(kiln, cone=10, clay_body="porcelain", glaze_count=alt(1, ""))]))
add(A("pm11", "parallel_multiple", [transpose, elo], "Two quick things for my evening. Our band needs the progression D, Bm, G, A moved up 5 "
      "semitones. Then, for the chess club newsletter, compute the expected scores for these pairings: 1610 against 1588, 1990 "
      "against 2340, 1205 against 1460, and 1777 against 1777.",
      [G(transpose, chords=["D", "Bm", "G", "A"], semitones=5),
       G(elo, rating_a=1610, rating_b=1588), G(elo, rating_a=1990, rating_b=2340), G(elo, rating_a=1205, rating_b=1460),
       G(elo, rating_a=1777, rating_b=1777)]))
add(A("pm12", "parallel_multiple", [brew, caffeine, sleep], "I'm trying to fix my sleep. If I fall asleep at 00:30, what wake times give "
      "me 4 full cycles? I also want to know how much of the 210 mg of caffeine I had 6 hours ago is left.",
      [G(sleep, bedtime="00:30", cycles=4), G(caffeine, mg=210.0, hours_elapsed=6.0)]))
add(A("pm13", "parallel_multiple", [frost, seeds, rain], "Setting up a new allotment at postal code 97330 in the US. First, look up the frost "
      "dates there. Then plan a 300 cm by 120 cm bed of onions, and a second bed of 180 cm by 60 cm with spinach. The shed next to it "
      "has a 7 square meter roof; how much water would 18 mm of rain give us?",
      [G(frost, postal_code="97330", country=alt("US", "")), G(seeds, crop=alt("onions", "onion"), bed_length_cm=300, bed_width_cm=120),
       G(seeds, crop="spinach", bed_length_cm=180, bed_width_cm=60), G(rain, roof_area_m2=7.0, rainfall_mm=18.0)]))
add(A("pm14", "parallel_multiple", [parcel, scale, moon], "Holiday prep. I'm mailing a 3.4 kg box of 45 by 35 by 25 cm to Ireland by express. "
      "My cookie recipe makes 24 servings and uses 340 g of butter; I need 60 servings, so scale the butter. And what will the moon "
      "look like on 2026-12-24 in the northern hemisphere?",
      [G(parcel, weight_kg=3.4, length_cm=45, width_cm=35, height_cm=25, destination_country="Ireland", service="express"),
       G(scale, amount=340.0, unit="g", servings_from=24, servings_to=60), G(moon, date="2026-12-24", hemisphere=alt("north", ""))]))
add(A("pm15", "parallel_multiple", [knit, grade, sleep], "Busy student week. I'm knitting a 56 cm wide scarf at 18 stitches per 10 cm, so "
      "how many stitches should I cast on? My lab grade has scores 70 and 95 with weights 0.25 and 0.75; what's the weighted result? And "
      "if I'm asleep by 22:45, what are my wake times for 6 cycles?",
      [G(knit, target_width_cm=56.0, stitches_per_10cm=18.0), G(grade, scores=[70, 95], weights=[0.25, 0.75]),
       G(sleep, bedtime="22:45", cycles=6)]))
add(A("pm16", "parallel_multiple", [cadence, commute, solar], "Our office is comparing commute options. An e-bike commuter rides 16 km a "
      "day, five days a week; what are the weekly emissions? On her other bike she runs a 44-tooth chainring and a 15-tooth cog at "
      "80 rpm with 2096 mm wheels; how fast is that? And what would eight 400 W panels on the bike shed make with 4.1 sun hours?",
      [G(commute, mode="ebike", km_per_day=16.0, days_per_week=alt(5, "")), G(cadence, chainring_teeth=44, cog_teeth=15, cadence_rpm=80, wheel_circumference_mm=2096),
       G(solar, panel_watts=400, panel_count=8, sun_hours=4.1)]))
add(A("pm17", "parallel_multiple", [petdose, tank, dew], "Pet-sitting for my neighbor. Her rabbit Clover weighs 2.1 kg and needs meloxicam; "
      "what's the dose? The fish room is 26 degrees at 80 percent humidity, so what's the dew point? And can her 160 liter tank "
      "take fish that grow to 8 cm (it is not planted)?",
      [G(petdose, drug="meloxicam", weight_kg=2.1, species="rabbit"), G(dew, temp_c=26.0, relative_humidity_pct=80.0),
       G(tank, volume_liters=160.0, fish_length_cm=8.0, planted=alt(False, ""))]))
add(A("pm18", "parallel_multiple", [trail, moon, tide], "Coastal trek planning for 2027-03-20. Estimate the time for the 17.5 km cliff "
      "path with 950 m of ascent at a steady pace. Check the moon phase that date for the northern hemisphere, and the tide window "
      "above 0.8 m at Harrow Point harbor so we can cross the causeway.",
      [G(trail, distance_km=17.5, ascent_m=950, pace=alt("steady", "")), G(moon, date="2027-03-20", hemisphere=alt("north", "")),
       G(tide, harbor="Harrow Point", date="2027-03-20", min_height_m=0.8)]))
add(A("pm19", "parallel_multiple", [brew, scale, starter], "Brunch for a crowd. I'll brew 120 g of coffee in french presses; how much water? "
      "My pancake recipe serves 4 with 2 cups of milk and I need 14 servings, so scale the milk. And feed my 30 g starter 1:4:4 with "
      "white flour so it's ready.",
      [G(brew, coffee_grams=120.0, method="french press"), G(scale, amount=2.0, unit=alt("cups", "cup"), servings_from=4, servings_to=14),
       G(starter, starter_grams=30.0, ratio="1:4:4", flour=alt("white", ""))]))
add(A("pm20", "parallel_multiple", [paint, rain, solar], "Our school wants to green the gym roof. It has 410 square meters of roof; how much "
      "rainwater from a 12 mm shower with a 0.9 runoff coefficient? Forty 380 W panels with 4.4 sun hours: what's the daily output? "
      "And the inside walls total 620 m2 for two coats; how many 10 liter cans with the default coverage?",
      [G(rain, roof_area_m2=410.0, rainfall_mm=12.0, runoff_coefficient=0.9), G(solar, panel_watts=380, panel_count=40, sun_hours=4.4),
       G(paint, wall_area_m2=620.0, coats=alt(2, ""), can_size_liters=10.0)]))
add(A("pm21", "parallel_multiple", [elo, grade, payoff], "Year-end numbers for the chess club treasurer. Expected score of our 2045 champion "
      "against the visiting 2130 player. The coaching course had test scores 66, 74 and 90 weighted 0.2, 0.4 and 0.4; what is the weighted "
      "grade? And our club loan has 3600 left at 7.5% APR paid at 150 a month; how many months remain?",
      [G(elo, rating_a=2045, rating_b=2130), G(grade, scores=[66, 74, 90], weights=[0.2, 0.4, 0.4]),
       G(payoff, balance=3600.0, apr_pct=7.5, monthly_payment=150.0)]))
add(A("pm22", "parallel_multiple", [kiln, parcel, tiles], "Pottery business errands. Make a schedule for an earthenware batch to cone 2 with "
      "one glaze layer. Quote express shipping for a 6.8 kg crate of 60 by 40 by 40 cm to Canada. And how many 15 cm tiles for "
      "a 1.2 m by 0.9 m display plinth with 5% waste?",
      [G(kiln, cone=2, clay_body="earthenware", glaze_count=alt(1, "")),
       G(parcel, weight_kg=6.8, length_cm=60, width_cm=40, height_cm=40, destination_country="Canada", service="express"),
       G(tiles, floor_length_m=1.2, floor_width_m=0.9, tile_cm=15, waste_pct=5.0)]))
add(A("pm23", "parallel_multiple", [cadence, trail, commute, sleep], "Planning a mixed adventure weekend. Saturday I'll cycle with a 34-tooth "
      "chainring and a 21-tooth cog at 75 rpm on the default wheel; what speed is that? Sunday morning is a 7.8 km hike with 410 m "
      "of ascent at a relaxed pace. I also want the weekly emissions of my usual car commute of 52 km a day, 5 days a week. And if "
      "I'm asleep at 21:50 on Friday, when should I wake for 5 cycles?",
      [G(cadence, chainring_teeth=34, cog_teeth=21, cadence_rpm=75), G(trail, distance_km=7.8, ascent_m=410, pace="relaxed"),
       G(commute, mode="car", km_per_day=52.0, days_per_week=alt(5, "")), G(sleep, bedtime="21:50", cycles=alt(5, ""))]))
add(A("pm24", "parallel_multiple", [tank, petdose, dew, rain], "Animal shelter maintenance list. The lobby aquarium holds 300 liters, is "
      "planted, and the fish grow to 9 cm; how many can it hold? A 31 kg dog needs carprofen; what's the dose? The kennel is 24 "
      "degrees at 85 percent humidity; what's the dew point? And the kennel roof of 55 square meters got 9 mm of rain; how much could "
      "we collect?",
      [G(tank, volume_liters=300.0, fish_length_cm=9.0, planted=True), G(petdose, drug="carprofen", weight_kg=31.0, species="dog"),
       G(dew, temp_c=24.0, relative_humidity_pct=85.0), G(rain, roof_area_m2=55.0, rainfall_mm=9.0)]))
add(A("pm25", "parallel_multiple", [knit, transpose, scale, moon], "Getting ready for our folk-music retreat. I need the cast-on for a 40 cm "
      "hat band at 26 stitches per 10 cm. Transpose G, C, D, Em up 2 semitones. My soup serves 8 with 1.5 kg of squash and we'll be "
      "20 people, so scale the squash. And what's the moon phase on 2026-09-26 in the north, for the campfire night?",
      [G(knit, target_width_cm=40.0, stitches_per_10cm=26.0), G(transpose, chords=["G", "C", "D", "Em"], semitones=2),
       G(scale, amount=1.5, unit="kg", servings_from=8, servings_to=20), G(moon, date="2026-09-26", hemisphere=alt("north", ""))]))

# ------------------------------------------------------------------------------------------------ live_simple (7)
add(A("ls1", "live_simple", [vpn], "hey my laptop vpn keeps failing auth, can you reset the token for me? username is okafor.d",
      [G(vpn, username="okafor.d", device="laptop")]))
add(A("ls2", "live_simple", [pto], "how many vacation hours do i have left? my employee id is E-30982",
      [G(pto, employee_id="E-30982")]))
add(A("ls3", "live_simple", [freeze], "I think I left my card at the climbing gym, it ends in 4471. Please freeze it, it's lost.",
      [G(freeze, card_last4="4471", reason="lost")]))
add(A("ls4", "live_simple", [refill], "need a refill on rx 7730-1182 please, i'll pick it up at the Maple Ave store",
      [G(refill, rx_number="7730-1182", pickup_store=alt("Maple Ave", "Maple Avenue", "Maple Ave store"))]))
add(A("ls5", "live_simple", [workout], "log 45 min of rowing for today, it was hard",
      [G(workout, activity="rowing", minutes=45, intensity="hard")]))
add(A("ls6", "live_simple", [seats_lic], "do we still have free seats for Figment Studio? the design intern starts monday",
      [G(seats_lic, product="Figment Studio")]))
add(A("ls7", "live_simple", [storehours], "is the pharmacy on Linden Street open late this week?",
      [G(storehours, store=alt("Linden Street", "Linden St"))]))

# ------------------------------------------------------------------------------------------------ live_multiple (19)
add(A("lm1", "live_multiple", [pto, leave], "can you put in vacation for me from 2026-12-21 to 2026-12-31? id E-11873",
      [G(leave, employee_id="E-11873", start_date="2026-12-21", end_date="2026-12-31", leave_type="vacation")]))
add(A("lm2", "live_multiple", [vpn, ticket], "my second monitor flickers non stop since this morning. open a hardware ticket, high priority, summary 'second monitor flickering'",
      [G(ticket, summary="second monitor flickering", category="hardware", priority="high")]))
add(A("lm3", "live_multiple", [table, allergen], "does the miso eggplant at Kumo Garden have sesame in it? my friend is allergic",
      [G(allergen, venue="Kumo Garden", dish="miso eggplant", allergen="sesame")]))
add(A("lm4", "live_multiple", [workout, weekly], "how did my week starting monday 2026-11-16 look? total minutes and stuff",
      [G(weekly, week_start="2026-11-16")]))
add(A("lm5", "live_multiple", [transfer, freeze, txns], "move 350 from checking to the vacation savings account, memo 'lisbon trip'",
      [G(transfer, from_account="checking", to_account=alt("vacation savings", "vacation savings account", "vacation"), amount=350.0, memo="lisbon trip")]))
add(A("lm6", "live_multiple", [transfer, freeze, txns], "show me everything over 100 bucks on my joint account from 2026-10-01 to 2026-10-31",
      [G(txns, account=alt("joint", "joint account"), start_date="2026-10-01", end_date="2026-10-31", min_amount=100.0)]))
add(A("lm7", "live_multiple", [showtimes, buyseats, table], "what times is Paper Lanterns playing at the Rialto on 2026-12-05?",
      [G(showtimes, cinema="Rialto", film="Paper Lanterns", date="2026-12-05")]))
add(A("lm8", "live_multiple", [showtimes, buyseats], "grab seats H11 and H12 for showtime ST-88213 please",
      [G(buyseats, showtime_id="ST-88213", seats=["H11", "H12"])]))
add(A("lm9", "live_multiple", [parking, train, hotel], "reserve a spot at Dockside Garage for plate 7KJR204 starting 2026-12-02 08:30 for 9 hours",
      [G(parking, garage="Dockside Garage", plate="7KJR204", start_time="2026-12-02 08:30", hours=9)]))
add(A("lm10", "live_multiple", [rsvp, table, showtimes], "sign me up for the river cleanup, code RVC-207, name Priya Raman, bringing 2 friends, I'm vegan",
      [G(rsvp, event_code="RVC-207", attendee_name="Priya Raman", plus_ones=2, dietary_note="vegan")]))
add(A("lm11", "live_multiple", [printjob, ticket, seats_lic], "print 3 copies double sided of Q4_budget_v2.pdf on 3F-East",
      [G(printjob, file_name="Q4_budget_v2.pdf", printer="3F-East", options={"copies": 3, "duplex": True})]))
add(A("lm12", "live_multiple", [train, hotel, parking], "trains from Leeds to Edinburgh on 2026-12-18 leaving after 10:00, first class",
      [G(train, from_city="Leeds", to_city="Edinburgh", date="2026-12-18", depart_after="10:00", fare_class="first")]))
add(A("lm13", "live_multiple", [train, hotel, parking, table], "hold a hotel room in Porto checking in 2027-02-11 for 3 nights, there are 2 of us",
      [G(hotel, city="Porto", check_in="2027-02-11", nights=3, guests=2)]))
add(A("lm14", "live_multiple", [refill, storehours, vetvisit], "book my dog Juniper at Brookside Animal Clinic on 2026-12-03, reason: limping on back leg",
      [G(vetvisit, pet_name="Juniper", clinic="Brookside Animal Clinic", date="2026-12-03", reason="limping on back leg")]))
add(A("lm15", "live_multiple", [colleague, pto, leave, vpn, ticket], "who's Tomasz in the finance department? I need his desk location",
      [G(colleague, name="Tomasz", department="finance")]))
add(A("lm16", "live_multiple", [table, allergen, rsvp, parking, showtimes], "table for 6 at Saffron Lane, 2026-12-12 at 19:30, patio if possible",
      [G(table, venue="Saffron Lane", party_size=6, date="2026-12-12", time="19:30", seating="patio")]))
add(A("lm17", "live_multiple", [workout, weekly, refill, storehours, vetvisit], "add yesterday's swim, 2026-11-21, 30 minutes, pretty light",
      [G(workout, activity=alt("swim", "swimming"), minutes=30, intensity="light", date="2026-11-21")]))
add(A("lm18", "live_multiple", [transfer, freeze, txns, pto, leave, colleague, vpn], "card ending 0938 freeze it pls, traveling abroad and don't want it used",
      [G(freeze, card_last4="0938", reason="travel")]))
add(A("lm19", "live_multiple", [vpn, ticket, seats_lic, printjob, colleague, pto, leave, txns], "reset the vpn token on my phone, user is lindqvist.m",
      [G(vpn, username="lindqvist.m", device="phone")]))

# ------------------------------------------------------------------------------------------------ live_parallel (1)
add(A("lp1", "live_parallel", [seats_lic], "check seats for both Figment Studio and Ledgerly Pro please",
      [G(seats_lic, product="Figment Studio"), G(seats_lic, product="Ledgerly Pro")]))

# ------------------------------------------------------------------------------------------------ live_parallel_multiple (3)
add(A("lpm1", "live_parallel_multiple", [train, hotel, parking, table, showtimes],
      "going to Bristol on 2026-12-09, find trains from London after 07:00 and hold a hotel there for 2 nights",
      [G(train, from_city="London", to_city="Bristol", date="2026-12-09", depart_after="07:00"),
       G(hotel, city="Bristol", check_in="2026-12-09", nights=2)]))
add(A("lpm2", "live_parallel_multiple", [transfer, freeze, txns, pto, leave],
      "freeze card 5512 it was stolen, and move 200 from savings to checking",
      [G(freeze, card_last4="5512", reason="stolen"), G(transfer, from_account="savings", to_account="checking", amount=200.0)]))
add(A("lpm3", "live_parallel_multiple", [vpn, ticket, seats_lic, printjob, colleague],
      "can't log into the expense tool at all. open an access ticket with summary 'cannot log into expense tool', and check how many Ledgerly Pro seats are free",
      [G(ticket, summary="cannot log into expense tool", category="access"), G(seats_lic, product="Ledgerly Pro")]))

TASKS = T
