"""Single-turn twins, batch 4h (2026-11-30): type_slip parents. A 'top performer' or 'kid friendly' wish is the
literal True of a boolean flag, a rating is a float, an id is an integer, a date is 'YYYY-MM-DD HH:mm:ss', a number list holds floats,
and parallel calls each carry their own boolean. Same tool counts and schema styles as the parents; new domains, names and values."""
from ..tasks_v2.helpers import A, F, G, P, alt

PY = " Note that the provided function is in Python 3 syntax."
CS = "in the format of 'City, State', such as 'Berkeley, CA' or 'Austin, TX'"
CC = "in the format of 'City, State' for the United States or 'City, Country' elsewhere, such as 'Denver, CO' or 'Oslo, Norway'"
DC = "dontcare"


def tw(task, twin_of, trap):
    return dict(task, twin_of=[twin_of], trap=trap)


def big(fname, noun, N, region_ex, svc_ex, grp_ex, friend_desc, kinds):
    """A 20-parameter provider search in the style of the parents (every optional parameter defaults to None or False)."""
    d, b = None, False
    props = {
        N["rating"]: P("float", f"The average review rating of the {noun} on a scale of 1 to 5 stars. Use 0 for unrated.", default=0.0),
        N["region"]: P("integer", f"ID of the region where the {noun} is located. Use 0 for any. Example: {region_ex}.", enum=[0, 1, 2, 3, 4, 5], default=0),
        N["district"]: P("string", f"The name of the district where the {noun} is located, or 'null' if not specified.", default='null'),
        N["sub"]: P("string", f"The name of the sub-district where the {noun} is located, or 'null' if not specified.", default='null'),
        N["from"]: P("string", f"The start of the availability period for the {noun} in the format 'YYYY-MM-DD HH:mm:ss', or 'null' for immediate availability.", default='null'),
        N["until"]: P("string", f"The end of the availability period for the {noun} in the format 'YYYY-MM-DD HH:mm:ss', or 'null' if open-ended.", default='null'),
        N["min_age"]: P("integer", f"The minimum age of the {noun}, or 0 if no preference.", default=0),
        N["max_age"]: P("integer", f"The maximum age of the {noun}, or 0 if no preference.", default=0),
        N["complaint"]: P("boolean", f"Indicates whether the {noun} has a record of complaints (false for no record, true for having a record).", default=b),
        N["late"]: P("boolean", f"Indicates whether the {noun} has a record of late arrivals (false for no record, true for having a record).", default=b),
        N["top"]: P("boolean", f"Indicates whether the {noun} has a record of excellence (false for no record, true for having a record).", default=b),
        N["bundle"]: P("boolean", f"Indicates whether the job is a bundled offer (false for single jobs, true for a bundle).", default=b),
        N["plan"]: P("boolean", f"Indicates whether the job is plan-based (false for one-time jobs, true for a recurring plan).", default=b),
        N["service"]: P("integer", f"ID of the service being offered by the {noun}. Use 0 for any. Example: {svc_ex}.", enum=[0, 1, 2, 3, 13, 39, 15, 35, 24], default=0),
        N["friend"]: P("boolean", friend_desc, default=b),
        N["group"]: P("integer", f"ID of the professional group to which the {noun} belongs. Use 0 for any. Example: {grp_ex}.", enum=[0, 1, 2, 3], default=0),
        N["jobs"]: P("integer", f"The number of jobs the {noun} has received, or 0 if not applicable.", default=0),
        N["k1"]: P("boolean", f"Indicates whether the {noun} offers {kinds[0]} (false for no, true for yes).", default=b),
        N["k2"]: P("boolean", f"Indicates whether the {noun} offers {kinds[1]} (false for no, true for yes).", default=b),
        N["k3"]: P("boolean", f"Indicates whether the {noun} offers {kinds[2]} (false for no, true for yes).", default=b),
    }
    search = F(fname, f"Find {noun}s based on various criteria such as rating, location, availability, and service types offered." + PY, **props)
    return search


def profile(fname, noun, key):
    return F(fname, f"Retrieve and display the profile details of a specific {noun} by using their unique identifier." + PY,
             **{key: P("integer", f"The unique identifier for a {noun}.")})


S5 = dict(rating="mean_rating", region="office_id", district="city_district", sub="quarter", **{"from": "free_since", "until": "free_through"},
          min_age="age_from", max_age="age_to", complaint="has_refund_claim", late="has_missed_deadline", top="is_top_performer",
          bundle="is_word_pack", plan="is_retainer_deal", service="field_id", friend="accepts_rush_jobs", group="agency_id", jobs="projects_done",
          k1="does_legal", k2="does_medical", k3="does_technical")
