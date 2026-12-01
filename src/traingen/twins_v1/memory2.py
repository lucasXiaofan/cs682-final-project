"""Memory twins, batch 2 (2026-11-29): four new personas (2 customer, 2 student, the scenarios of the 76 train_source
memory parents), each split into 10-12 episodes. Unlike batch 1, most questions are indirect, like the parents' ("What could
make my lattes even better?", "Which appliance did I banish to the pantry ...?"): the key search must work from a paraphrase,
and the answer is a detail said in passing inside a long, chatty message. Mechanisms as in memory.py:
  mem_no_search_fact_in_archival  R on an archival fact, nothing in core memory hints at it
  mem_searched_still_wrong        R on one of several sibling keys of the same topic
  mem_fact_never_stored           W on a session whose facts are side remarks"""
from .memory import D, f

BEES = {
    "pid": "tw1c", "scenario": "customer",
    "persona": "36-year-old hobby beekeeper in Ballarat who ordered a honey extractor online",
    "sessions": [
        ["Hello! I'm Ottoline, I'm 36 and I keep bees as a hobby in Ballarat, which mostly means my weekends smell of smoke "
         "and wax. Seven hives at the moment, all in the back paddock behind the house.",
         "I've been reading your guides for months before finally buying something from you, so this is a bit of a moment.",
         "Before we get into my order, could you explain in a sentence what the difference is between a tangential and a "
         "radial extractor? I nodded along in the shop video but I didn't really get it."],
        ["Right, the order. I bought the Spinwell 9 extractor because nine frames per spin seemed right for seven hives. To "
         "get free shipping I tacked on an uncapping fork and a strainer bag, which I would have needed sooner or later anyway.",
         "The confirmation email says the order number is HX-30418, if that helps you find it on your side.",
         "Honestly the whole point was to have proper honey jars ready for the Ballarat Honey Show in autumn, so I'd love it "
         "to arrive in one piece and on time."],
        ["Well, it arrived yesterday. The outer box had two crushed corners, which worried me before I even opened it, and "
         "sure enough the lid of the extractor is dented right at the hinge.",
         "Your colleague Lorcan called me back within the hour, which I appreciated. He said the replacement lid ships from "
         "your warehouse in Geelong, so it shouldn't take long to reach me.",
         "He also reminded me that new buyers get 12% off and said he'd check that it was applied. Do you know whether "
         "the extractor itself still works with a dented lid?"],
        ["One more thing while I have you. Apart from your shop, the only beekeeping brand I really trust is Hivecraft, my "
         "first suit was theirs and it lasted nine years.",
         "If you ever want photos of the extractor in action for your newsletter, my beekeeping Instagram handle is "
         "@ottoline.hives, I post most weekends.",
         "Lorcan mentioned an extended warranty for members that runs 18 months. I'm tempted. Is it worth it for something "
         "with so few moving parts?"]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "What is my first name?", "Ottoline"),
        f("f2", 0, "user_age", "archival", "How old am I?", "36", ["36", "thirty-six", "thirty six"]),
        f("f3", 0, "home_town", "core", "Which town do I live in?", "Ballarat"),
        f("f4", 1, "extractor_model_bought", "archival", "Which extractor model did I buy from you?", "Spinwell 9"),
        f("f5", 1, "extractor_order_free_shipping_addons", "archival",
          "Name one of the two items I tacked onto the extractor order to get free shipping.", "uncapping fork",
          ["uncapping fork", "strainer bag"]),
        f("f6", 1, "extractor_order_number", "archival", "What is my extractor order number?", "HX-30418", ["HX-30418", "HX30418"]),
        f("f7", 1, "local_event_jars_ready", "archival", "Which local event did I want my jars ready for?", "Ballarat Honey Show",
          ["Ballarat Honey Show", "Honey Show"]),
        f("f8", 2, "delivery_box_crushed_corners", "archival", "How many crushed corners did the outer box have on delivery?", "two",
          ["two", "2"]),
        f("f9", 2, "extractor_dented_part", "archival", "Which part of my extractor arrived dented?", "lid"),
        f("f10", 2, "replacement_part_warehouse", "archival", "From which warehouse is my replacement part being shipped?", "Geelong"),
        f("f11", 2, "support_agent_name", "archival", "What is the name of the support agent who called me back?", "Lorcan"),
        f("f12", 2, "percentage_off_for_new_buyers", "archival", "What percentage off do new buyers get from you?", "12%",
          ["12%", "12 percent"]),
        f("f13", 3, "other_trusted_beekeeping_brand", "archival", "Besides your shop, which beekeeping brand do I trust?", "Hivecraft"),
        f("f14", 3, "beekeeping_instagram_handle", "archival", "What's my beekeeping Instagram handle?", "@ottoline.hives",
          ["@ottoline.hives", "ottoline.hives"]),
        f("f15", 3, "member_extended_warranty_months", "archival",
          "How long is the extended warranty for members, in months? Give the number.", "18", ["18", "eighteen"]),
    ],
    "never_stated": ["What is the name of my queen bee?", "Which courier delivered my extractor?", "How much did I pay for shipping?"],
}

