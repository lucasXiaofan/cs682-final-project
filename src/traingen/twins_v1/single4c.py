"""Single-turn twins, batch 4c (2026-11-30): value_surface_form parents (simple, multiple and parallel schemas). The user states a
value in a different surface form from the one the schema wants: a non-English request, a singular style word, a slug said in words,
a date in words for a fixed format, a currency name for a code, 'top rated' for an enum, a county name, a list in any order. Same
number of tools as each parent; new domains, names and values."""
from itertools import permutations

from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- live_simple_26-6-0: a Spanish request; the tier 'Roomy' is the lower-case enum 'roomy'; wait of 7 minutes -> 7
carpool = F("carpool.request", "Solicita un viaje compartido para el cliente según la ubicación, el nivel de servicio y el tiempo máximo de espera." + PY,
            loc=P("string", "The pick-up location of the ride in the format of 'Address, City, State'."),
            tier=P("string", "The service tier the customer requests.", enum=["basic", "roomy", "elite"]),
            wait_limit=P("integer", "The maximum amount of time the customer is willing to wait for the ride, in minutes."))

# ---- live_simple_49-21-1: 'pour-over lots' is the style 'pour-over' (singular); roaster, aroma, taste and roast picked from the sentence
coffee = F("find_coffee", "Recommend a coffee based on specified attributes such as roaster, taste, aroma, roast and style." + PY,
           roaster=P("string", "The roaster name to find similar coffees."),
           taste=P("string", "The desired taste profile, such as 'bright', 'sweet', 'bitter'."),
           aroma=P("string", "The desired aroma profile, such as 'floral', 'nutty', 'caramel'."),
           roast=P("string", "The desired roast level, such as 'light', 'medium', 'dark'."),
           style=P("string", "The brewing style the coffee is meant for, such as 'espresso', 'pour-over', 'cold brew'."),
           acidity_min=P("float", "The minimum acidity score, typically a value under 10.", default=0.0),
           acidity_max=P("float", "The maximum acidity score, a value logically above 0.", default=10.0),
           caffeine_min=P("integer", "The minimum caffeine in mg per cup, typically a value under 400.", default=0),
           caffeine_max=P("integer", "The maximum caffeine in mg per cup, logically above 0.", default=400),
           pairings=P("array", "A list of foods to pair with the coffee, such as 'croissant', 'cake'.", default=[], items="string"))

# ---- live_simple_80-41-0: a slug said in words ('sourdough starter feeding guide') is written hyphenated; the other texts are quoted
cms = F("blog_create_postitem", "Create a new post item in a blog CMS with specified metadata." + PY,
        Heading=P("string", "The heading of the post. It is displayed prominently on the page and used as the clickable link on search results."),
        Body=P("string", "The body text of the post. Contains the main text and can include HTML tags."),
        SeoTitle=P("string", "The HTML meta title for SEO. Should be concise and relevant to the post topic."),
        SeoSummary=P("string", "The HTML meta description for SEO. Provides a brief summary of the post."),
        Slug=P("string", "A human-readable and SEO-friendly URL slug for the post. It is typically constructed using hyphens to separate words and should be unique."))

# ---- multiple_191: 'July 3, 2026' becomes the schema's DD-MM-YYYY '03-07-2026'; 4 tools, three of them unrelated
dice = F("dice_total_odds", "Computes the probability of a given total when rolling several dice." + PY,
         sides=P("integer", "The number of sides on each die."), dice_count=P("integer", "The number of dice rolled."),
         target_total=P("integer", "The total to reach."))
interest = F("compound_interest_value", "Calculate the value of an investment compounded yearly." + PY,
             principal=P("float", "The initial amount invested."), annual_rate=P("float", "The yearly interest rate as a decimal."),
             years=P("integer", "The number of years the money stays invested."))
tower = F("lighthouse_range_estimate", "Estimate how far a lighthouse beam can be seen at sea." + PY,
          tower_height_m=P("float", "The height of the lamp above sea level, in metres."), observer_height_m=P("float", "The height of the observer's eyes, in metres."))
