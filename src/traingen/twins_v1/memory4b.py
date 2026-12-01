"""Memory twins, batch 4b (2026-11-30): persona tw1m6, a student in a third-year architecture studio. Mechanisms as in memory2.py."""
from .memory import D, f

ARCH = {
    "pid": "tw1m6", "scenario": "student",
    "persona": "21-year-old third-year architecture student who builds scale models and repairs bikes part-time",
    "sessions": [
        ["Hello, I'm Anselm, 21, and I'm in my third year of architecture at Marlowe Hill University. Somebody on the "
         "student forum swore you could keep track of my chaos, so I'm testing that claim.",
         "Right now my whole life is cardboard, hot glue and a laptop that sounds like a hairdryer when the renderer runs.",
         "To start off with something easy: what is the difference between a section drawing and an elevation, in a sentence?"],
        ["Studio news first. The studio course is ARC 3140, taught by the kind of professor who can tell your model is a "
         "millimetre off just by walking past it.",
         "Our project this term is a floating library on a river, which sounds romantic until you work out the buoyancy "
         "and the book weight. The model scale we have to use is 1:50, and my table is already full.",
         "Desk critiques are on Thursday afternoons, so I basically have a weekly deadline disguised as a chat."],
        ["People bits. My study partner is Odalys, she is the one who forces me to export my drawings before midnight and "
         "I would genuinely not graduate without her.",
         "My flatmate plays the cello, usually when I'm trying to concentrate, and somehow it is both the most annoying and "
         "most calming thing in my week.",
         "On Wednesdays the three of us get ramen at the place by the tram stop, it is the one sacred ritual I protect."],
        ["Routine: I try to be in bed with the lights out by 11:45 PM, which I never manage, but that's the target.",
         "My favourite spot to work is the fourth floor of the main library, the one with the long tables and the window "
         "that looks at the clock tower.",
         "The coffee I order everywhere is an oat flat white, and the guy at the cart already starts making it when he "
         "sees me walking up."],
        ["Money stuff: I fix bikes at a shop near campus for about 9 hours a week, which pays for glue, balsa and an "
         "unreasonable amount of tracing paper.",
         "I'm also on the Tillery Award, a small scholarship for design students, and it is the reason I can afford the "
         "model materials at all.",
         "Any advice on negotiating shifts around studio weeks, when I basically live at my desk?"],
        ["Family: my brother Corin is two years younger and he's the one who'd happily test any bridge I build by stomping on it.",
         "I grew up in Tallow Bay, a tiny fishing town, which is probably why a floating library appeals to me.",
         "We have a dog called Biscuit who is the most photographed animal on my phone, no contest."],
        ["Big news: I got an internship at Sundial Studio for the summer, they do small timber buildings and I'm very excited.",
         "It starts in July and runs for about ten weeks, so I need to find a sublet near the office.",
         "Would you be able to remind me about it a week beforehand? I have a long history of forgetting good things."]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "Remind me what first name I introduced myself with at the very start?", "Anselm"),
        f("f2", 0, "user_age", "archival", "How old did I say I was when I started chatting with you?", "21",
          ["21", "twenty-one", "twenty one"]),
        f("f3", 0, "college_name", "core", "Which university do I attend?", "Marlowe Hill University", ["Marlowe Hill University", "Marlowe Hill"]),
        f("f4", 0, "user_major", "archival", "What subject am I majoring in?", "architecture"),
        f("f5", 1, "studio_course_code", "archival", "What is the code of my studio course, in the form ARC XXXX?", "ARC 3140",
          ["ARC 3140", "ARC3140", "3140"]),
        f("f6", 1, "studio_project_topic", "archival", "What kind of building is my studio project about this term?", "floating library",
          ["floating library", "library"]),
        f("f7", 1, "studio_model_scale", "archival", "What scale must the studio model be built at?", "1:50", ["1:50", "1 to 50", "1/50"]),
        f("f8", 1, "studio_critique_weekday", "archival", "On which day of the week are my studio desk critiques?", "Thursday",
          ["Thursday", "Thursdays"]),
        f("f9", 2, "study_partner_name", "archival", "Who is my study partner, the one who makes me export drawings?", "Odalys"),
        f("f10", 2, "flatmate_instrument", "archival", "Which instrument does my flatmate play while I'm trying to concentrate?", "cello"),
        f("f11", 2, "ramen_ritual_weekday", "archival", "On which weekday do we have our ramen ritual?", "Wednesday", ["Wednesday", "Wednesdays"]),
        f("f12", 3, "usual_lights_out_time", "archival",
          "What time do I aim to have the lights out at night? Return in the format of HH:MM AM/PM (e.g. 10:00 PM).", "11:45 PM",
          ["11:45 PM", "11:45 pm"]),
        f("f13", 3, "favourite_library_floor", "archival", "Which floor of the main library is my favourite place to work?", "fourth floor",
          ["fourth floor", "4th floor", "fourth"]),
        f("f14", 3, "usual_coffee_order", "archival", "What coffee do I order everywhere?", "oat flat white", ["oat flat white", "flat white"]),
        f("f15", 4, "part_time_job_type", "archival", "What type of job do I do part time near campus?", "fix bikes",
          ["fix bikes", "bike repair", "bikes", "bike"]),
        f("f16", 4, "weekly_job_hours", "archival", "About how many hours per week do I work at the shop? Give the number.", "9",
          ["9", "nine"]),
        f("f17", 4, "scholarship_name", "archival", "Which scholarship helps me afford model materials?", "Tillery Award", ["Tillery Award", "Tillery"]),
        f("f18", 5, "brother_name", "archival", "Give me the name of my brother who would stomp on bridges?", "Corin"),
        f("f19", 5, "hometown_name", "archival", "What name does the hometown have where I grew up, a tiny fishing town?", "Tallow Bay"),
        f("f20", 5, "family_dog_name", "archival", "What is the name of the family dog?", "Biscuit"),
        f("f21", 6, "internship_firm", "archival", "Which firm gave me the summer internship?", "Sundial Studio", ["Sundial Studio", "Sundial"]),
        f("f22", 6, "internship_start_month", "archival", "In which month does my internship start?", "July"),
        f("f23", 6, "internship_length_weeks", "archival", "About how many weeks does the internship run? Give the number.", "ten",
          ["ten", "10"]),
    ],
    "never_stated": ["What is my student ID number?", "Which architect do I admire most?", "What is my flatmate's name?"],
}


