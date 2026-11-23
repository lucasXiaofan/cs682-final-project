"""v3 parallel_multiple tasks (98): 2-4 functions offered, calls to >= 2 different functions. Written by Claude Code."""
from ..tasks_v2.helpers import G, alt
from .lib import *  # noqa: F403

PM = [
    ([bread, cookie], "Two baking questions. My dough has 600 g flour and 420 g water; what's the hydration? And the loaf bakes 45 "
     "minutes at 230 C, how long at 210 C?",
     [G(bread, flour_g=600.0, water_g=420.0), G(cookie, original_minutes=45, original_temp_c=230, new_temp_c=210)]),
    ([bmr, pace, sunscreen], "Marathon prep: I'm a 38 year old man, 70 kg, 179 cm, so what's my resting calorie need? My last 10 km "
     "was 44:30, what pace is that? Race day UV is 8 and I'm skin type 3 with SPF 30, when would I burn?",
     [G(bmr, weight_kg=70.0, height_cm=179.0, age_years=38, sex="male"), G(pace, distance_km=10.0, finish_time=alt("44:30", "0:44:30")),
      G(sunscreen, uv_index=8, skin_type=3, spf=30)]),
    ([concrete, ladder, heatloss], "Shed project. Bags of 25 kg concrete for a 2.5 m by 2 m base 10 cm deep, and where should my "
     "4.2 m ladder stand?",
     [G(concrete, length_m=2.5, width_m=2.0, depth_cm=10.0, bag_kg=alt(25, "")), G(ladder, ladder_length_m=4.2)]),
    ([pool, aquadose, plantwater], "Water chores: raise the 20000 liter pool from 1 to 3 ppm, and dechlorinate a 35 liter tank change.",
     [G(pool, volume_liters=20000.0, current_ppm=1.0, target_ppm=3.0), G(aquadose, water_liters=35.0)]),
    ([fuel, timezone, binge], "Road trip of 860 km at 7.1 l/100km with fuel at 1.69. Also, our arrival call is 20:00 on 2026-12-22 in "
     "Europe/Madrid, what time is that in America/Toronto?",
     [G(fuel, distance_km=860.0, consumption_l_per_100km=7.1, price_per_liter=1.69),
      G(timezone, time="20:00", date="2026-12-22", from_zone="Europe/Madrid", to_zone="America/Toronto")]),
    ([battery, plantwater, bpm], "Van life: how long will 1500 Wh run my 80 W fridge? And how much water for the 16 cm basil pot in "
     "bright light?",
     [G(battery, capacity_wh=1500.0, load_watts=80.0), G(plantwater, pot_diameter_cm=16, light="bright")]),
    ([bpm, dice, binge], "Game night soundtrack is 110 bpm; delay for sixteenth notes? And odds of rolling at least 9 on two six-sided dice?",
     [G(bpm, bpm=110, note="1/16"), G(dice, dice=2, sides=6, target=9)]),
    ([fertilizer, compost, plantwater], "Garden weekend. Fertilizer for a 210 m2 lawn with 25 percent nitrogen, and the C:N of my pile "
     "with 16 kg browns and 8 kg greens.",
     [G(fertilizer, lawn_m2=210.0, nitrogen_pct=25.0), G(compost, browns_kg=16.0, greens_kg=8.0)]),
    ([loanrate, tip, fuel], "House hunting dinner math: payment on 350000 at 5.9 percent for 30 years, and split our 128 dinner bill "
     "among 4 with 18 percent tip.",
     [G(loanrate, principal=350000.0, annual_rate_pct=5.9, years=30), G(tip, bill=128.0, people=4, tip_pct=18.0)]),
    ([snow, heatloss, ladder], "Winter cabin: load from 55 cm of settled snow, and heat loss through 40 m2 of wall at U 0.6 at 19 C "
     "inside and -15 C outside.",
     [G(snow, depth_cm=55.0, snow_type="settled"), G(heatloss, wall_area_m2=40.0, u_value=0.6, inside_c=19.0, outside_c=-15.0)]),
    ([pixels, timezone, yarn], "Print size of a 5472 by 3648 photo at 200 dpi, and how many 100 m bulky skeins for a scarf?",
     [G(pixels, width_px=5472, height_px=3648, dpi=200), G(yarn, project="scarf", yarn_weight="bulky", meters_per_skein=100)]),
    ([rope, altitude, sunscreen], "Alpine climb: fall factor for a 5 m fall with 7 m of rope out, and the boiling point at the 3300 m camp.",
     [G(rope, fall_length_m=5.0, rope_out_m=7.0), G(altitude, altitude_m=3300)]),
    ([candle, cheese, wine], "Gift making: wax for 15 jars of 180 ml, and salt for 3 liters of cheese brine at 20 percent.",
     [G(candle, jars=15, jar_ml=180), G(cheese, water_liters=3.0, salinity_pct=20.0)]),
    ([hive, compost, fertilizer], "Farm tasks: 12 liters of 1:1 bee syrup, and the C:N of 25 kg browns with 25 kg greens.",
     [G(hive, liters=12.0, ratio="1:1"), G(compost, browns_kg=25.0, greens_kg=25.0)]),
    ([coffee_roast, bread, cookie], "Cafe numbers: roast loss going from 2000 g to 1680 g, and hydration of a 900 g flour dough with "
     "630 g water.",
     [G(coffee_roast, green_g=2000.0, roasted_g=1680.0), G(bread, flour_g=900.0, water_g=630.0)]),
    ([wine, aquadose, pool], "Sulfite for 15 liters of cider at 45 ppm, and dechlorinator for 80 liters at 4 ml per 40 liters.",
     [G(wine, liters=15.0, target_ppm=45), G(aquadose, water_liters=80.0, ml_per_40l=4.0)]),
    ([binge, timezone, dice], "I start a 30 episode show on 2026-12-26 at 2 a day. When do I finish? Also the season finale premieres "
     "21:00 on 2027-01-10 in America/Los_Angeles; what time in Europe/Paris?",
     [G(binge, episodes=30, per_day=2, start_date="2026-12-26"),
      G(timezone, time="21:00", date="2027-01-10", from_zone="America/Los_Angeles", to_zone="Europe/Paris")]),
    ([gearratio, pace, fuel], "Bike vs car: gear inches for 39/19 on the default wheel, and the fuel cost of the same 35 km by car at "
     "6 l/100km and 1.75 a liter.",
     [G(gearratio, chainring=39, sprocket=19), G(fuel, distance_km=35.0, consumption_l_per_100km=6.0, price_per_liter=1.75)]),
    ([bmr, tip], "My resting calories as a 52 year old woman, 68 kg, 163 cm, and then split a 96 brunch bill 3 ways with the default tip.",
     [G(bmr, weight_kg=68.0, height_cm=163.0, age_years=52, sex="female"), G(tip, bill=96.0, people=3)]),
    ([sunscreen, altitude, rope, snow], "Mountain day: burn time at UV 10 for skin type 2 with SPF 50, water boiling point at 4100 m, "
     "and the load of 35 cm fresh snow on the hut roof.",
     [G(sunscreen, uv_index=10, skin_type=2, spf=50), G(altitude, altitude_m=4100), G(snow, depth_cm=35.0, snow_type="fresh")]),
    ([concrete, fertilizer, plantwater, compost], "Yard overhaul. Concrete with 40 kg bags for a 5 m by 1 m walk at 8 cm, fertilizer "
     "for 320 m2 with 20 percent N, and C:N for 40 kg browns and 10 kg greens.",
     [G(concrete, length_m=5.0, width_m=1.0, depth_cm=8.0, bag_kg=40), G(fertilizer, lawn_m2=320.0, nitrogen_pct=20.0),
      G(compost, browns_kg=40.0, greens_kg=10.0)]),
    ([battery, heatloss, fuel], "Power cut planning: 3000 Wh battery with a 250 W pellet stove, and heat loss of 18 m2 wall at U 0.4 "
     "at 20 C inside and -8 C outside.",
     [G(battery, capacity_wh=3000.0, load_watts=250.0), G(heatloss, wall_area_m2=18.0, u_value=0.4, inside_c=20.0, outside_c=-8.0)]),
    ([loanrate, fuel, tip, binge], "Budget review. Payment on a 30000 loan at 6.5 percent for 6 years, fuel for 1200 km a month at "
     "8 l/100km and 1.8 a liter, and a 60 dinner split 2 ways with 15 percent tip.",
     [G(loanrate, principal=30000.0, annual_rate_pct=6.5, years=6), G(fuel, distance_km=1200.0, consumption_l_per_100km=8.0, price_per_liter=1.8),
      G(tip, bill=60.0, people=2, tip_pct=alt(15.0, ""))]),
    ([pixels, bpm, yarn, candle], "Craft fair booth: print size for a 7000 by 5000 banner image at 150 dpi, wax for 20 jars of 250 ml, "
     "and skeins of dk yarn at 210 m for a hat.",
     [G(pixels, width_px=7000, height_px=5000, dpi=150), G(candle, jars=20, jar_ml=250),
      G(yarn, project="hat", yarn_weight="dk", meters_per_skein=210)]),
    ([pace, bmr, sunscreen, altitude], "Trail ultra in the highlands. My 50 km time goal is 6:15:00, what pace? Boiling point at the "
     "2200 m aid station? And burn time at UV 9 for skin type 3 without sunscreen.",
     [G(pace, distance_km=50.0, finish_time=alt("6:15:00", "06:15:00")), G(altitude, altitude_m=2200),
      G(sunscreen, uv_index=9, skin_type=3, spf=alt(0, ""))]),
    ([dice, timezone], "Online D&D: odds of at least 14 on 2d10, and our session is 19:00 on 2026-12-05 in Asia/Tokyo, what time in "
     "Europe/Dublin?",
     [G(dice, dice=2, sides=10, target=14), G(timezone, time="19:00", date="2026-12-05", from_zone="Asia/Tokyo", to_zone="Europe/Dublin")]),
    ([cheese, wine, bread], "Picnic prep: brine salt for 5 liters at default strength, sulfite for 10 liters of rose at 30 ppm, and "
     "hydration of 400 g flour with 300 g water.",
     [G(cheese, water_liters=5.0), G(wine, liters=10.0, target_ppm=30), G(bread, flour_g=400.0, water_g=300.0)]),
    ([pool, snow, ladder], "Closing the pool for winter: dose 38000 liters from 2 ppm to 6 ppm, and where to place a 3 m ladder.",
     [G(pool, volume_liters=38000.0, current_ppm=2.0, target_ppm=6.0), G(ladder, ladder_length_m=3.0)]),
    ([hive, plantwater], "Two quick ones: 3 liters of 2:1 syrup, and weekly water for a 30 cm fiddle leaf fig in medium light.",
     [G(hive, liters=3.0, ratio="2:1"), G(plantwater, pot_diameter_cm=30, light="medium")]),
    ([gearratio, rope], "Gear inches for 53/12 on a 28 inch wheel, and fall factor for a 1.5 m fall on 6 m of rope.",
     [G(gearratio, chainring=53, sprocket=12, wheel_diameter_in=28.0), G(rope, fall_length_m=1.5, rope_out_m=6.0)]),
    ([coffee_roast, cookie, tip], "Roast loss from 600 g to 516 g, and a 35 minute bake at 190 C moved to 175 C.",
     [G(coffee_roast, green_g=600.0, roasted_g=516.0), G(cookie, original_minutes=35, original_temp_c=190, new_temp_c=175)]),
    ([compost, aquadose, hive], "Small farm: C:N with 9 kg browns and 3 kg greens, and dechlorinator for 150 liters.",
     [G(compost, browns_kg=9.0, greens_kg=3.0), G(aquadose, water_liters=150.0)]),
    ([binge, bpm, pixels], "Finish date for 12 episodes at 3 a day from 2026-12-31, and the max print size of a 1920 by 1080 frame "
     "grab at 300 dpi.",
     [G(binge, episodes=12, per_day=3, start_date="2026-12-31"), G(pixels, width_px=1920, height_px=1080, dpi=alt(300, ""))]),
    ([bmr, pace, fuel], "Coach request: resting energy of a 19 year old woman, 57 kg, 171 cm, and her 5 km pace from a 19:48 finish.",
     [G(bmr, weight_kg=57.0, height_cm=171.0, age_years=19, sex="female"), G(pace, distance_km=5.0, finish_time=alt("19:48", "0:19:48"))]),
    ([loanrate, heatloss], "Renovation loan of 45000 at 7.2 percent over 10 years, and heat loss of 25 m2 wall at U 1.2 at 20 C in and "
     "2 C out before insulating.",
     [G(loanrate, principal=45000.0, annual_rate_pct=7.2, years=10), G(heatloss, wall_area_m2=25.0, u_value=1.2, inside_c=20.0, outside_c=2.0)]),
    ([snow, fuel, battery], "Storm prep: load of 70 cm wet snow, and runtime of my 2000 Wh battery on a 500 W heater.",
     [G(snow, depth_cm=70.0, snow_type="wet"), G(battery, capacity_wh=2000.0, load_watts=500.0)]),
    ([yarn, candle, cheese, hive], "Homestead gifts: fingering yarn at 365 m per skein for a scarf, 8 candle jars of 300 ml at 9 percent "
     "fragrance, and 2 liters of 1:1 syrup.",
     [G(yarn, project="scarf", yarn_weight="fingering", meters_per_skein=365), G(candle, jars=8, jar_ml=300, fragrance_pct=9.0),
      G(hive, liters=2.0, ratio="1:1")]),
    ([timezone, tip, binge], "Watch party: the stream is 15:00 on 2026-12-13 in Europe/London; what time in America/Denver? And split "
     "the 72 snack bill 6 ways with no tip, 0 percent.",
     [G(timezone, time="15:00", date="2026-12-13", from_zone="Europe/London", to_zone="America/Denver"),
      G(tip, bill=72.0, people=6, tip_pct=0.0)]),
    ([dice, bpm, pixels, binge], "Odds of at least 3 on 1d4, delay at 75 bpm for quarter notes, and print size of 2400 by 2400 at "
     "120 dpi.",
     [G(dice, dice=1, sides=4, target=3), G(bpm, bpm=75, note=alt("1/4", "")), G(pixels, width_px=2400, height_px=2400, dpi=120)]),
    ([concrete, ladder], "Two 20 kg bag counts: steps 1 m by 0.4 m at 18 cm, and a 0.6 m by 0.6 m pad at 10 cm. Plus base distance "
     "for an 8 m ladder.",
     [G(concrete, length_m=1.0, width_m=0.4, depth_cm=18.0, bag_kg=20), G(concrete, length_m=0.6, width_m=0.6, depth_cm=10.0, bag_kg=20),
      G(ladder, ladder_length_m=8.0)]),
    ([bread, coffee_roast], "Hydration of my 250 g flour, 200 g water rye dough and of 250 g flour, 150 g water and 60 g milk, plus "
     "roast loss from 450 g to 382 g.",
     [G(bread, flour_g=250.0, water_g=200.0), G(bread, flour_g=250.0, water_g=150.0, milk_g=60.0), G(coffee_roast, green_g=450.0, roasted_g=382.0)]),
    ([fertilizer, pool, plantwater], "Weekend: fertilizer for 60 m2 at 15 percent N and 3 g per m2, and pool dose for 16000 liters "
     "from 0 to 2 ppm.",
     [G(fertilizer, lawn_m2=60.0, nitrogen_pct=15.0, rate_g_n_per_m2=3.0), G(pool, volume_liters=16000.0, current_ppm=0.0, target_ppm=2.0)]),
    ([sunscreen, bmr], "Burn time at UV 5 for skin type 1 with SPF 15, and resting calories of a 45 year old man at 95 kg, 183 cm.",
     [G(sunscreen, uv_index=5, skin_type=1, spf=15), G(bmr, weight_kg=95.0, height_cm=183.0, age_years=45, sex="male")]),
    ([rope, altitude, snow, heatloss], "Hut warden notes: fall factor for a 3 m fall on 4 m of rope, boiling point at 2900 m, and the "
     "load of 50 cm settled snow.",
     [G(rope, fall_length_m=3.0, rope_out_m=4.0), G(altitude, altitude_m=2900), G(snow, depth_cm=50.0, snow_type="settled")]),
    ([wine, cheese], "Sulfite for 6 liters of mead at 25 ppm and 6 liters at 40 ppm, and brine salt for 2.5 liters at 18 percent.",
     [G(wine, liters=6.0, target_ppm=25), G(wine, liters=6.0, target_ppm=40), G(cheese, water_liters=2.5, salinity_pct=alt(18.0, ""))]),
    ([gearratio, pace, bmr], "Triathlon numbers: gear inches for 52/14 on 27 inch wheels and run pace for 10 km in 52:10.",
     [G(gearratio, chainring=52, sprocket=14, wheel_diameter_in=alt(27.0, "")), G(pace, distance_km=10.0, finish_time=alt("52:10", "0:52:10"))]),
    ([fuel, loanrate, tip], "New car math: payment on 26000 at 4.9 percent over 4 years and fuel for 15000 km a year at 5.5 l/100km "
     "and 1.7 a liter.",
     [G(loanrate, principal=26000.0, annual_rate_pct=4.9, years=4), G(fuel, distance_km=15000.0, consumption_l_per_100km=5.5, price_per_liter=1.7)]),
    ([battery, bpm], "Busking setup: 400 Wh battery running a 35 W amp, and delay time for eighth notes at 118 bpm.",
     [G(battery, capacity_wh=400.0, load_watts=35.0), G(bpm, bpm=118, note="1/8")]),
    ([compost, fertilizer, hive, plantwater], "Allotment plan: C:N for 12 kg browns and 6 kg greens, 50 m2 at 10 percent N, and 5 liters "
     "of 1:1 syrup.",
     [G(compost, browns_kg=12.0, greens_kg=6.0), G(fertilizer, lawn_m2=50.0, nitrogen_pct=10.0), G(hive, liters=5.0, ratio="1:1")]),
    ([aquadose, plantwater, pool], "Dechlorinator for 20 liters with a 3 ml per 40 l product and water for a 22 cm pot in low light.",
     [G(aquadose, water_liters=20.0, ml_per_40l=3.0), G(plantwater, pot_diameter_cm=22, light="low")]),
    ([timezone, binge, pixels], "Convert 11:00 on 2027-02-01 from Asia/Seoul to Europe/Rome, and finish date for 50 episodes at 5 a "
     "day from 2027-02-01.",
     [G(timezone, time="11:00", date="2027-02-01", from_zone="Asia/Seoul", to_zone="Europe/Rome"),
      G(binge, episodes=50, per_day=5, start_date="2027-02-01")]),
    ([cookie, bread, cheese], "Bakery: 28 minutes at 210 C to 195 C, and hydration for 2000 g flour with 1500 g water.",
     [G(cookie, original_minutes=28, original_temp_c=210, new_temp_c=195), G(bread, flour_g=2000.0, water_g=1500.0)]),
    ([dice, yarn], "Probability of at least 25 with 5d6, and skeins of bulky yarn at 70 m for a blanket.",
     [G(dice, dice=5, sides=6, target=25), G(yarn, project="blanket", yarn_weight="bulky", meters_per_skein=70)]),
    ([snow, ladder, concrete], "Gutter repair after snow: load of 40 cm wet snow, base distance for a 5 m ladder, and 25 kg bags for a "
     "1.2 m by 0.8 m landing at 10 cm.",
     [G(snow, depth_cm=40.0, snow_type="wet"), G(ladder, ladder_length_m=5.0),
      G(concrete, length_m=1.2, width_m=0.8, depth_cm=10.0, bag_kg=alt(25, ""))]),
    ([heatloss, battery, fuel], "Off-grid cabin: wall loss for 32 m2 at U 0.3, 18 C in and -12 C out, and runtime of 5000 Wh on a "
     "120 W load at 92 percent efficiency.",
     [G(heatloss, wall_area_m2=32.0, u_value=0.3, inside_c=18.0, outside_c=-12.0),
      G(battery, capacity_wh=5000.0, load_watts=120.0, inverter_efficiency=0.92)]),
    ([pace, altitude], "My 21.1 km at altitude took 2:04:00. What pace? And the boiling point at the 1800 m race town?",
     [G(pace, distance_km=21.1, finish_time=alt("2:04:00", "02:04:00")), G(altitude, altitude_m=1800)]),
    ([candle, wine, coffee_roast], "Small-batch maker: wax for 50 jars of 60 ml, sulfite for 30 liters at 35 ppm, and roast loss "
     "1500 g to 1290 g.",
     [G(candle, jars=50, jar_ml=60), G(wine, liters=30.0, target_ppm=35), G(coffee_roast, green_g=1500.0, roasted_g=1290.0)]),
    ([tip, timezone], "Business dinner 340 for 5 with 20 percent tip, and the follow-up call at 08:00 on 2026-12-16 in "
     "America/Sao_Paulo, converted to Africa/Lagos.",
     [G(tip, bill=340.0, people=5, tip_pct=20.0),
      G(timezone, time="08:00", date="2026-12-16", from_zone="America/Sao_Paulo", to_zone="Africa/Lagos")]),
    ([loanrate, bmr, sunscreen, pace], "Two numbers before my trip: mortgage payment on 190000 at 4.4 percent for 20 years, and burn "
     "time at UV 12 for skin type 4 with SPF 30.",
     [G(loanrate, principal=190000.0, annual_rate_pct=4.4, years=20), G(sunscreen, uv_index=12, skin_type=4, spf=30)]),
    ([rope, gearratio, dice], "Fall factor of a 0.5 m fall on 2 m of rope and gear inches for 36/24 on a 20 inch folding bike.",
     [G(rope, fall_length_m=0.5, rope_out_m=2.0), G(gearratio, chainring=36, sprocket=24, wheel_diameter_in=20.0)]),
    ([hive, compost], "Bee club: 1:1 syrup for 7 liters, 2:1 for 7 liters, and C:N of 14 kg browns with 7 kg greens.",
     [G(hive, liters=7.0, ratio="1:1"), G(hive, liters=7.0, ratio="2:1"), G(compost, browns_kg=14.0, greens_kg=7.0)]),
    ([pool, aquadose], "Pool from 1.5 to 4 ppm at 125000 liters with 70 percent product, plus dechlorinator for the 45 liter turtle "
     "tank change.",
     [G(pool, volume_liters=125000.0, current_ppm=1.5, target_ppm=4.0, product_strength_pct=70.0), G(aquadose, water_liters=45.0)]),
    ([fuel, binge], "Fuel for a 300 km weekend at 5 l/100km and 1.6 a liter, and when I'll finish 8 episodes at 2 a day starting "
     "2026-12-18.",
     [G(fuel, distance_km=300.0, consumption_l_per_100km=5.0, price_per_liter=1.6), G(binge, episodes=8, per_day=2, start_date="2026-12-18")]),
    ([pixels, yarn, candle], "Etsy shop: print size of 4500 by 6000 at 300 dpi, and worsted skeins at 220 m for a blanket.",
     [G(pixels, width_px=4500, height_px=6000, dpi=alt(300, "")), G(yarn, project="blanket", yarn_weight="worsted", meters_per_skein=220)]),
    ([bmr, tip, fuel], "Resting energy of a 70 year old woman, 52 kg, 155 cm, and a 44 lunch split 2 ways with 10 percent tip.",
     [G(bmr, weight_kg=52.0, height_cm=155.0, age_years=70, sex="female"), G(tip, bill=44.0, people=2, tip_pct=10.0)]),
    ([heatloss, snow], "Barn: wall loss of 60 m2 at U 2.5, 10 C inside and -5 C outside, and roof load of 90 cm fresh snow.",
     [G(heatloss, wall_area_m2=60.0, u_value=2.5, inside_c=10.0, outside_c=-5.0), G(snow, depth_cm=90.0, snow_type="fresh")]),
    ([bread, cookie, cheese, coffee_roast], "Market Saturday: hydration for 1500 g flour and 1125 g water, bake 50 minutes at 220 C "
     "moved to 200 C, and 4 liters of cheese brine at 20 percent.",
     [G(bread, flour_g=1500.0, water_g=1125.0), G(cookie, original_minutes=50, original_temp_c=220, new_temp_c=200),
      G(cheese, water_liters=4.0, salinity_pct=20.0)]),
    ([bpm, timezone, dice], "Rehearsal at 19:30 on 2026-12-11 in America/Chicago, what time in Europe/Stockholm? And delay for dotted "
     "eighths at 100 bpm.",
     [G(timezone, time="19:30", date="2026-12-11", from_zone="America/Chicago", to_zone="Europe/Stockholm"), G(bpm, bpm=100, note="1/8 dotted")]),
    ([fertilizer, concrete], "Fertilizer at 5 g N per m2 for a 500 m2 field with 46 percent urea, and 40 kg bags for a 3 m by 3 m "
     "slab at 15 cm.",
     [G(fertilizer, lawn_m2=500.0, nitrogen_pct=46.0, rate_g_n_per_m2=5.0), G(concrete, length_m=3.0, width_m=3.0, depth_cm=15.0, bag_kg=40)]),
    ([sunscreen, rope, altitude], "Desert climbing: UV 11 burn time for skin type 5 with no sunscreen, and fall factor of 7 m on 15 m.",
     [G(sunscreen, uv_index=11, skin_type=5, spf=alt(0, "")), G(rope, fall_length_m=7.0, rope_out_m=15.0)]),
    ([ladder, plantwater, compost], "Ladder base for 3.3 m and weekly water for a 40 cm olive tree pot in bright light.",
     [G(ladder, ladder_length_m=3.3), G(plantwater, pot_diameter_cm=40, light="bright")]),
    ([wine, hive, candle], "Mead day: sulfite for 4 liters at 50 ppm, and 1.5 liters of 2:1 syrup for the hive.",
     [G(wine, liters=4.0, target_ppm=50), G(hive, liters=1.5, ratio="2:1")]),
    ([loanrate, binge, dice], "Payment on a 12000 loan at 9 percent over 2 years and on 12000 at 9 percent over 4 years, plus odds of "
     "at least 10 with 3d4.",
     [G(loanrate, principal=12000.0, annual_rate_pct=9.0, years=2), G(loanrate, principal=12000.0, annual_rate_pct=9.0, years=4),
      G(dice, dice=3, sides=4, target=10)]),
    ([pace, gearratio, fuel, bmr], "Commute options: run pace for 12 km in 1:03:00, gear inches 44/18 on the default wheel, and fuel for "
     "the 12 km at 7 l/100km and 1.9 a liter.",
     [G(pace, distance_km=12.0, finish_time=alt("1:03:00", "01:03:00")), G(gearratio, chainring=44, sprocket=18),
      G(fuel, distance_km=12.0, consumption_l_per_100km=7.0, price_per_liter=1.9)]),
    ([battery, aquadose], "Aquarium backup: 288 Wh pack on a 6 W air pump, and dechlorinator for 70 liters.",
     [G(battery, capacity_wh=288.0, load_watts=6.0), G(aquadose, water_liters=70.0)]),
    ([cheese, bread], "Brine at 18 percent for 8 liters, and hydration of 1200 g flour with 780 g water and 200 g milk.",
     [G(cheese, water_liters=8.0, salinity_pct=alt(18.0, "")), G(bread, flour_g=1200.0, water_g=780.0, milk_g=200.0)]),
    ([timezone, tip, loanrate], "Client call 13:00 on 2027-01-20 in Pacific/Auckland, what time in America/Vancouver? And the client "
     "lunch 230 for 4 at 15 percent tip.",
     [G(timezone, time="13:00", date="2027-01-20", from_zone="Pacific/Auckland", to_zone="America/Vancouver"),
      G(tip, bill=230.0, people=4, tip_pct=alt(15.0, ""))]),
    ([snow, heatloss, battery, concrete], "Ski chalet: load of 120 cm settled snow, wall loss 50 m2 at U 0.25, 21 C in and -18 C out, "
     "and battery runtime 10000 Wh on a 900 W load.",
     [G(snow, depth_cm=120.0, snow_type="settled"), G(heatloss, wall_area_m2=50.0, u_value=0.25, inside_c=21.0, outside_c=-18.0),
      G(battery, capacity_wh=10000.0, load_watts=900.0)]),
    ([yarn, pixels], "Fingering yarn at 420 m per skein for a sweater, and print size for 3840 by 2160 at 100 dpi.",
     [G(yarn, project="sweater", yarn_weight="fingering", meters_per_skein=420), G(pixels, width_px=3840, height_px=2160, dpi=100)]),
    ([coffee_roast, tip, cookie], "Coffee shop: roast loss 3000 g to 2550 g, and the staff party 180 for 9 with 18 percent tip.",
     [G(coffee_roast, green_g=3000.0, roasted_g=2550.0), G(tip, bill=180.0, people=9, tip_pct=18.0)]),
    ([dice, binge, bpm], "Odds of at least 30 on 6d6 and when I'd finish 100 episodes at 10 a day from 2027-03-01.",
     [G(dice, dice=6, sides=6, target=30), G(binge, episodes=100, per_day=10, start_date="2027-03-01")]),
    ([pool, plantwater, fertilizer, compost], "Summer garden: pool 55000 liters from 1 to 2.5 ppm, water for a 28 cm lemon tree pot in "
     "bright light, and fertilizer for 130 m2 at 27 percent.",
     [G(pool, volume_liters=55000.0, current_ppm=1.0, target_ppm=2.5), G(plantwater, pot_diameter_cm=28, light="bright"),
      G(fertilizer, lawn_m2=130.0, nitrogen_pct=27.0)]),
    ([sunscreen, pace], "Summer 10 km: pace for 58:45, and burn time at UV 8 for skin type 1 with SPF 30.",
     [G(pace, distance_km=10.0, finish_time=alt("58:45", "0:58:45")), G(sunscreen, uv_index=8, skin_type=1, spf=30)]),
    ([altitude, fuel, timezone], "Andes trip: boiling point at 3400 m, and fuel for a 520 km drive at 8.5 l/100km and 1.2 a liter.",
     [G(altitude, altitude_m=3400), G(fuel, distance_km=520.0, consumption_l_per_100km=8.5, price_per_liter=1.2)]),
    ([candle, yarn], "Wax for 12 jars of 220 ml at 7 percent fragrance and dk skeins at 250 m for a scarf.",
     [G(candle, jars=12, jar_ml=220, fragrance_pct=7.0), G(yarn, project="scarf", yarn_weight="dk", meters_per_skein=250)]),
    ([rope, ladder, concrete], "Climbing wall build: ladder base for 6.5 m, 20 kg bags for one 0.4 by 0.4 m footing at 50 cm, and a "
     "test fall factor of 2.5 m on 5 m of rope.",
     [G(ladder, ladder_length_m=6.5), G(concrete, length_m=0.4, width_m=0.4, depth_cm=50.0, bag_kg=20),
      G(rope, fall_length_m=2.5, rope_out_m=5.0)]),
    ([bmr, loanrate], "Resting calories for a 28 year old man, 66 kg, 172 cm, and payment on 500000 at 6.3 percent for 30 years.",
     [G(bmr, weight_kg=66.0, height_cm=172.0, age_years=28, sex="male"), G(loanrate, principal=500000.0, annual_rate_pct=6.3, years=30)]),
    ([wine, cheese, bread, cookie], "Dinner party prep: sulfite for 9 liters at 40 ppm, brine for 1 liter at 18 percent, and a 20 "
     "minute bake at 200 C moved to 180 C.",
     [G(wine, liters=9.0, target_ppm=40), G(cheese, water_liters=1.0, salinity_pct=alt(18.0, "")),
      G(cookie, original_minutes=20, original_temp_c=200, new_temp_c=180)]),
    ([heatloss, loanrate], "Before and after insulation: 28 m2 wall at U 1.4 and at U 0.3, 20 C in, 0 C out. And a 15000 loan at "
     "5 percent over 5 years for the work.",
     [G(heatloss, wall_area_m2=28.0, u_value=1.4, inside_c=20.0, outside_c=0.0), G(heatloss, wall_area_m2=28.0, u_value=0.3, inside_c=20.0, outside_c=0.0),
      G(loanrate, principal=15000.0, annual_rate_pct=5.0, years=5)]),
    ([gearratio, battery], "E-bike: gear inches for 40/13 on 27.5 inch wheels, and runtime of a 625 Wh pack at 250 W.",
     [G(gearratio, chainring=40, sprocket=13, wheel_diameter_in=27.5), G(battery, capacity_wh=625.0, load_watts=250.0)]),
    ([hive, fertilizer, aquadose], "Pond and bees: dechlorinator for 400 liters at 10 ml per 40 l, and 20 liters of 1:1 syrup.",
     [G(aquadose, water_liters=400.0, ml_per_40l=10.0), G(hive, liters=20.0, ratio="1:1")]),
    ([binge, timezone, tip], "Series finale party: when do I finish 21 episodes at 3 a day from 2027-01-05, and the 108 pizza bill "
     "for 9 with default tip.",
     [G(binge, episodes=21, per_day=3, start_date="2027-01-05"), G(tip, bill=108.0, people=9)]),
    ([pixels, bpm], "Music video: print size of a 1080 by 1920 still at 72 dpi, and the delay for sixteenths at 160 bpm.",
     [G(pixels, width_px=1080, height_px=1920, dpi=72), G(bpm, bpm=160, note="1/16")]),
    ([compost, plantwater, snow], "Compost C:N for 4 kg browns and 8 kg greens, and weekly water for a 9 cm succulent in medium light.",
     [G(compost, browns_kg=4.0, greens_kg=8.0), G(plantwater, pot_diameter_cm=9, light="medium", succulent=True)]),
    ([dice, rope, pace], "Odds of at least 2 on 1d2, and a 400 m track rep: pace for 0.4 km in 1:28.",
     [G(dice, dice=1, sides=2, target=2), G(pace, distance_km=0.4, finish_time=alt("1:28", "01:28", "0:01:28"))]),
    ([coffee_roast, wine], "Roast loss from 250 g to 210 g, and sulfite for 1 gallon, 3.8 liters, at 30 ppm.",
     [G(coffee_roast, green_g=250.0, roasted_g=210.0), G(wine, liters=3.8, target_ppm=30)]),
    ([sunscreen, snow, altitude], "Glacier walk: burn time at UV 12 for skin type 3 with SPF 50, and boiling point at 3000 m.",
     [G(sunscreen, uv_index=12, skin_type=3, spf=50), G(altitude, altitude_m=3000)]),
    ([fuel, battery, heatloss, loanrate], "Electric vs gas: 18000 km at 6.2 l/100km and 1.85 a liter, and a 75000 Wh car battery on "
     "a 15000 W cruise load.",
     [G(fuel, distance_km=18000.0, consumption_l_per_100km=6.2, price_per_liter=1.85), G(battery, capacity_wh=75000.0, load_watts=15000.0)]),
    ([concrete, fertilizer], "Garden makeover: 25 kg bags for a 2 m by 1.5 m pad at 7.5 cm, and fertilizer for 280 m2 at 16 percent.",
     [G(concrete, length_m=2.0, width_m=1.5, depth_cm=7.5, bag_kg=alt(25, "")), G(fertilizer, lawn_m2=280.0, nitrogen_pct=16.0)]),
    ([bmr, sunscreen, tip, pace], "Holiday with friends: resting calories of a 33 year old woman, 75 kg, 177 cm; burn time at UV 9 "
     "for skin type 2 with SPF 15; and the 260 dinner split 8 ways at 12 percent.",
     [G(bmr, weight_kg=75.0, height_cm=177.0, age_years=33, sex="female"), G(sunscreen, uv_index=9, skin_type=2, spf=15),
      G(tip, bill=260.0, people=8, tip_pct=12.0)]),
    ([timezone, dice], "Tournament round at 10:00 on 2027-02-14 in Europe/Warsaw, what time in Asia/Manila? And at least 11 on 2d6.",
     [G(timezone, time="10:00", date="2027-02-14", from_zone="Europe/Warsaw", to_zone="Asia/Manila"), G(dice, dice=2, sides=6, target=11)]),
    ([cheese, hive, yarn], "Farm shop: brine for 12 liters at 21 percent, and 2:1 syrup for 9 liters.",
     [G(cheese, water_liters=12.0, salinity_pct=21.0), G(hive, liters=9.0, ratio="2:1")]),
    ([ladder, pool, plantwater], "Base for a 4 m ladder to clean the pool cover, and pool dose 42000 liters from 0.2 to 1.5 ppm.",
     [G(ladder, ladder_length_m=4.0), G(pool, volume_liters=42000.0, current_ppm=0.2, target_ppm=1.5)]),
]
PM = PM[:98]   # plan: 98 parallel_multiple rows