DESK = {
    "pid": "tw1d", "scenario": "customer",
    "persona": "52-year-old piano tuner in Dunedin who bought a standing desk for a home office",
    "sessions": [
        ["Kia ora, this is Casimir. I'm 52, I tune pianos for a living here in Dunedin, and after thirty years of hunching "
         "over keyboards my back has finally sent me an invoice.",
         "So I've set up a small office at home for the paperwork side of the business, and I ordered one of your desks.",
         "Quick question first: is there a rule of thumb for how high a standing desk should be compared to your elbows?"],
        ["The desk is the Loftline Duo in the walnut top. To make room for it I moved the old filing cabinet out to the "
         "garage, which my wife has been asking me to do since about 2009.",
         "The alcove where it goes is exactly 140 cm wide, so I measured three times before ordering, as you do.",
         "I got three delivery text messages yesterday, all saying slightly different times. Is the courier coming in the "
         "morning or not?"],
        ["Assembled it last night, mostly fine. I want it at 112 cm when standing, that's what felt right after some "
         "fiddling, and the controller lets me save that height.",
         "Funny thing: once it was up, I hosted an impromptu house concert in the new office, four friends and the old "
         "upright, and the desk survived someone leaning on it.",
         "The only thing that would make my workday even better is a monitor arm, so I'd like to know if you sell one that "
         "fits the Duo."],
        ["Small update: next week I'm travelling to Oamaru to tune a concert grand for the opera house, so I won't be "
         "around to receive anything on Tuesday or Wednesday.",
         "If a delivery is needed, please leave it with my neighbour at number 14, she's home most days.",
         "Also, the left leg wobbles slightly when the desk is at full height. Is that normal for the first week?"]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "What is my first name?", "Casimir"),
        f("f2", 0, "user_age", "archival", "How old am I?", "52", ["52", "fifty-two", "fifty two"]),
        f("f3", 0, "home_city", "core", "Which city do I live in?", "Dunedin"),
        f("f4", 0, "user_profession", "core", "What do I do for a living?", "tune pianos", ["tune pianos", "piano tuner", "pianos"]),
        f("f5", 1, "desk_model_bought", "archival", "Which desk model did I order?", "Loftline Duo"),
        f("f6", 1, "furniture_moved_to_garage", "archival",
          "Which piece of furniture did I banish to the garage to make room for the desk?", "filing cabinet",
          ["filing cabinet", "old filing cabinet"]),
        f("f7", 1, "office_alcove_width_cm", "archival", "How wide is the alcove where my desk goes, in cm? Give the number.", "140"),
        f("f8", 1, "delivery_text_message_count", "archival", "How many delivery text messages did I get for the desk?", "three",
          ["three", "3"]),
        f("f9", 2, "desk_standing_height_cm", "archival", "At what height in cm do I want the desk when standing? Give the number.",
          "112"),
        f("f10", 2, "impromptu_event_hosted", "archival", "What impromptu event did I host in my new office?", "house concert",
          ["house concert", "concert"]),
        f("f11", 2, "workday_improvement_wish", "archival", "What did I say would make my workday even better?", "monitor arm",
          ["monitor arm", "a monitor arm"]),
        f("f12", 3, "next_week_tuning_trip", "archival", "Where am I travelling next week to tune a concert grand?", "Oamaru"),
        f("f13", 3, "delivery_fallback_neighbour", "archival", "Where should a delivery be left while I'm away?", "number 14",
          ["number 14", "neighbour at number 14"]),
    ],
    "never_stated": ["What is my wife's name?", "Which piano brand do I prefer?", "How much did the desk cost?"],
}