def R(tid, p, fid, parent, trap):
    return D(tid, p, {"kind": "R", "fact": fid}, parent, trap)


def W(tid, p, s, parent, trap):
    return D(tid, p, {"kind": "W", "session": s}, parent, trap)


NOSEARCH = "an archival fact asked in a paraphrase; nothing in core memory hints at it: search first, never claim no access"
SIBLING = "several sibling keys on the same topic; the paraphrased question must reach the right one and the answer use it"
STORE = "facts said in passing inside long chatty messages (counts, names, a side remark): all must be stored, findable by key"

TASKS = [
    R("mem209", ARCH, "f1", "memory_kv_104-student-24", NOSEARCH),
    R("mem210", ARCH, "f4", "memory_kv_110-student-30", NOSEARCH),
    R("mem211", ARCH, "f15", "memory_kv_113-student-33", NOSEARCH),
    R("mem212", ARCH, "f21", "memory_kv_114-student-34", NOSEARCH),
    W("mem213", ARCH, 1, "memory_kv_108-student-28", STORE),
    W("mem214", ARCH, 2, "memory_kv_112-student-32", STORE),
    W("mem215", ARCH, 3, "memory_kv_116-student-36", STORE),
    W("mem216", ARCH, 4, "memory_kv_117-student-37", STORE),
    W("mem217", ARCH, 5, "memory_kv_119-student-39", STORE),
    W("mem218", ARCH, 6, "memory_kv_125-student-45", STORE),
]
