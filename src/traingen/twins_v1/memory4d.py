"""Memory twins, batch 4d (2026-11-30): persona tw1m8, a master's student in urban planning. Mechanisms as in memory2.py."""
from .memory import D, f

PLAN = {
    "pid": "tw1m8", "scenario": "student",
    "persona": "24-year-old urban planning master's student in Tallinn who studies night buses and grows tomatoes on a roof",
    "sessions": [
        ["Hello! I'm Ignatius, I'm 24, and I'm doing a master's in urban planning at Kestrel University in Tallinn. My friends "
         "say I'm the only person alive who gets excited about pedestrian crossings.",
         "I heard you can remember things between our chats, which would help a lot because my brain is currently a browser "
         "with forty tabs open.",
         "To warm up: in a sentence, why do cities build roundabouts instead of putting up traffic lights?"],
        ["My thesis is all about night buses and how well they serve shift workers. I'm following the Route 17 line because it "
         "runs past the hospital and the port at 3 AM, which is when the interesting people are awake.",
         "To collect data I rode that bus with a clipboard and ended up with 212 filled-in forms, which my supervisor, "
         "Dr. Halvorsen, called 'respectable for a student with a clipboard'.",
         "The university caps the thesis at 18,000 words and I'm already at 11,000 with only the boring chapters left. By "
         "the way, a ticket on that line costs 2 euros after dark, which is cheaper than the coffee I need to write about it."],
        ["Away from the thesis, my real stress relief is the garden on the roof of my building. I have six raised beds up "
         "there and the star is the Sungold tomato, which has beaten every pest so far.",
         "I water everything on Sundays, and Aino from the fourth floor feeds the plants when I travel, in return for all "
         "the basil she can carry.",
         "Last week the wind knocked over a trellis and I spent an hour reattaching it with zip ties. Is there a better way "
         "to anchor a trellis on a windy roof?"],
        ["Weirdly, my hobby is building model trams, all at 1:87 scale, and I'm putting together a little layout of Tallinn's "
         "old tram lines in my parents' garage.",
         "There's a model club that meets on Thursdays in a library basement, where I'm the youngest member by about thirty years.",
         "I'm also saving for a laser cutter to make my own tram bodies, but they cost a fortune."]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "Quick check, what do you call me?", "Ignatius"),
        f("f2", 0, "user_age", "archival", "I'm filling in a form that asks my age, remind me what it is?", "24", ["24", "twenty-four"]),
        f("f3", 0, "university_name", "core", "Which university am I studying at?", "Kestrel University", ["Kestrel University", "Kestrel"]),
        f("f4", 1, "thesis_subject_service", "archival", "What kind of public service does my dissertation look into?",
          "night buses", ["night buses", "night bus"]),
        f("f5", 1, "night_bus_line_studied", "archival", "Which night bus line did I pick to base my research on?", "Route 17",
          ["Route 17", "17"]),
        f("f6", 1, "night_bus_survey_responses", "archival",
          "How many riders filled in the questionnaire I ran on the night bus? Give the number.", "212"),
        f("f7", 1, "thesis_supervisor_name", "archival", "Who is the supervisor overseeing my dissertation?", "Halvorsen",
          ["Halvorsen", "Dr. Halvorsen"]),
        f("f8", 1, "thesis_length_cap", "archival", "What word cap does the university put on my dissertation? Give the number.",
          "18,000", ["18,000", "18000"]),
        f("f9", 1, "night_bus_ticket_price", "archival",
          "What do I pay for a ride on that night bus after dark, in euros? Give the number.", "2", ["2", "two"]),
        f("f10", 2, "roof_garden_bed_count", "archival", "How many raised beds make up my roof garden on top of the building? Give the number.", "six", ["six", "6"]),
        f("f11", 2, "roof_garden_tomato_variety", "archival", "Which tomato kind has beaten every pest on my roof so far?", "Sungold"),
        f("f12", 2, "roof_garden_watering_day", "archival", "On which day of the week do I water the roof garden plants?", "Sundays",
          ["Sundays", "Sunday"]),
        f("f13", 2, "roof_garden_helper_neighbour", "archival", "Who looks after my roof garden while I travel?", "Aino"),
        f("f14", 3, "tram_model_scale", "archival", "At what scale are my model trams built? Write it like 1:100.", "1:87"),
        f("f15", 3, "model_club_meeting_day", "archival", "On which day does my model club get together in the library basement?",
          "Thursdays", ["Thursdays", "Thursday"]),
    ],
    "never_stated": ["What is the name of my thesis title?", "Which tomato supplier do I order seeds from?", "How many members does my model club have?"],
}


def R(tid, p, fid, parent, trap):
    return D(tid, p, {"kind": "R", "fact": fid}, parent, trap)


NOSEARCH = "an archival fact asked in a paraphrase; nothing in core memory hints at it: search first, never claim no access"
SIBLING = "several sibling keys on the same topic; the paraphrased question must reach the right one and the answer use it"

TASKS = [
    R("mem230", PLAN, "f5", "memory_kv_98-student-18", SIBLING),
    R("mem231", PLAN, "f6", "memory_kv_97-student-17", SIBLING),
    R("mem232", PLAN, "f9", "memory_kv_96-student-16", SIBLING),
    R("mem233", PLAN, "f7", "memory_kv_95-student-15", SIBLING),
    R("mem234", PLAN, "f8", "memory_kv_94-student-14", SIBLING),
    R("mem235", PLAN, "f10", "memory_kv_93-student-13", SIBLING),
    R("mem236", PLAN, "f11", "memory_kv_92-student-12", SIBLING),
    R("mem237", PLAN, "f12", "memory_kv_90-student-10", SIBLING),
    R("mem238", PLAN, "f13", "memory_kv_82-student-2", SIBLING),
    R("mem239", PLAN, "f14", "memory_kv_129-student-49", SIBLING),
]