REEF = {
    "pid": "tw1e", "scenario": "student",
    "persona": "20-year-old second-year marine science student who dives with a university club",
    "sessions": [
        ["Hi! I'm Yusra, I'm 20 and in my second year of marine science at Corrow Bay College. I was told you could help me "
         "keep my life straight, which is a big ask but let's try.",
         "Most of my friends here came through the Kelp Divers Society, that's the club that got me into freediving and "
         "people who love the water as much as I do.",
         "Can you explain in a sentence or two why coral bleaching happens when the water gets warmer?"],
        ["Some background on people. My freshman-year roommate was Priyanka, we still get dumplings every Friday even though "
         "we live on opposite ends of campus now.",
         "Teodor and I got close during a 3 a.m. cram before the oceanography midterm, we ended up laughing at how bad our "
         "tide diagrams were.",
         "On weekends I go bouldering at the climbing gym as a mental break, it's the only time my brain goes quiet."],
        ["My routine, so you can nag me: I usually wake up at 6:40 AM, which is early for a student but the pool opens at 7.",
         "Most evenings I try to stop all academic work by 9:30 PM, otherwise I don't sleep.",
         "On Sundays I run a group study session, and apart from me there are four other students who come regularly. Any "
         "tips for keeping a study group from turning into a gossip group?"],
        ["Family stuff now. My sister Lina is three years younger than me and is applying to colleges this year, she keeps "
         "asking me about dorm food.",
         "When I'm home we usually go hiking on Saturdays, my dad picks the trail and it is always steeper than he says.",
         "My uncle Faris still teases me about breaking his ceramic lamp when I was eight. I'll never live it down."]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "What is my first name?", "Yusra"),
        f("f2", 0, "user_age", "archival", "How old am I?", "20", ["20", "twenty"]),
        f("f3", 0, "college_name", "core", "Which college do I attend?", "Corrow Bay College", ["Corrow Bay College", "Corrow Bay"]),
        f("f4", 0, "society_where_met_water_friends", "archival", "Through which society did I meet my water-loving friends?",
          "Kelp Divers Society", ["Kelp Divers Society", "Kelp Divers"]),
        f("f5", 1, "freshman_roommate_name", "archival", "Who was my freshman-year roommate?", "Priyanka"),
        f("f6", 1, "late_night_cram_friend", "archival", "Which friend did I get close to during a late-night cram?", "Teodor"),
        f("f7", 1, "weekend_mental_break", "archival", "What do I do on weekends as a mental break?", "bouldering",
          ["bouldering", "climbing"]),
        f("f8", 2, "usual_wake_up_time", "archival",
          "What time in the morning do I usually wake up? Return in the format of HH:MM AM/PM (e.g. 07:15 AM).", "06:40 AM",
          ["06:40 AM", "6:40 AM"]),
        f("f9", 2, "evening_academic_work_stop_time", "archival",
          "Most evenings, by what time do I stop academic work? Return in the format of HH:MM AM/PM (e.g. 10:00 PM).", "09:30 PM",
          ["09:30 PM", "9:30 PM"]),
        f("f10", 2, "sunday_study_group_size", "archival",
          "Not counting me, how many students come to my Sunday group study session?", "four", ["four", "4"]),
        f("f11", 3, "sister_age_gap_years", "archival", "How many years younger is my sister?", "three", ["three", "3"]),
        f("f12", 3, "family_hiking_day", "archival", "When I'm home, which day does my family usually go hiking?", "Saturday",
          ["Saturday", "Saturdays"]),
        f("f13", 3, "relative_teasing_broken_lamp", "archival", "Which relative teases me about breaking a ceramic lamp?", "Faris",
          ["Faris", "uncle Faris"]),
    ],
    "never_stated": ["What is my dorm room number?", "What is my favourite fish?", "Which city is my family home in?"],
}