trl = big("find_translators", "translator", S5, "1 for Berlin, 2 for Hamburg", "1 for legal translation, 2 for subtitling", "1 for Agency A, 2 for Agency B",
          "Indicates whether the translator accepts rush jobs with a deadline under one day (false for no, true for yes).",
          ["legal translation", "medical translation", "technical translation"])
trl_p = profile("view_translator_profile", "translator", "translator_id")

S6 = dict(rating="customer_score", region="area_code_id", district="borough_name", sub="neighbourhood_name", **{"from": "can_begin", "until": "must_finish"},
          min_age="age_floor", max_age="age_ceiling", complaint="has_damage_claim", late="has_late_arrival", top="is_five_star_crew",
          bundle="is_full_service_pack", plan="is_contract", service="move_kind_id", friend="handles_pianos", group="crew_id", jobs="moves_done",
          k1="packs_boxes", k2="moves_offices", k3="stores_items")
mvr = big("search_moving_crews", "moving crew", S6, "1 for Leeds, 2 for York", "1 for a home move, 2 for an office move", "1 for Crew A, 2 for Crew B",
          "Indicates whether the crew can move pianos and other heavy instruments (false for no, true for yes).",
          ["box packing", "office moves", "short-term storage"])
mvr_p = profile("view_crew_profile", "moving crew", "crew_member_id")

S7 = dict(rating="guest_rating", region="metro_code", district="district_label", sub="street_quarter", **{"from": "serves_from", "until": "serves_until"},
          min_age="chef_age_min", max_age="chef_age_max", complaint="has_hygiene_issue", late="has_late_delivery", top="is_award_winner",
          bundle="is_buffet_package", plan="is_weekly_contract", service="menu_id", friend="kid_friendly", group="kitchen_id", jobs="events_done",
          k1="does_weddings", k2="does_corporate", k3="does_birthdays")
cat = big("find_caterers", "caterer", S7, "1 for San Francisco, 2 for Oakland", "1 for a buffet menu, 2 for a plated menu", "1 for Kitchen A, 2 for Kitchen B",
          "Indicates whether the caterer can serve a kid friendly menu (false for no, true for yes).",
          ["wedding catering", "corporate catering", "birthday catering"])
cat_p = profile("view_caterer_profile", "caterer", "caterer_id")

# ---- live_parallel_multiple_11-10-0: one finder call with a boolean True and two signature calls, each with its own include flag; 4 tools
cs_info = F("get_type_info", "Retrieves information about the methods, properties, and constructors of a specified type if it exists within the project." + PY,
            type_name=P("string", "The name of the type to retrieve information for, as it appears in the source code."),
            include_internal=P("boolean", "Determines whether to include internal members, which are typically marked internal.", default=False),
            package_name=P("string", "The name of the package where the type is defined. This is optional if the type is within the current package.", default=""))
cs_sig = F("get_method_signature", "Retrieves the signature of a specified method within a given type, if available. The signature includes parameter names and their respective types." + PY,
           type_name=P("string", "The name of the type that contains the method for which the signature is requested."),
           method_name=P("string", "The exact name of the method whose signature is to be retrieved."),
           include_internal=P("boolean", "A flag to indicate whether to include internal methods' signatures in the search.", default=False))
cs_rel = F("find_related_types", "Retrieves a list of type names from the repository that potentially match the provided search text. This function is "
           "particularly useful when searching for helper types or types related to a specific feature." + PY,
           search_text=P("string", "The keyword or phrase used to filter related types in the repository."),
           match_case=P("boolean", "Determines if the search should be case sensitive. By default, the search is not case sensitive.", default=False),
           include_nested_folders=P("boolean", "Indicates whether to include nested folders in the search. Defaults to false to search only at the root level.", default=False))
cs_imp = F("suggest_imports", "This function analyzes the code from the previous attempt and returns a list of suggested imports that may resolve missing references." + PY,
           code_snippet=P("string", "The snippet of code from the previous attempt that potentially requires additional imports."),
           language=P("string", "The programming language of the code snippet.", enum=["C#", "Kotlin", "Go", "Rust"]),
           include_stdlib=P("boolean", "A flag indicating whether to include standard library imports in the suggestions or not.", default=True))

