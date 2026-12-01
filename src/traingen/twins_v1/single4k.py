"""Single-turn twins, batch 4k (2026-11-30): value_wrong and wrong_function parents plus the first too_few_calls twin. A category
inferred from a topic, the one of three near-identical readings tools that fits ('summarised in 15-minute intervals'), a
getaway planner chosen over a sorter, a regression family chosen without a forest hint, parallel searches across two tools,
a distractor tool in a two-call request, and a memory lookup followed by a message. Same tool counts and schema styles as the parents."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


# ---- simple_python_367: the category is inferred from the topic ('Python' -> programming); 'under 10 hours' is 10; 1 tool
course = F("find_course", "Find an online course based on the level, the subject category and the time constraint." + PY,
           level=P("string", "Level of the learner, e.g. beginner, intermediate, advanced."),
           category=P("string", "Subject category of the course. E.g. programming, languages, design."),
           hours=P("integer", "Time limit in hours to complete the course."))

# ---- live_multiple_1041-268-0: three near-identical readings tools; 'summarised in 15-minute intervals' selects the bucketed one
IV = [15, 120, 300, 900, 3600, 14400, 86400, 604800]
pr_latest = F("get_probe_readings_latest", "Return the latest available reading for each metric from all probes. The readings can be "
              "filtered by site, by probe serial number or by metric." + PY,
              perPage=P("integer", "The number of entries per page returned. Must be an integer within the range of 3 to 100."),
              afterToken=P("string", "A server-generated cursor for pagination marking the start of the page. Do not set it manually.", default=""),
              beforeToken=P("string", "A server-generated cursor for pagination marking the end of the page. Do not set it manually.", default=""),
              siteIds=P("array", "Filter the returned data by site IDs.", items="string", default=[]),
              serials=P("array", "Filter readings by probe serial numbers.", items="string", default=[]),
              metrics=P("array", "The types of readings to retrieve, such as 'humidity', 'temperature' or 'co2'. If not specified, all "
                                 "available metrics are returned.", items="string", default=[]))
pr_bucket = F("get_probe_readings_bucketed", "Retrieves all reported probe readings within a specified timespan, summarised in the given "
              "time intervals." + PY,
              perPage=P("integer", "The number of entries per page returned. Must be a minimum of 3 and a maximum of 100."),
              afterToken=P("string", "A server-defined token marking the start of the page. Not to be set manually.", default=""),
              beforeToken=P("string", "A server-defined token marking the end of the page. Not to be set manually.", default=""),
              siteIds=P("array", "Filters readings by site IDs.", items="string", default=[]),
              serials=P("array", "Filters readings by probe serial numbers.", items="string", default=[]),
              metrics=P("array", "The types of readings to retrieve. Defaults to all types if not provided.", items="string", default=[]),
              timespan=P("integer", "The duration for which data will be retrieved, in seconds. Must not exceed 730 days and 12 hours."),
              t0=P("string", "The start of the timespan, as an ISO 8601 timestamp. The maximum lookback is 365 days and 6 hours.", default=""),
              t1=P("string", "The end of the timespan, as an ISO 8601 timestamp. Must be within 730 days and 12 hours after t0.", default=""),
              interval=P("integer", "The time interval, in seconds, for the returned data. Valid values are 15, 120, 300, 900, 3600, "
                                    "14400, 86400 and 604800.", enum=IV, default=86400),
              models=P("array", "Filters readings by one or more probe models.", items="string", default=[]))
pr_raw = F("get_probe_readings_raw", "Return all reported readings from probes within a specified timespan, sorted by timestamp, "
           "without any summarising." + PY,
           perPage=P("integer", "The number of entries per page returned. Must be between 3 and 100.", default=10),
           afterToken=P("string", "A server-side token marking the start of the page.", default=""),
           beforeToken=P("string", "A server-side token marking the end of the page.", default=""),
           siteIds=P("array", "Filter the data by site IDs.", items="string", default=[]),
           serials=P("array", "Filter readings by probe serial numbers.", items="string", default=[]),
           metrics=P("array", "Types of readings to retrieve. If omitted, all available types are returned.", items="string", default=[]),
           timespan=P("integer", "The duration for which data will be fetched, in seconds. Must be at most 604800 seconds (7 days)."),
           t0=P("string", "The start of the timespan, as an ISO 8601 timestamp. The span must be consistent with the timespan."),
           t1=P("string", "The end of the timespan, as an ISO 8601 timestamp.", default=""))

# ---- live_multiple_177-74-0: a planning request, not a sorter; 2 tools
getaway = F("plan_getaway", "Retrieve getaway details for a starting location, including possible destinations, estimated costs and "
            "travel warnings." + PY,
            origin=P("string", "The starting location for the getaway, in the format of 'City, State', such as 'Austin, TX' or 'Boise, ID'."))
rev_array = F("reverse_array", "Reverses the order of an array of integers." + PY,
              array=P("array", "An array of integers to be reversed.", items="integer"),
              in_place=P("boolean", "Whether to reverse the array in place. Defaults to false.", default=False))

# ---- multiple_178: find the tile of a given value and suit; 4 tools
unit_conv = F("distance_unit.convert", "Convert a distance from one unit to another." + PY,
              amount=P("float", "The distance to be converted."), source_unit=P("string", "The unit to convert from, e.g. 'km', 'mile'."),
              target_unit=P("string", "The unit to convert to, e.g. 'km', 'mile'."))
bakery = F("bakery.locate", "Locate local bakeries based on the city and the items they have available." + PY,
           city=P("string", "The city or locality where the bakery needs to be located."),
           items=P("array", "Types of baked items the bakery should have.", items="string"))
tile_find = F("find_tile_in_set", "Locate a particular tile in a mahjong set based on its value and suit." + PY,
              value=P("string", "Value of the tile (e.g. One, Eight, Nine)."), suit=P("string", "Suit of the tile (e.g. Bamboo, Dots, Characters)."),
              tile_set=P("array", "The set of tiles. If not provided, a standard 136-tile set is used by default.", items="string", default=[]))
transpose = F("scale.transpose", "Transpose a note by a number of semitones." + PY,
              note=P("string", "The note to transpose, e.g. 'C', 'F#'."), semitones=P("integer", "The number of semitones to move."),
              direction=P("string", "The direction of the move, 'up' or 'down'.", default="up"))

# ---- multiple_53: a plain linear trend is wanted; no forest, no trees: the regression family is the simpler one; 2 tools
fit_linear = F("fit_linear_trend", "Applies a linear regression to a set of independent variables to make a prediction." + PY,
               drivers=P("array", "The independent variables.", items="string"),
               target=P("string", "The dependent variable."),
               years_ahead=P("integer", "The number of years to forecast. Default 1.", default=1))
fit_forest = F("fit_forest_trend", "Applies a random forest regression to a set of independent variables to make a prediction." + PY,
               drivers=P("array", "The independent variables.", items="string"),
               target=P("string", "The dependent variable."),
               trees=P("integer", "The number of trees in the forest. Default 1.", default=1),
               years_ahead=P("integer", "The number of years to forecast. Default 1.", default=1))

# ---- parallel_multiple_103: four searches over two lookup tools; a specialty is derived from the profession word
arch_search = F("architect.search", "Search for an architect based on design style and location." + PY,
                location=P("string", "The city and state, e.g. Seattle, WA"),
                style=P("string", "Design style of the architect. For example, 'Modern', 'Restoration', 'Sustainable'."))
dent_search = F("dentist.search", "Search for a dentist based on specialty and location." + PY,
                location=P("string", "The city and state, e.g. Seattle, WA"),
                specialty=P("string", "Dental specialty. For example, 'Orthodontics', 'Endodontics', 'Periodontics'."))

# ---- parallel_multiple_16: two calls, one distractor (lcm vs gcd); 3 tools
gcd = F("compute_gcd", "Compute the greatest common divisor of two numbers." + PY,
        first=P("integer", "The first number."), second=P("integer", "The second number."))
lcm = F("compute_lcm", "Compute the least common multiple of two numbers." + PY,
        first=P("integer", "The first number."), second=P("integer", "The second number."))
squares = F("list_perfect_squares", "List the perfect squares within a given range." + PY,
            low=P("integer", "The start of the range."), high=P("integer", "The end of the range."))

# ---- parallel_multiple_177: three calls over two tools, one with an array of event types and a period
paint_value = F("get_painting_value", "Retrieve the current market value of a particular painting by a specific artist." + PY,
                painting=P("string", "The name of the painting."), artist=P("string", "The name of the artist who painted it."))
sci_events = F("science.list_discoveries", "Retrieve key scientific discoveries within a specific period for a certain country." + PY,
               country=P("string", "The name of the country for which discoveries are queried."),
               start_year=P("integer", "Start year of the period."), end_year=P("integer", "End year of the period."),
               discovery_type=P("array", "Types of discovery. If none is provided, all types are considered.", items="string", default=[]))

# ---- parallel_multiple_75: five calls: three legs of a trip with a method each, and two club lookups
club_find = F("book_club_details.find", "Provides details about a book club, including its location." + PY,
              title=P("string", "The name of the book club."), town=P("string", "The town in which the book club is located."),
              event_name=P("string", "The event hosted by the club.", default=""))
route_calc = F("route.calculate", "Determines the best route between two points." + PY,
               origin=P("string", "The starting point of the journey."), target=P("string", "The destination of the journey."),
               mode=P("string", "The mode used to calculate the route (default is 'fastest').",
                        enum=["fastest", "shortest", "balanced"], default="fastest"))

# ---- live_parallel_multiple_10-9-0: look something up in earlier conversations, then send a fixed message regardless; 8 tools
m_send = F("send_note", "Sends a message to a human user, supporting a full range of Unicode characters, including emojis." + PY,
           text=P("string", "The content of the message to be sent."),
           to=P("string", "The identifier of the recipient, such as a username, a phone number or an email address.", default="default@example.com"),
           priority=P("boolean", "Flag to indicate if the message should be sent with high priority.", default=False))
m_pause = F("pause_pings", "Temporarily ignore timed heartbeats for a specified duration." + PY,
            minutes=P("integer", "The duration in minutes for which heartbeats should be ignored. Between 1 and 3600."))
m_ask = F("ask_helper", "Sends a message to a basic AI assistant to ask questions and get responses." + PY,
          text=P("string", "The message to send, formatted as a complete English sentence."),
          followup=P("boolean", "Whether to request an immediate heartbeat after execution.", default=False))
m_append = F("notes_append", "Appends the given content to a specific section of the core memory." + PY,
             section=P("string", "The name of the memory section to be edited.", enum=["persona", "human"]),
             text=P("string", "The content to be appended to the memory."),
             followup=P("boolean", "If true, requests an immediate heartbeat after execution.", default=False))
m_replace = F("notes_replace", "Replace the contents of core memory. To delete memories, provide an empty string for the new content." + PY,
              section=P("string", "The section of the memory to be edited: 'persona' or 'human'."),
              old_text=P("string", "The string to be replaced. Must be an exact match of the existing content."),
              new_text=P("string", "The new content to write into the memory."),
              followup=P("boolean", "Whether to request an immediate heartbeat after execution."))
m_recall = F("history_search", "Searches the prior conversation history for occurrences of a specified string and returns the "
             "matching passages." + PY,
             phrase=P("string", "The search string to locate within the conversation history."),
             page_no=P("integer", "The page number of results to retrieve, where 0 is the first page.", default=0),
             followup=P("boolean", "When true, triggers an immediate heartbeat after execution.", default=False))
m_arch_ins = F("vault_store", "Adds an entry to the archival memory system." + PY,
               text=P("string", "Content to be archived."),
               followup=P("boolean", "If true, triggers an immediate heartbeat to confirm the insertion."))
m_arch_find = F("vault_search", "Performs a semantic search within archival memory data." + PY,
                phrase=P("string", "The search term used to query the archival memory."),
                page_no=P("integer", "The page number of search results to retrieve.", default=0),
                followup=P("boolean", "Whether to request an immediate heartbeat after execution."))

TASKS = [
    tw(A("st320", "simple_python", [course], "Find me a beginner course on Python that takes under 10 hours.",
         [G(course, level="beginner", category=alt("programming", "Programming", "coding", "computer science"), hours=10)]),
       "simple_python_367", "the required category is inferred from the topic ('Python' -> programming); 'under 10 hours' is 10"),
    tw(A("st321", "live_multiple", [pr_latest, pr_bucket, pr_raw],
         "Get the humidity readings, 20 per page, over the last 7200 seconds, summarised in 15-minute intervals, then call the method and "
         "bring back the response.",
         [G(pr_bucket, perPage=20, timespan=7200, metrics=["humidity"], interval=900)]),
       "live_multiple_1041-268-0", "'summarised' selects the bucketed tool (not latest, not raw); '15-minute intervals' is the enum 900; t0 and t1 stay unset"),
    tw(A("st322", "live_multiple", [rev_array, getaway],
         "I'm leaving from Boise, ID. Could you give me the rundown for a getaway: possible destinations, estimated costs and any travel warnings?",
         [G(getaway, origin="Boise, ID")]),
       "live_multiple_177-74-0", "the planning tool fits, not the array tool; the origin stays 'City, State'"),
    tw(A("st323", "multiple", [unit_conv, bakery, tile_find, transpose], "Find the tile 'Eight' of the 'Dots' suit in the mahjong set.",
         [G(tile_find, value="Eight", suit="Dots", tile_set=alt("", []))]),
       "multiple_178", "the tile lookup among three unrelated tools; value and suit as written, optional set left out"),
    tw(A("st324", "multiple", [fit_linear, fit_forest], "Forecast the average rent for the next 3 years based on vacancy rates and wage growth.",
         [G(fit_linear, drivers=alt(["vacancy rates", "wage growth"], ["vacancy_rates", "wage_growth"],
                                           ["vacancy rate", "wage growth"], ["vacancy_rate", "wage_growth"]),
            target=alt("average rent", "average_rent", "rent"), years_ahead=3)]),
       "multiple_53", "no forest or tree count is mentioned, so the linear tool; the forecast period is 3; variable names from the sentence"),
    tw(A("st325", "parallel_multiple", [arch_search, dent_search],
         "Can you find a modern architect in Denver, CO and then a restoration architect in Boston, MA? After that, I need a pediatric "
         "dentist in Phoenix, AZ and an orthodontist in Tampa, FL.",
         [G(arch_search, location="Denver, CO", style="Modern"), G(arch_search, location="Boston, MA", style="Restoration"),
          G(dent_search, location="Phoenix, AZ", specialty=alt("Pediatric", "Pediatrics", "Pediatric Dentistry", "Pediatric dentistry")),
          G(dent_search, location="Tampa, FL", specialty=alt("Orthodontics", "Orthodontic", "Orthodontist"))]),
       "parallel_multiple_103", "four searches over two tools: style words, and a specialty derived from 'pediatric dentist' / 'orthodontist'"),
    tw(A("st326", "parallel_multiple", [gcd, lcm, squares],
         "Work out the least common multiple of 18 and 24, and list the perfect squares from 10 to 200.",
         [G(lcm, first=alt(18, 24), second=alt(24, 18)), G(squares, low=10, high=200)]),
       "parallel_multiple_16", "two calls out of three tools: lcm (not the gcd distractor) and the squares in a range"),
    tw(A("st327", "parallel_multiple", [paint_value, sci_events],
         "First find the key discoveries related to 'Physics' and 'Chemistry' that took place in Germany between 1850 and 1920. After "
         "that, give me today's market price of the painting 'Water Lilies' by 'Claude Monet'. And finally, what is the "
         "market value of the painting 'The Starry Night' by 'Vincent van Gogh'?",
         [G(sci_events, country="Germany", start_year=1850, end_year=1920,
            discovery_type=alt(["Physics", "Chemistry"], ["Chemistry", "Physics"])),
          G(paint_value, painting="Water Lilies", artist="Claude Monet"),
          G(paint_value, painting="The Starry Night", artist="Vincent van Gogh")]),
       "parallel_multiple_177", "three calls over two tools: an array of types plus a year range, then the same value tool twice with different paintings"),
    tw(A("st328", "parallel_multiple", [club_find, route_calc],
         "Plan my day: I start from my home in Denver and go to a book club named 'Page Turners' in Boulder on the fastest route. Then I "
         "go to another named 'Spine and Co' in Fort Collins on a balanced route. Finally I return home on the shortest route. Please "
         "also give me the details of both book clubs.",
         [G(route_calc, origin="Denver", target="Boulder", mode=alt("fastest", "")),
          G(club_find, title="Page Turners", town="Boulder", event_name=alt("", "null")),
          G(route_calc, origin="Boulder", target="Fort Collins", mode="balanced"),
          G(club_find, title=alt("Spine and Co", "Spine & Co"), town="Fort Collins", event_name=alt("", "null")),
          G(route_calc, origin="Fort Collins", target="Denver", mode="shortest")]),
       "parallel_multiple_75", "five calls: three route legs with fastest / balanced / shortest and two club lookups with no event"),
    tw(A("st329", "live_parallel_multiple", [m_send, m_pause, m_ask, m_append, m_replace, m_recall, m_arch_ins, m_arch_find],
         "Could you find out from our previous conversations which cafe Ingrid suggested for lunch, and then, whatever the answer is, "
         "send her the message 'See you at noon!'?",
         [G(m_recall, phrase=alt("Ingrid lunch cafe", "Ingrid cafe lunch", "cafe Ingrid suggested", "cafe Ingrid suggested for lunch",
                                "Ingrid's lunch cafe", "lunch cafe", "cafe", "lunch", "Ingrid"),
            page_no=alt("", 0), followup=alt("", False)),
          G(m_send, text="See you at noon!", to="Ingrid", priority=alt("", False))]),
       "live_parallel_multiple_10-9-0", "two calls on a long tool list: a memory search first, then the fixed message to the named person regardless of the result"),
]
