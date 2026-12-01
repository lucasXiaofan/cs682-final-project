"""Memory twins, batch 4c (2026-11-30): persona tw1m7, a master's student in urban forestry. Mechanisms as in memory2.py."""
from .memory import D, f

FOREST = {
    "pid": "tw1m7", "scenario": "student",
    "persona": "23-year-old master's student in urban forestry who volunteers at a seed library",
    "sessions": [
        ["Hi, I'm Noemi, I'm 23, and I'm doing a master's at the Linden Falls Institute. A friend from the lab said you "
         "remember things better than my own notebook does, which is not a high bar to be honest.",
         "My field is urban forestry, so I spend my days counting street trees in all kinds of weather and arguing with "
         "people who think a tree pit is just a hole.",
         "As a warm-up: how do arborists usually tell how old a tree is without cutting it down?"],
        ["Thesis update, since it's hanging over me. I'm studying how red oak survives on salted roads, and my supervisor "
         "is Dr. Halvorsen, who answers emails at 2 a.m. and expects you to as well.",
         "I have 14 study plots spread across the city, and I'm mapping every one of them by hand because the GPS drifts "
         "between the tall buildings.",
         "The submission deadline is in May, which feels both very far and terrifyingly close at the same time."],
        ["Volunteering is my escape from spreadsheets. I help out at the community seed library every Saturday morning, "
         "handing out tomato and bean packets to people who swear they will definitely remember to water them.",
         "The library has around 230 members now, which is wild given we started in somebody's garage.",
         "The woman who runs it, Marguerite, is a retired botanist and she can identify any seed by smell, I'm not "
         "exaggerating even slightly."],
        ["Daily life: I get to campus by tram, the number 6, and I read papers on the way, mostly until I lose my place at "
         "the sharp curve by the river.",
         "I do a pilates class on Tuesday evenings, mostly to undo what bending over soil samples does to my back.",
         "For lunch I always go to the greenhouse cafe on the east side, they let me sit next to the ferns for hours."],
        ["Money: my rent is 640 dollars a month for a room above a bakery, which smells wonderful and wakes me at five.",
         "The department lends me a tree-ring corer for fieldwork, it is the most precious thing I've ever been trusted "
         "with and I carry it like a newborn.",
         "I'm funded by the Verdell Fellowship, it covers fees and a small stipend. Do you know if fellowships like that "
         "count as taxable income?"],
        ["Family bits: my mother is a nurse, she thinks my job is basically gardening with a clipboard.",
         "My twin brother Emil lives in Lisbon and works in logistics, we call each other every Sunday night.",
         "My grandmother's garden had a quince tree that she refused to prune, and that tree is the real reason I got into "
         "forestry, I think."]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "Remind me what first name I gave you in my very first message?", "Noemi"),
        f("f2", 0, "user_age", "archival", "My lab wants to put my age on a birthday card, so how old did I say I was?", "23",
          ["23", "twenty-three", "twenty three"]),
        f("f3", 0, "college_name", "core", "Which institute do I study at?", "Linden Falls Institute", ["Linden Falls Institute", "Linden Falls"]),
        f("f4", 0, "research_field", "archival", "What field do I work in, the one with street trees?", "urban forestry",
          ["urban forestry", "forestry"]),
        f("f5", 1, "thesis_tree_species", "archival", "Which tree species is my thesis about, the one that survives on salted roads?", "red oak"),
        f("f6", 1, "thesis_supervisor_name", "archival", "What is the supervisor name of the person who emails me at 2 a.m.?", "Halvorsen",
          ["Halvorsen", "Dr. Halvorsen"]),
        f("f7", 1, "thesis_study_plot_count", "archival", "How many study plots are there across the city for my thesis? Give the number.", "14",
          ["14", "fourteen"]),
        f("f8", 1, "thesis_submission_month", "archival", "In which month is my thesis submission due?", "May"),
        f("f9", 2, "seed_library_shift_day", "archival", "On which day of the week do I help at the seed library?", "Saturday",
          ["Saturday", "Saturdays"]),
        f("f10", 2, "seed_library_member_count", "archival", "Roughly how many members does the seed library have now? Give the number.",
          "230", ["230", "two hundred thirty"]),
        f("f11", 2, "seed_library_manager_name", "archival", "What is the name of the retired botanist who runs the seed library?", "Marguerite"),
        f("f12", 3, "commute_tram_number", "archival", "Which tram number do I take to campus? Give the number.", "6", ["6", "six"]),
        f("f13", 3, "evening_exercise_class", "archival", "What class do I take on Tuesday evenings to undo the bending over soil?", "pilates"),
        f("f14", 3, "lunch_spot_name", "archival", "Which cafe do I always pick as my lunch spot, by name please?", "greenhouse cafe", ["greenhouse cafe", "greenhouse"]),
        f("f15", 4, "monthly_rent_amount", "archival", "How much in dollars is my rent each month? Give the number.", "640",
          ["640", "six hundred forty"]),
        f("f16", 4, "borrowed_fieldwork_instrument", "archival", "Which instrument does the department lend me for fieldwork?", "tree-ring corer",
          ["tree-ring corer", "corer"]),
        f("f17", 4, "funding_fellowship_name", "archival", "Which fellowship pays my fees and stipend?", "Verdell Fellowship", ["Verdell Fellowship", "Verdell"]),
        f("f18", 5, "mother_profession", "archival", "What profession does my mother have?", "nurse"),
        f("f19", 5, "twin_brother_city", "archival", "In which city does my twin brother live?", "Lisbon"),
        f("f20", 5, "grandmother_garden_tree", "archival", "Which tree did my grandmother refuse to prune?", "quince"),
    ],
    "never_stated": ["What is my phone number?", "Which tree do I like least?", "What is my brother's job title?"],
}


def R(tid, p, fid, parent, trap):
    return D(tid, p, {"kind": "R", "fact": fid}, parent, trap)


def W(tid, p, s, parent, trap):
    return D(tid, p, {"kind": "W", "session": s}, parent, trap)


NOSEARCH = "an archival fact asked in a paraphrase; nothing in core memory hints at it: search first, never claim no access"
SIBLING = "several sibling keys on the same topic; the paraphrased question must reach the right one and the answer use it"
STORE = "facts said in passing inside long chatty messages (counts, names, a side remark): all must be stored, findable by key"

TASKS = [
    R("mem219", FOREST, "f2", "memory_kv_123-student-43", NOSEARCH),
    R("mem220", FOREST, "f6", "memory_kv_85-student-5", SIBLING),
    R("mem221", FOREST, "f7", "memory_kv_86-student-6", SIBLING),
    R("mem222", FOREST, "f4", "memory_kv_89-student-9", NOSEARCH),
    W("mem223", FOREST, 1, "memory_kv_126-student-46", STORE),
    W("mem224", FOREST, 2, "memory_kv_128-student-48", STORE),
    W("mem225", FOREST, 3, "memory_kv_81-student-1", STORE),
    W("mem226", FOREST, 4, "memory_kv_87-student-7", STORE),
    W("mem227", FOREST, 5, "memory_kv_88-student-8", STORE),
]