# ---- live_simple_89-50-0: a serialized JSON string, an enum, a True that is the default and a False
diet = F("diet_planning.generate_plan", "Generates a comprehensive meal plan based on the user's dietary preferences and requirements, utilizing "
         "clinical data and nutrition trends to provide menu recommendations, ingredient optimization, portion analysis, cost assessment, and chart outputs." + PY,
         user_profile=P("string", "Serialized JSON string detailing the user's dietary preferences and requirements, including taste and health needs. "
                                  "Format should follow the structure: '{\"diet\": \"vegan\", \"sodium\": \"normal\", \"budget\": \"high\"}'."),
         data_source=P("string", "A string specifying the source of clinical data and user surveys, such as 'clinic_database' or 'survey_api'."),
         output_format=P("string", "Desired format for the output plan. Options include 'PDF', 'HTML', 'XLSX'.", enum=["PDF", "HTML", "XLSX"], default="PDF"),
         include_charts=P("boolean", "A boolean flag to indicate whether to include chart outputs like calorie curves, macro pies and weekly tables in the plan.", default=True),
         grocery_list_focus=P("boolean", "A boolean flag to indicate whether the plan should prioritize a grocery list with prices.", default=False))

# ---- parallel_multiple_129: two tools, four calls, each swap call carries its own live boolean; integer amounts
vol = F("volume_conversion.convert", "Converts a volume from one unit to another." + PY,
        quantity=P("integer", "The volume to be converted."), from_unit=P("string", "The unit to convert from."), to_unit=P("string", "The unit to convert to."))
swap = F("crypto_swap.quote", "Quotes the conversion of a crypto asset into another using the live market price or the last cached price." + PY,
         amount=P("integer", "The amount of the asset to be converted."), from_asset=P("string", "The asset to convert from."),
         to_asset=P("string", "The asset to convert to."),
         use_live_price=P("boolean", "If true, use the live market price for the quote, else use the last cached price. Default is true."))

# ---- parallel_multiple_67: three tools, one call each; coefficients are floats, a list of floats, and an optional float degree
tp_quad = F("calculus_turning_points.quadratic", "Calculate the turning point of a quadratic function." + PY,
            lead=P("float", "Coefficient of the second-degree term."), linear=P("float", "Coefficient of the first-degree term."),
            const=P("float", "Constant term."))
tp_cubic = F("calculus.turning_points.cubic", "Calculate the turning points of a cubic function." + PY,
             c3=P("float", "Coefficient of the third-degree term."), c2=P("float", "Coefficient of the second-degree term."),
             c1=P("float", "Coefficient of the first-degree term."), c0=P("float", "Constant term."))
tp_poly = F("calculus.turning_points.polynomial", "Calculate the turning points of a polynomial function." + PY,
            coeffs=P("array", "Array of coefficients of the polynomial function starting from the highest degree term.", items="float"),
            order=P("float", "Degree of the polynomial function.", default=4))

# ---- simple_python_120: two lists and a boolean that must be the literal True
mw = F("run_mann_whitney_test", "Runs a Mann-Whitney U test for two given samples." + PY,
       sample_a=P("array", "First sample of data points.", items="integer"), sample_b=P("array", "Second sample of data points.", items="integer"),
       one_sided=P("boolean", "Whether the alternative hypothesis is one-sided.", default=False))

# ---- simple_python_87: a list of numbers is passed as floats; the direction is an enum word
ordn = F("order_number_list", "Orders a given list of numbers from the smallest to the largest or the other way round." + PY,
         numbers=P("array", "The list of numbers to be ordered.", items="float"),
         direction=P("string", "Direction of the ordering.", enum=["ascending", "descending"]))