cabin = F("book_cabin", "Book a cabin in a specific lodge with particular preferences." + PY,
          lodge_name=P("string", "The name of the lodge."), location=P("string", "The location of the lodge."),
          cabin_type=P("string", "The type of cabin preferred."), start_date=P("string", "The starting date of the stay in format DD-MM-YYYY."),
          stay_duration=P("integer", "The duration of the stay in days."),
          view=P("string", "The preferred view from the cabin, can be ignored if no preference. If none provided, the default is 'No preference'.", default="No preference"))

# ---- parallel_108: 'in-depth' is detailed=True, 'brief' is False (the default), one call per mineral
mineral = F("geology.get_mineral_profile", "Retrieve information about the crystal structure and properties of a specific mineral." + PY,
            mineral=P("string", "The mineral you want information about."),
            in_depth=P("boolean", "Indicate if you want an in-depth description of the mineral.", default=False))

# ---- parallel_89: three routes, each with its own mode; 'back to my cabin' resolves to Boulder
trail = F("trail_router.plan", "Plan a route on foot from one location to another." + PY,
          origin=P("string", "The starting point of the walk."), destination=P("string", "The destination point of the walk."),
          mode=P("string", "Type of route to use (e.g., shortest, scenic). Default is shortest.", enum=["shortest", "scenic"]))

# ---- parallel_multiple_151: four calls: date in words becomes MM-DD-YYYY; 'British pounds' / 'Japanese yen' become currency codes; lists
villa = F("reserve_villa", "Reserve a room in a specific villa or inn with particular preferences." + PY,
          villa_name=P("string", "The name of the villa or inn."), destination=P("string", "The location of the villa."),
          room_style=P("string", "The style of room preferred."), start_date=P("string", "The starting date of the stay in format MM-DD-YYYY."),
          stay_duration=P("integer", "The duration of the stay in days."),
          view=P("string", "The preferred view from the room, can be ignored if no preference. If none provided, the default is 'No preference'.", default="No preference"))
fx = F("fx.convert_amount", "Retrieve the latest conversion between two specified currencies." + PY,
       pay_currency=P("string", "The currency you are converting from."), get_currency=P("string", "The currency you are converting to."),
       sum_amount=P("integer", "The amount to be converted. If omitted, default to a rate of 1 unit.", default=1))
pharmacy = F("pharmacy.order", "Order specified items from a pharmacy location." + PY,
             store=P("string", "The location of the pharmacy, e.g. Eugene, OR."), items=P("array", "List of items to order.", items="string"),
             counts=P("array", "Quantity of each item in the order list.", items="integer"))
echo = F("sound_travel_time", "Calculate the time taken for sound to travel a given distance." + PY,
         distance_km=P("float", "The distance the sound travels, in kilometres."),
         speed_of_sound=P("integer", "The speed of sound in air, in m/s. Default value is 343 m/s.", default=343))

# ---- parallel_multiple_154: 'King County' for a county param, state left to its default; rounding digits from words; 3 tools
boat_val = F("predict_boat_value", "Predict a used boat's price based on length, number of engines and year built." + PY,
             length_ft=P("integer", "Length of the boat in feet."), engines=P("integer", "Number of engines on the boat."),
             year=P("integer", "Year when the boat was built."), port=P("string", "The home port or city of the boat."))
lien = F("lien_search", "Retrieve all liens involving a particular owner from a specified jurisdiction." + PY,
         owner=P("string", "The owner involved in the liens."), county=P("string", "The jurisdiction for the lien search."),
         state=P("string", "The state for the lien search. Default is Washington.", default="Washington"))
raffle = F("raffle_odds", "Calculate the probability of winning a raffle." + PY,
           total_tickets=P("integer", "Total number of tickets sold."), winning_tickets=P("integer", "Number of tickets that win a prize."),
           decimals=P("integer", "Number of decimal places to round the result to.", default=2))