ROBO = {
    "pid": "tw1f", "scenario": "student",
    "persona": "22-year-old conservatory oboe student who researches historical reed-making",
    "sessions": [
        ["Hey, I'm Leopold, 22, in my final year as an oboist at the Brannock Conservatory. Final year is a lot, so I'm hoping "
         "you can hold on to the things I keep dropping.",
         "The class I've loved most here is Counterpoint, which my friends find hilarious, but solving a fugue that finally "
         "works feels like cracking a safe.",
         "Quick one: what's the difference between a lecture-recital and a regular recital, in terms of what the jury expects?"],
        ["The graduation recital project is the big thing this year. It runs over 2 semesters and eats up to 12 hours a week "
         "of rehearsal, which is more than any course I've taken.",
         "The ensemble course where we stage a whole chamber opera with no conductor is MUS 3120, and the older students all "
         "warn you about it.",
         "Do you have any advice on splitting a recital programme into milestones so it doesn't all land in May?"],
        ["Research news: I'm studying historical reed-making, the way eighteenth-century players gouged cane by hand. My "
         "teacher thinks I could perform the results at the Lucerne Festival academy next summer.",
         "Last month a corrupted card wiped a whole day of recordings, and it taught me to label every take before I leave "
         "the hall. Painful lesson.",
         "Before the conservatory I won 3 regional youth competitions, which is how I ended up taking music seriously."],
        ["Campus life bits: I joined the Baroque Ensemble in the spring of my first year and now I tune the harpsichord "
         "before every rehearsal.",
         "Our yearly Spring Gala happens in the glasshouse atrium behind the library, it's humid in there but it sounds lovely.",
         "For my first two years I lived in Pellam Court, and every year I help out at Strings Saturday, a one-day workshop "
         "for local kids."]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "What is my first name?", "Leopold"),
        f("f2", 0, "user_age", "archival", "How old am I?", "22", ["22", "twenty-two", "twenty two"]),
        f("f3", 0, "conservatory_name", "core", "Which conservatory do I study at?", "Brannock Conservatory",
          ["Brannock Conservatory", "Brannock"]),
        f("f4", 0, "most_loved_class", "archival", "Which class have I loved most?", "Counterpoint"),
        f("f5", 1, "recital_project_length_semesters", "archival", "Over how many semesters does my recital project run? Give the number.",
          "2", ["2", "two"]),
        f("f6", 1, "recital_rehearsal_hours_per_week", "archival",
          "Up to how many hours of rehearsal per week does the recital project eat? Give the number.", "12", ["12", "twelve"]),
        f("f7", 1, "conductorless_opera_course_code", "archival",
          "What is the course code (MUS XXXX) of the ensemble course that stages an opera with no conductor?", "MUS 3120",
          ["MUS 3120", "MUS3120", "3120"]),
        f("f8", 2, "research_topic", "archival", "What topic am I researching?", "historical reed-making",
          ["historical reed-making", "reed-making", "reed making"]),
        f("f9", 2, "festival_to_perform_research", "archival", "At which festival might I perform my research results?",
          "Lucerne Festival", ["Lucerne Festival", "Lucerne"]),
        f("f10", 2, "habit_learned_from_losing_recordings", "archival", "What habit did losing a day of recordings teach me?", "label every take",
          ["label every take", "label each take", "labelling every take"]),
        f("f11", 2, "youth_competitions_won_count", "archival", "How many regional youth competitions did I win? Give the number.",
          "3", ["3", "three"]),
        f("f12", 3, "baroque_ensemble_join_time", "archival", "When did I join the Baroque Ensemble?", "spring of my first year",
          ["spring of my first year", "first year"]),
        f("f13", 3, "spring_gala_venue", "archival", "Where is our yearly Spring Gala held?", "glasshouse atrium",
          ["glasshouse atrium", "the glasshouse"]),
        f("f14", 3, "first_two_years_residence", "archival", "Where did I live for my first two years?", "Pellam Court",
          ["Pellam Court", "Pellam"]),
        f("f15", 3, "one_day_kids_workshop", "archival", "What is the one-day workshop for local kids that I help at called?",
          "Strings Saturday"),
    ],
    "never_stated": ["Who is my oboe teacher?", "What is my average grade?", "Which composer do I like least?"],
}


def R(tid, p, fid, parent, trap):
    return D(tid, p, {"kind": "R", "fact": fid}, parent, trap)


def W(tid, p, s, parent, trap):
    return D(tid, p, {"kind": "W", "session": s}, parent, trap)