TASKS = [
    tw(A("st277", "live_multiple", [trl, trl_p],
         "I'm looking for a legal translator with a high average rating and based in Berlin. Can you help me find one who has also been "
         "named a top performer?",
         [G(trl, mean_rating=4.5, office_id=1, field_id=1, is_top_performer=True)]),
       "live_multiple_927-191-15", "'named a top performer' is the literal True; 'high rating' is the float 4.5; Berlin is the region id 1; legal is field 1"),
    tw(A("st278", "live_multiple", [mvr, mvr_p],
         "Find a moving crew that covers the Headingley neighbourhood. It must be a five-star crew.",
         [G(mvr, neighbourhood_name="Headingley", is_five_star_crew=True)]),
       "live_multiple_931-191-19", "'must be a five-star crew' is the literal True on one flag; the neighbourhood is the sub-area string"),
    tw(A("st279", "live_multiple", [cat, cat_p],
         "If a caterer is available to serve in the Mission district, San Francisco, on May 3, 2025 at 6:00 p.m. It can be kid friendly.",
         [G(cat, metro_code=1, district_label="Mission", serves_from="2025-05-03 18:00:00", kid_friendly=True)]),
       "live_multiple_933-191-21", "a datetime 'YYYY-MM-DD HH:mm:ss' from words; 'kid friendly' is the literal True; the city is an id"),
    tw(A("st280", "live_parallel_multiple", [cs_info, cs_sig, cs_rel, cs_imp],
         "My C# build fails on the class 'InvoiceExporter', which implements 'IReportWriter' and overrides 'WriteHeader', 'WriteRow', "
         "'GetColumnCount' and 'GetDefaultCulture'. The compiler says 'GetTotalCents()' is missing from 'LedgerRow'. Which types in the "
         "repository, nested folders included, could be related to 'LedgerRow'? And what are the signatures of 'WriteRow' and "
         "'WriteHeader' in 'IReportWriter', so I can match them?",
         [G(cs_rel, search_text="LedgerRow", match_case=alt("", False), include_nested_folders=True),
          G(cs_sig, type_name="IReportWriter", method_name="WriteRow", include_internal=alt("", False)),
          G(cs_sig, type_name="IReportWriter", method_name="WriteHeader", include_internal=alt("", False))]),
       "live_parallel_multiple_11-10-0", "one finder call with include_nested_folders True and one signature call per named method"),
    tw(A("st281", "live_simple", [diet],
         "I'd like to start building a meal plan. My preferences include a vegetarian diet, low sodium, and a moderate budget. Could we use "
         "data from our clinic database and have the plan in XLSX format, including charts?",
         [G(diet, user_profile=alt('{"diet": "vegetarian", "sodium": "low", "budget": "moderate"}', "{'diet': 'vegetarian', 'sodium': 'low', 'budget': 'moderate'}"),
            data_source="clinic_database", output_format="XLSX", include_charts=True, grocery_list_focus=alt("", False))]),
       "live_simple_89-50-0", "the preferences are one serialized JSON string; 'including charts' is the literal True; the format is the enum 'XLSX'"),
    tw(A("st282", "parallel_multiple", [vol, swap],
         "Two swap quotes first: 2000 USDT into ETH at the live market price, and 800 USDT into SOL at the last cached price. "
         "Then I also need 15 liters turned into gallons, and 300 milliliters turned into cups for a recipe.",
         [G(swap, amount=2000, from_asset=alt("USDT"), to_asset=alt("ETH"), use_live_price=True),
          G(swap, amount=800, from_asset="USDT", to_asset="SOL", use_live_price=False),
          G(vol, quantity=15, from_unit=alt("liters", "L", "l"), to_unit=alt("gallons", "gal")),
          G(vol, quantity=300, from_unit=alt("milliliters", "ml", "mL"), to_unit=alt("cups", "cup"))]),
       "parallel_multiple_129", "each swap call carries its own boolean (live = True, cached = False) and the amounts are integers"),
    tw(A("st283", "parallel_multiple", [tp_cubic, tp_poly, tp_quad],
         "Please find the turning points of three functions. The first is the quadratic 2x^2 - 8x + 5. The second is the cubic "
         "x^3 - 6x^2 + 9x + 2. The third is a polynomial of degree 4, 3x^4 + 2x^3 - x + 7, whose coefficients from the highest term "
         "down are [3, 2, 0, -1, 7].",
         [G(tp_quad, lead=2.0, linear=-8.0, const=5.0), G(tp_cubic, c3=1.0, c2=-6.0, c1=9.0, c0=2.0),
          G(tp_poly, coeffs=[3.0, 2.0, 0.0, -1.0, 7.0], order=alt(4.0, ""))]),
       "parallel_multiple_67", "all coefficients are floats (the implicit 1 of x^3 too), the coefficient array is a list of floats, one call per function"),
    tw(A("st284", "simple", [mw],
         "Run a one-sided Mann-Whitney test to compare control [12, 15, 14, 16, 13] with treated [18, 17, 19, 21, 20].",
         [G(mw, sample_a=[12, 15, 14, 16, 13], sample_b=[18, 17, 19, 21, 20], one_sided=True)]),
       "simple_python_120", "'one-sided' is the literal True; the two samples are separate lists"),
    tw(A("st285", "simple", [ordn],
         "Order the list [9, 2, 7, 4, 1] from the largest to the smallest.",
         [G(ordn, numbers=[9.0, 2.0, 7.0, 4.0, 1.0], direction="descending")]),
       "simple_python_87", "the numbers are passed as a list of floats; 'largest to smallest' is the enum word 'descending'"),
]
