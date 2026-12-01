"""Memory twins, batch 4f (2026-11-30): persona tw1m10, a conservatory cello student with a bakery job. Mechanisms as in memory2.py."""
from .memory import D, f

CELLO = {
    "pid": "tw1m10", "scenario": "student",
    "persona": "20-year-old conservatory cello student in Winnipeg who works early shifts at a bakery",
    "sessions": [
        ["Hi! I'm Thandiwe, I'm 20, and I study cello at Marlowe Conservatory in Winnipeg. I'm told you can remember things "
         "for me, which would be wonderful because I forget my own phone number about twice a week.",
         "My life is basically practice rooms, bus rides and carbohydrates, in roughly that order.",
         "Quick one to start: in a sentence, what does it mean when a score says 'pizzicato'?"],
        ["Big news in the orchestra: our teacher, Professor Brandvold, picked Dvorak's Eighth Symphony for the winter concert, "
         "and the cellos have a gorgeous tune in the slow movement that I keep humming on the bus.",
         "We rehearse on Mondays after dinner, and the concert itself is at Eastgate Hall, which has the kind of echo that "
         "forgives a lot of sins.",
         "I just got moved up to second chair in the cello section, which is thrilling and slightly terrifying, since now "
         "people can actually hear me when I'm wrong."],
        ["To pay for strings and rosin I work at Rye Street Bakery, and my shifts start at 5:30 AM, so I walk to work in "
         "the dark while the city is still asleep.",
         "Our signature item is cardamom buns, and on Saturdays the queue goes out the door. I'm paid 18 dollars an hour, "
         "which sounds fine until you remember the bows I keep having rehaired.",
         "The manager, Fenwick, lets me practise scales in the back room during the lull, as long as I stop when the "
         "bread comes out. Do you have any tips for keeping my fingers warm on cold mornings?"],
        ["At home I share a flat with three other students, and we pay 950 dollars a month in rent for a place with "
         "exactly one working radiator.",
         "We also have a tortoise called Biscuit, who belongs to nobody but has been formally adopted by everyone.",
         "On weekends I try to call my grandmother in Durban, and she always asks whether I'm eating real food."]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "What name should you call me by?", "Thandiwe"),
        f("f2", 0, "user_age", "archival", "I need my age for a form, what am I?", "20", ["20", "twenty"]),
        f("f3", 0, "conservatory_name", "core", "Which conservatory do I study at?", "Marlowe Conservatory", ["Marlowe Conservatory", "Marlowe"]),
        f("f4", 1, "cello_teacher_name", "archival", "Who is my cello teacher?", "Brandvold", ["Brandvold", "Professor Brandvold"]),
        f("f5", 1, "orchestra_concert_piece", "archival", "Which piece is the orchestra preparing for its big concert this term?",
          "Dvorak's Eighth", ["Dvorak's Eighth", "Dvorak", "Eighth Symphony"]),
        f("f6", 1, "orchestra_rehearsal_day", "archival", "On which day of the week does the orchestra get together to rehearse?",
          "Mondays", ["Mondays", "Monday"]),
        f("f7", 1, "orchestra_concert_venue", "archival", "In which hall will the orchestra concert take place?", "Eastgate Hall",
          ["Eastgate Hall", "Eastgate"]),
        f("f8", 1, "orchestra_seat_position", "archival", "Which seat do I now hold in the cello section of the orchestra?",
          "second chair", ["second chair", "2nd chair"]),
        f("f9", 2, "bakery_shift_start", "archival", "At what time does my shift at the bakery start? Write it like 07:15 AM.",
          "05:30 AM", ["05:30 AM", "5:30 AM", "5:30"]),
        f("f10", 2, "bakery_signature_item", "archival", "Which item does my bakery sell the most of, the one customers queue for?",
          "cardamom buns", ["cardamom buns", "cardamom"]),
        f("f11", 2, "bakery_hourly_wage", "archival", "What hourly wage does the bakery pay me, in dollars? Give the number.",
          "18", ["18", "eighteen"]),
        f("f12", 2, "bakery_manager_name", "archival", "Who is the manager that runs the bakery where I work mornings?", "Fenwick"),
        f("f13", 3, "flat_monthly_rent", "archival", "How much rent do we pay for the flat each month, in dollars? Give the number.",
          "950", ["950", "nine hundred and fifty"]),
        f("f14", 3, "flat_pet_species", "archival", "What kind of animal lives in my flat with us at home?", "tortoise"),
        f("f15", 3, "grandmother_home_city", "archival", "In which city does my grandmother live?", "Durban"),
    ],
    "never_stated": ["What is my cello's make?", "Which bus route do I take to the conservatory?", "What is my grandmother's name?"],
}


def R(tid, p, fid, parent, trap):
    return D(tid, p, {"kind": "R", "fact": fid}, parent, trap)


NOSEARCH = "an archival fact asked in a paraphrase; nothing in core memory hints at it: search first, never claim no access"
SIBLING = "several sibling keys on the same topic; the paraphrased question must reach the right one and the answer use it"

TASKS = [
    R("mem250", CELLO, "f5", "memory_kv_118-student-38", SIBLING),
    R("mem251", CELLO, "f6", "memory_kv_111-student-31", SIBLING),
    R("mem252", CELLO, "f7", "memory_kv_109-student-29", SIBLING),
    R("mem253", CELLO, "f8", "memory_kv_107-student-27", SIBLING),
    R("mem254", CELLO, "f9", "memory_kv_106-student-26", SIBLING),
    R("mem255", CELLO, "f10", "memory_kv_105-student-25", SIBLING),
    R("mem256", CELLO, "f11", "memory_kv_102-student-22", SIBLING),
    R("mem257", CELLO, "f14", "memory_kv_84-student-4", NOSEARCH),
    R("mem258", CELLO, "f12", "memory_kv_80-student-0", NOSEARCH),
]