# ---- parallel_multiple_185: two calls to one tool, then two searches; 'alphabetically' enum, dates in words -> YYYY-MM-DD, states
works = F("harbor_gallery.get_top_works", "Fetches the list of popular works at the Harbor Gallery." + PY,
          count=P("integer", "The number of works to fetch"),
          order_by=P("string", "The criteria to sort the results on. Default is 'popularity'.", enum=["popularity", "chronological", "alphabetical"]))
patent = F("patent_search", "Search for patent filings related to a specific company within a specified region and time range." + PY,
           filer=P("string", "The company that filed the patent."),
           filed_from=P("string", "Start of the date range for when the patent was filed, in the format 'YYYY-MM-DD'."),
           region=P("string", "Location where the patent was filed."),
           stage=P("string", "The status of the patent. Default is 'pending'.", enum=["pending", "granted", "rejected"]))

# ---- parallel_multiple_89: four calls over two tools; each call carries its own cost cap; the item list may come in any order
ride = F("ride_finder.get_trips", "Find a ride from source to destination with an optional cost limit." + PY,
         pickup=P("string", "The starting point of the journey"), dropoff=P("string", "The endpoint of the journey"),
         fare_cap=P("float", "The maximum cost of the ride. It is optional", default=20.0))
market = F("market_delivery.place_order", "Order items from a specific store with an optional delivery cost limit." + PY,
           shop=P("string", "The location of the store"), basket=P("array", "List of items to order", items="string"),
           delivery_cap=P("float", "The maximum delivery cost. It is optional", default=8.0))
ITEMS = ["oats", "honey", "bananas", "almonds"]

# ---- simple_python_267: 'best rated' becomes the enum 'high'; the craft is the free string; 'upcoming month' leaves month empty
fair = F("craft_fair.find", "Locate the most popular craft fairs based on criteria like location, craft and month." + PY,
         location=P("string", "The city and state where the fair is held, e.g., Austin, TX."),
         craft=P("string", "The craft the fair is showing e.g., weaving."),
         month=P("string", "The month of the fair. Default value will return upcoming events if not specified.", default=""),
         user_ratings=P("string", "Select fairs with user rating threshold. Default is 'low'", enum=["low", "average", "high"]))

# ---- simple_python_283: 'in good condition' is the capitalised enum 'Good'; model kept whole
piano = F("piano_price.find", "Retrieve the price of a specific used piano model based on its condition and location." + PY,
          instrument=P("string", "The model of the piano."), shape=P("string", "The condition of the piano.", enum=["Fair", "Good", "Excellent"]),
          area=P("string", "The location where the piano is being sold."))