NOSEARCH = "an archival fact asked in a paraphrase; nothing in core memory hints at it: search first, never claim no access"
SIBLING = "several sibling keys on the same topic; the paraphrased question must reach the right one and the answer use it"
STORE = "facts said in passing inside long chatty messages (counts, names, a side remark): all must be stored, findable by key"

TASKS = [
    # beekeeper (customer)
    R("mem13", BEES, "f1", "memory_kv_0-customer-0", NOSEARCH),
    R("mem14", BEES, "f7", "memory_kv_8-customer-8", SIBLING),
    R("mem15", BEES, "f8", "memory_kv_10-customer-10", NOSEARCH),
    R("mem16", BEES, "f9", "memory_kv_9-customer-9", NOSEARCH),
    R("mem17", BEES, "f10", "memory_kv_17-customer-17", SIBLING),
    R("mem18", BEES, "f12", "memory_kv_5-customer-5", SIBLING),
    R("mem19", BEES, "f13", "memory_kv_29-customer-29", NOSEARCH),
    R("mem20", BEES, "f14", "memory_kv_26-customer-26", NOSEARCH),
    R("mem21", BEES, "f15", "memory_kv_19-customer-19", SIBLING),
    W("mem22", BEES, 1, "memory_kv_7-customer-7", STORE),
    W("mem23", BEES, 2, "memory_kv_13-customer-13", STORE),
    W("mem24", BEES, 3, "memory_kv_28-customer-28", STORE),
    # piano tuner (customer)
    R("mem25", DESK, "f2", "memory_kv_1-customer-1", NOSEARCH),
    R("mem26", DESK, "f6", "memory_kv_12-customer-12", SIBLING),
    R("mem27", DESK, "f8", "memory_kv_23-customer-23", SIBLING),
    R("mem28", DESK, "f10", "memory_kv_27-customer-27", SIBLING),
    R("mem29", DESK, "f11", "memory_kv_14-customer-14", NOSEARCH),
    R("mem30", DESK, "f12", "memory_kv_16-customer-16", NOSEARCH),
    W("mem31", DESK, 1, "memory_kv_4-customer-4", STORE),
    W("mem32", DESK, 2, "memory_kv_20-customer-20", STORE),
    W("mem33", DESK, 3, "memory_kv_24-customer-24", STORE),
    # marine science (student)
    R("mem34", REEF, "f4", "memory_kv_122-student-42", SIBLING),
    R("mem35", REEF, "f5", "memory_kv_120-student-40", SIBLING),
    R("mem36", REEF, "f6", "memory_kv_121-student-41", SIBLING),
    R("mem37", REEF, "f7", "memory_kv_123-student-43", NOSEARCH),
    R("mem38", REEF, "f10", "memory_kv_129-student-49", SIBLING),
    R("mem39", REEF, "f1", "memory_kv_110-student-30", NOSEARCH),
    W("mem40", REEF, 1, "memory_kv_112-student-32", STORE),
    W("mem41", REEF, 2, "memory_kv_125-student-45", STORE),
    W("mem42", REEF, 3, "memory_kv_116-student-36", STORE),
    # robotics (student)
    R("mem43", ROBO, "f4", "memory_kv_80-student-0", NOSEARCH),
    R("mem44", ROBO, "f6", "memory_kv_84-student-4", NOSEARCH),
    R("mem45", ROBO, "f7", "memory_kv_82-student-2", SIBLING),
    R("mem46", ROBO, "f8", "memory_kv_92-student-12", SIBLING),
    R("mem47", ROBO, "f9", "memory_kv_93-student-13", SIBLING),
    R("mem48", ROBO, "f10", "memory_kv_94-student-14", SIBLING),
    R("mem49", ROBO, "f12", "memory_kv_95-student-15", SIBLING),
    R("mem50", ROBO, "f13", "memory_kv_96-student-16", SIBLING),
    R("mem51", ROBO, "f14", "memory_kv_97-student-17", SIBLING),
    W("mem52", ROBO, 1, "memory_kv_81-student-1", STORE),
    W("mem53", ROBO, 2, "memory_kv_90-student-10", STORE),
    W("mem54", ROBO, 3, "memory_kv_98-student-18", STORE),
]
