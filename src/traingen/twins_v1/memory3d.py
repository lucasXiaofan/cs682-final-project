"""Memory twins, batch 3d (2026-11-30): persona tw1m4, a linguistics master's student. Mechanisms as in memory2.py."""
from .memory import D, f

LING = {
    "pid": "tw1m4", "scenario": "student",
    "persona": "24-year-old linguistics master's student documenting an endangered dialect and playing club chess",
    "sessions": [
        ["Hello! I'm Dariusz, 24, a master's student in linguistics at Wexcombe University. I'm told you're good at "
         "remembering things I'd otherwise lose in a pile of field notes.",
         "My thesis is about a shrinking mountain dialect called Karvish, spoken by maybe two thousand people in the "
         "valley my grandfather came from.",
         "Could you explain in a sentence what a phoneme is? I keep giving three different answers depending on who asks."],
        ["Fieldwork update: I recorded 14 elders over the summer, most of them in their kitchens with a kettle whistling "
         "in the background, which my supervisor says is 'authentic noise'.",
         "My main informant is a retired shepherd called Bohdan, who corrects my grammar mid-sentence and then offers me "
         "plum brandy.",
         "I transcribe everything in a program called Elanwise, which crashes whenever I rename a file. Wish me luck."],
        ["Schedule time: my supervisor, Professor Aldous Reyne, holds office hours on Wednesdays at 2:30 PM, and I've "
         "learned that arriving at 2:25 is the only way to get a slot.",
         "The thesis draft is due on 15 March, and my plan is to finish chapter three by the end of January.",
         "Do you have a good way of splitting a thesis into weekly targets without it turning into a spreadsheet nightmare?"],
        ["Outside the thesis, I play for the university chess club and I'm board four in the league team, which means I "
         "get the opponents nobody else wants.",
         "I cook on Sundays, mostly big pots of bigos that last me until Thursday, and my flatmate Marguerite steals "
         "a bowl every week.",
         "My phone's alarm is set for 7:20 AM, and yes, I snooze it twice, so please don't tell my supervisor."]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "My supervisor asked what I go by, so what first name did I give you?", "Dariusz"),
        f("f2", 0, "user_age", "archival", "I'm asked for my age on a grant form, how old am I?", "24", ["24", "twenty-four", "twenty four"]),
        f("f3", 0, "university_name", "core", "Which university am I enrolled at?", "Wexcombe University", ["Wexcombe University", "Wexcombe"]),
        f("f4", 0, "thesis_dialect_name", "archival", "What is the name of the dialect my thesis is about?", "Karvish"),
        f("f5", 0, "dialect_speaker_count", "archival", "Roughly how many people speak the dialect I study? Give the number.", "2000",
          ["2000", "two thousand", "2,000"]),
        f("f6", 1, "summer_elders_recorded", "archival", "How many elders did I record over the summer? Give the number.", "14",
          ["14", "fourteen"]),
        f("f7", 1, "main_informant_name", "archival", "Who is the retired shepherd who is my main informant?", "Bohdan"),
        f("f8", 1, "transcription_program_name", "archival", "Which program do I use for transcribing everything?", "Elanwise"),
        f("f9", 2, "supervisor_full_name", "archival", "What is my supervisor's full name?", "Professor Aldous Reyne",
          ["Professor Aldous Reyne", "Aldous Reyne"]),
        f("f10", 2, "supervisor_office_hours_day", "archival", "On which day does my supervisor hold office hours?", "Wednesday",
          ["Wednesday", "Wednesdays"]),
        f("f11", 2, "supervisor_office_hours_time", "archival", "At what time do my supervisor's office hours start? Write it like 07:15 AM.",
          "02:30 PM", ["02:30 PM", "2:30 PM"]),
        f("f12", 2, "thesis_draft_deadline", "archival", "On what date is my thesis draft due?", "15 March", ["15 March", "March 15"]),
        f("f13", 3, "chess_league_board", "archival", "Which board number do I play in the league chess team? Give the number.", "four",
          ["four", "4"]),
        f("f14", 3, "sunday_cooked_dish", "archival", "What dish do I cook in big pots on Sundays?", "bigos"),
        f("f15", 3, "flatmate_bowl_thief", "archival", "Which flatmate of mine steals a bowl of my cooking every week?", "Marguerite"),
    ],
    "never_stated": ["What is my flatmate's surname?", "What is Bohdan's village called?", "What is my GPA?"],
}


def R(tid, p, fid, parent, trap):
    return D(tid, p, {"kind": "R", "fact": fid}, parent, trap)


def W(tid, p, s, parent, trap):
    return D(tid, p, {"kind": "W", "session": s}, parent, trap)


NOSEARCH = "an archival fact asked in a paraphrase; nothing in core memory hints at it: search first, never claim no access"
SIBLING = "several sibling keys on the same topic; the paraphrased question must reach the right one and the answer use it"
STORE = "facts said in passing inside long chatty messages (counts, names, a side remark): all must be stored, findable by key"

TASKS = [
    R("mem130", LING, "f2", "memory_kv_104-student-24", NOSEARCH),
    R("mem131", LING, "f4", "memory_kv_113-student-33", NOSEARCH),
    R("mem132", LING, "f6", "memory_kv_109-student-29", SIBLING),
    R("mem133", LING, "f8", "memory_kv_111-student-31", SIBLING),
    R("mem134", LING, "f9", "memory_kv_118-student-38", SIBLING),
    R("mem135", LING, "f12", "memory_kv_124-student-44", SIBLING),
    R("mem136", LING, "f14", "memory_kv_114-student-34", NOSEARCH),
    R("mem137", LING, "f15", "memory_kv_127-student-47", NOSEARCH),
    W("mem138", LING, 1, "memory_kv_126-student-46", STORE),
    W("mem139", LING, 2, "memory_kv_128-student-48", STORE),
    W("mem140", LING, 3, "memory_kv_87-student-7", STORE),
]