TASKS = [
    tw(A("st224", "live_simple", [carpool],
         "Necesito un auto tipo 'Roomy' desde Calle Olmo 214, Tucson, AZ 85701 y no quiero esperar más de 7 minutos.",
         [G(carpool, loc=alt("Calle Olmo 214, Tucson, AZ", "Calle Olmo 214, Tucson, AZ 85701"), tier="roomy", wait_limit=7)]),
       "live_simple_26-6-0", "a Spanish request: the tier 'Roomy' becomes the lower-case enum 'roomy' and '7 minutos' the integer 7"),
    tw(A("st225", "live_simple", [coffee],
         "Do you have any pour-over lots in stock? With a caramel aroma and a mildly sour taste. It should be dark roasted, preferably from "
         "Harbor roasters. Keep everything else at its usual setting. Anything you would suggest?",
         [G(coffee, roaster=alt("Harbor", "Harbor roasters", "Harbor Roasters", "Roasters Harbor"), taste="mildly sour", aroma="caramel",
            roast="dark", style=alt("pour-over", "pour over"))]),
       "live_simple_49-21-1", "values are lifted from a chatty sentence: the style 'pour-over' (not 'lots'), the roaster 'Harbor', defaults left alone"),
    tw(A("st226", "live_simple", [cms],
         "I need to publish a post about sourdough starters. The heading should be 'Feeding Your Sourdough Starter', and the body text should read "
         "'Feed a mature starter once a day and a young starter twice a day.' Can you set the SEO title as 'Sourdough Starter Feeding Guide for "
         "Beginners' and the SEO summary to 'A simple schedule for feeding and keeping a healthy sourdough starter'? Also, for the URL use the "
         "words sourdough starter feeding guide.",
         [G(cms, Heading="Feeding Your Sourdough Starter", Body="Feed a mature starter once a day and a young starter twice a day.",
            SeoTitle="Sourdough Starter Feeding Guide for Beginners",
            SeoSummary="A simple schedule for feeding and keeping a healthy sourdough starter", Slug="sourdough-starter-feeding-guide")]),
       "live_simple_80-41-0", "the URL given as words becomes the hyphenated slug 'sourdough-starter-feeding-guide'; the other texts are copied exactly"),
    tw(A("st227", "multiple", [dice, interest, tower, cabin],
         "Book a deluxe cabin at Pine Ridge Lodge, Banff, with a mountain view for 4 days starting from July 3, 2026.",
         [G(cabin, lodge_name="Pine Ridge Lodge", location=alt("Banff", "Banff, Canada", "Banff, AB"), cabin_type=alt("deluxe", "Deluxe"),
            start_date="03-07-2026", stay_duration=4, view=alt("mountain", "mountain view"))]),
       "multiple_191", "'July 3, 2026' is written in the schema's DD-MM-YYYY format as '03-07-2026'; the other three tools are unrelated"),
    tw(A("st228", "parallel", [mineral],
         "Can you give me an in-depth profile of quartz and then compare it with a brief profile of feldspar?",
         [G(mineral, mineral="quartz", in_depth=True), G(mineral, mineral="feldspar")]),
       "parallel_108", "'in-depth' is in_depth=True for quartz and 'brief' leaves it False for feldspar: one call each"),
    tw(A("st229", "parallel", [trail],
         "Can you plan the shortest route from my cabin in Boulder to the ranger station in Nederland, then a scenic route from Nederland to "
         "Brainard Lake, and finally the shortest route back to my cabin from Brainard Lake?",
         [G(trail, origin=alt("Boulder", "my cabin in Boulder"), destination=alt("Nederland", "the ranger station in Nederland"), mode="shortest"),
          G(trail, origin=alt("Nederland", "the ranger station in Nederland"), destination="Brainard Lake", mode="scenic"),
          G(trail, origin="Brainard Lake", destination=alt("Boulder", "my cabin in Boulder"), mode="shortest")]),
       "parallel_89", "three calls, each with its own mode; 'back to my cabin' resolves to Boulder"),
    tw(A("st230", "parallel_multiple", [villa, fx, pharmacy, echo],
         "You are planning a trip to Kyoto, Japan. You want to stay at the 'Gion Garden Ryokan' in a tatami room for 7 days starting from March 20th, "
         "2027, and you would like a garden view. How would you reserve it? After that, you want to know how much 500 British pounds would be in "
         "Japanese yen, so find the latest rate. On your way to the inn you want to stop by a pharmacy in Portland, OR to order 2 boxes of bandages "
         "and 1 bottle of sunscreen. Lastly, how long would it take sound to travel 5.5 kilometres, given a speed of sound of 343 m/s?",
         [G(villa, villa_name="Gion Garden Ryokan", destination=alt("Kyoto, Japan", "Kyoto"), room_style="tatami", start_date="03-20-2027",
            stay_duration=7, view=alt("garden", "garden view")),
          G(fx, pay_currency=alt("GBP", "British Pounds", "British Pound"), get_currency=alt("JPY", "Japanese Yen", "Yen"), sum_amount=500),
          G(pharmacy, store=alt("Portland, OR", "Portland"), items=alt(["bandages", "sunscreen"], ["bandage", "sunscreen"]), counts=[2, 1]),
          G(echo, distance_km=5.5, speed_of_sound=alt(343, ""))]),
       "parallel_multiple_151", "the date in words becomes MM-DD-YYYY; currency names become codes; parallel item and quantity lists stay aligned"),
    tw(A("st231", "parallel_multiple", [boat_val, lien, raffle],
         "You're considering buying a used boat in Seattle, Washington. It was built in 2009, is 28 feet long and has 2 engines, and you want its "
         "predicted price. After buying it, you also want to know about any liens involving the previous owner, Ms. Ana Reyes, in King County. "
         "Additionally, you're curious about the chance of drawing a winning raffle ticket when there are 800 tickets and 12 of them win. You want "
         "the result rounded to 4 decimal places. Can you give me the predicted price, the liens, and the probability?",
         [G(boat_val, length_ft=28, engines=2, year=2009, port=alt("Seattle", "Seattle, WA", "Seattle, Washington")),
          G(lien, owner=alt("Ana Reyes", "Ms. Ana Reyes"), county=alt("King", "King County"), state=alt("Washington", "WA", "")),
          G(raffle, total_tickets=800, winning_tickets=12, decimals=4)]),
       "parallel_multiple_154", "'King County' goes in the county param and the state is left to its default; 'rounded to 4 decimal places' is decimals=4"),
    tw(A("st232", "parallel_multiple", [works, patent],
         "Could you first fetch the top 8 works at the Harbor Gallery sorted alphabetically and then the top 3 works sorted by popularity? After "
         "that, could you search for pending patents filed by Samsung in Texas starting from March 3, 2019? Lastly, could you also find any "
         "granted patents filed by Tesla in Nevada starting from July 9, 2017?",
         [G(works, count=8, order_by="alphabetical"), G(works, count=3, order_by="popularity"),
          G(patent, filer="Samsung", filed_from="2019-03-03", region=alt("Texas", "TX"), stage="pending"),
          G(patent, filer="Tesla", filed_from="2017-07-09", region=alt("Nevada", "NV"), stage="granted")]),
       "parallel_multiple_185", "'alphabetically' is the enum 'alphabetical'; dates in words become YYYY-MM-DD; one call per request"),
    tw(A("st233", "parallel_multiple", [ride, market],
         "Help me line up my evening. First a ride from my flat at 18 Birch Lane to the gym at 92 Cedar Road, capped at $12. Then an order of "
         "oats, honey, bananas and almonds from the Trader Joe's at 400 Harbor Street, with delivery capped at $6. After that a ride from the "
         "gym to my sister's place at 7 Willow Court, capped at $15. Finally a ride from my sister's place back to my flat, capped at $9.",
         [G(ride, pickup="18 Birch Lane", dropoff="92 Cedar Road", fare_cap=12.0),
          G(market, shop="400 Harbor Street", basket=alt(*[list(p) for p in permutations(ITEMS)]), delivery_cap=6.0),
          G(ride, pickup="92 Cedar Road", dropoff="7 Willow Court", fare_cap=15.0),
          G(ride, pickup="7 Willow Court", dropoff="18 Birch Lane", fare_cap=9.0)]),
       "parallel_multiple_89", "each call carries its own cost cap; the return ride resolves 'my flat' to the first address; the item list is a free array"),
    tw(A("st234", "simple_python", [fair], "Find the best rated glassblowing fair happening in Santa Fe in the upcoming month.",
         [G(fair, location="Santa Fe, NM", craft="glassblowing", month="", user_ratings="high")]),
       "simple_python_267", "'best rated' becomes the enum 'high'; 'upcoming month' leaves month empty; the city is written 'Santa Fe, NM'"),
    tw(A("st235", "simple_python", [piano], "Find the price of a used Yamaha U1 piano in good condition around Denver.",
         [G(piano, instrument="Yamaha U1", shape="Good", area=alt("Denver", "Denver, CO", "Denver, Colorado"))]),
       "simple_python_283", "'in good condition' becomes the capitalised enum 'Good'; 'around Denver' is the location 'Denver'"),
]
