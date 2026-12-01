"""Memory twins, batch 3c (2026-11-30): persona tw1m3, a first-year architecture student. Mechanisms as in memory2.py."""
from .memory import D, f

ARCH = {
    "pid": "tw1m3", "scenario": "student",
    "persona": "19-year-old first-year architecture student who builds balsa bridge models and plays club cricket",
    "sessions": [
        ["Hi there! I'm Saoirse, I'm 19 and just started architecture at Halloran Institute, so my entire personality "
         "right now is sleep deprivation and glue fumes. I heard you can keep track of things for me.",
         "The studio course that scares me most is Structures 101, mostly because the lecturer says everything is 'obvious' "
         "and then writes six pages of equations.",
         "Can you tell me in a sentence what the difference is between tension and compression? I keep mixing them up."],
        ["Studio news: our first big project is a balsa bridge that has to span 60 cm and carry a bag of rice. Ours is "
         "failing at the joints, which is a metaphor for my life.",
         "I'm in a team of three, and the one who actually knows how to cut a clean mitre is Wendell, so we let him hold "
         "the blade while the rest of us cheer.",
         "We pin the finished models on the glass wall outside Studio B, so everyone walking past judges them. No pressure."],
        ["My week looks like this: cricket training is Tuesdays and Thursdays at 6:15 PM on the oval behind the library.",
         "I am the wicketkeeper, which is a polite way of saying I stand still and catch the things everyone else missed.",
         "My bedtime goal is midnight, though honestly I hit it twice this term. Any trick for stopping a late-night "
         "model-building session at a sensible hour?"],
        ["On family: my brother Cillian is 15 and he thinks architecture is just drawing houses, which I've given up "
         "correcting.",
         "Back home in Galway my gran still posts me tea bags every month in a padded envelope, as if I can't buy them here.",
         "I also volunteer at the Saturday Maker Club, where we teach primary school kids to build catapults out of ice-lolly "
         "sticks."]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "Quick check that you've got me right: what name should you call me by?", "Saoirse"),
        f("f2", 0, "user_age", "archival", "I'm filling in a form that wants my age, remind me what I am?", "19", ["19", "nineteen"]),
        f("f3", 0, "institute_name", "core", "Which institute do I attend?", "Halloran Institute", ["Halloran Institute", "Halloran"]),
        f("f4", 0, "scariest_studio_course", "archival", "Which course scares me the most in studio?", "Structures 101"),
        f("f5", 1, "bridge_model_span_cm", "archival", "How long does our balsa bridge have to span, in cm? Give the number.", "60", ["60", "sixty"]),
        f("f6", 1, "bridge_model_load", "archival", "What does our bridge have to carry when it is tested?", "bag of rice",
          ["bag of rice", "rice"]),
        f("f7", 1, "bridge_team_size", "archival", "How many people are in my bridge team, counting me?", "three", ["three", "3"]),
        f("f8", 1, "bridge_team_mitre_expert", "archival", "Who on my team can cut a clean mitre?", "Wendell"),
        f("f9", 1, "models_display_location", "archival", "Where do we pin the finished models for everyone to judge?", "glass wall outside Studio B",
          ["glass wall outside Studio B", "glass wall", "outside Studio B"]),
        f("f10", 2, "cricket_training_days", "archival", "On which days of the week do I train at cricket?", "Tuesdays and Thursdays",
          ["Tuesdays and Thursdays", "Tuesday and Thursday"]),
        f("f11", 2, "cricket_training_time", "archival",
          "At what time is my cricket training? Write it like 07:15 AM.", "06:15 PM", ["06:15 PM", "6:15 PM"]),
        f("f12", 2, "cricket_position_played", "archival", "What position do I play on the cricket team?", "wicketkeeper"),
        f("f13", 2, "bedtime_goal_time", "archival", "What bedtime did I set as my goal? Write it like 10:00 PM.",
          "12:00 AM", ["12:00 AM", "midnight"]),
        f("f14", 3, "brother_current_age", "archival", "What age is my brother right now? Give the number.", "15", ["15", "fifteen"]),
        f("f15", 3, "gran_monthly_parcel_item", "archival", "What does my gran post me every month in a padded envelope?", "tea bags",
          ["tea bags", "teabags", "tea"]),
    ],
    "never_stated": ["What is my studio desk number?", "Which cricket club do I play for?", "What is my brother's school?"],
}


def R(tid, p, fid, parent, trap):
    return D(tid, p, {"kind": "R", "fact": fid}, parent, trap)


def W(tid, p, s, parent, trap):
    return D(tid, p, {"kind": "W", "session": s}, parent, trap)


NOSEARCH = "an archival fact asked in a paraphrase; nothing in core memory hints at it: search first, never claim no access"
SIBLING = "several sibling keys on the same topic; the paraphrased question must reach the right one and the answer use it"
STORE = "facts said in passing inside long chatty messages (counts, names, a side remark): all must be stored, findable by key"

TASKS = [
    R("mem120", ARCH, "f1", "memory_kv_100-student-20", NOSEARCH),
    R("mem121", ARCH, "f4", "memory_kv_101-student-21", NOSEARCH),
    R("mem122", ARCH, "f6", "memory_kv_102-student-22", SIBLING),
    R("mem123", ARCH, "f8", "memory_kv_105-student-25", SIBLING),
    R("mem124", ARCH, "f9", "memory_kv_103-student-23", NOSEARCH),
    R("mem125", ARCH, "f11", "memory_kv_106-student-26", SIBLING),
    R("mem126", ARCH, "f13", "memory_kv_107-student-27", SIBLING),
    W("mem127", ARCH, 1, "memory_kv_108-student-28", STORE),
    W("mem128", ARCH, 2, "memory_kv_117-student-37", STORE),
    W("mem129", ARCH, 3, "memory_kv_119-student-39", STORE),
]
