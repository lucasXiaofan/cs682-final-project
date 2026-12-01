"""Memory twins, batch 4e (2026-11-30): persona tw1m9, a ceramics teacher who bought a kiln. Mechanisms as in memory2.py."""
from .memory import D, f

KILN = {
    "pid": "tw1m9", "scenario": "customer",
    "persona": "47-year-old ceramics teacher in Cork who ordered a kiln for a converted garden shed",
    "sessions": [
        ["Hello, this is Marguerite. I'm 47, I teach ceramics at a community school in Cork, and I've finally persuaded myself "
         "to buy a kiln of my own so I'm not queuing for the school one every February.",
         "I'm writing to you because the model I wanted was only listed on your site, and the reviews were oddly emotional. "
         "Somebody wrote a poem about their firing schedule.",
         "Before my order, can you explain in a sentence what the difference between bisque firing and glaze firing is? "
         "I have taught it for years and still say it differently every time."],
        ["So, the order. I bought the Fornax K4, and to make the delivery worthwhile I added a set of kiln shelves, because "
         "mine are chipped at the corners from years of use.",
         "The confirmation says my order number is KL-77264. It's also supposed to turn up on June 9, which I wrote on the "
         "calendar with a little star.",
         "It's all going into my studio, which is a converted shed at the bottom of the garden, with an extension cable "
         "run through the hedge. My husband calls it the pottery bunker."],
        ["Well. The kiln came, and the control panel was cracked right across the display. I took pictures of it before "
         "I did anything else, because teaching has made me paranoid about evidence.",
         "I spoke to Dermot on your support line, who was patient with a woman who kept calling the panel 'the doodad'. He "
         "said the replacement part is being sent from your Rotterdam warehouse.",
         "It should take ten days to reach me, he said, and he offered a goodwill voucher of 25 euros for the trouble. I "
         "said yes before he'd even finished the sentence. Is it safe to fire anything in the meantime?"],
        ["Back to normal life: my evening class has twelve students this term, and one of them makes teapots shaped like "
         "his own head. It is unsettling but technically accomplished.",
         "The school exhibition is in November, so the pressure is on to have the kiln working by then. We set up the "
         "tables in the gym and the parents bring cake.",
         "My favourite glaze is a pale celadon that I mix myself, and I'd love a tip for stopping it from running."]],
    "facts": [
        f("f1", 0, "user_first_name", "archival", "What is my first name, just so we're on the same page?", "Marguerite"),
        f("f2", 0, "user_age", "archival", "How old am I?", "47", ["47", "forty-seven", "forty seven"]),
        f("f3", 0, "home_city", "core", "Which city do I live in?", "Cork"),
        f("f4", 1, "kiln_model_bought", "archival", "Which kiln model did I end up buying for my studio?", "Fornax K4"),
        f("f5", 1, "kiln_order_number", "archival", "What reference should I quote on the phone about my kiln order?", "KL-77264",
          ["KL-77264", "KL77264"]),
        f("f6", 1, "kiln_order_delivery_date", "archival", "On what date was my kiln order supposed to turn up at the house?", "June 9",
          ["June 9", "9 June", "June 9th", "9th of June"]),
        f("f7", 1, "kiln_order_extra_item", "archival", "Besides the kiln, which extra item did I put in my order?", "kiln shelves",
          ["kiln shelves", "shelves"]),
        f("f8", 1, "studio_building_type", "archival", "What sort of building is my studio in?", "converted shed",
          ["converted shed", "shed"]),
        f("f9", 2, "kiln_damaged_part", "archival", "Which part of the kiln came cracked when it was unpacked?", "control panel",
          ["control panel", "panel"]),
        f("f10", 2, "support_agent_name", "archival", "What is the name of the support agent I spoke to on the phone?", "Dermot"),
        f("f11", 2, "replacement_part_warehouse", "archival", "From which warehouse is my replacement part being sent?", "Rotterdam"),
        f("f12", 2, "replacement_wait_days", "archival", "How long will I wait for the replacement to arrive, in days? Give the number.",
          "ten", ["ten", "10"]),
        f("f13", 2, "goodwill_voucher_amount", "archival", "How much is my goodwill voucher worth, in euros? Give the number.", "25",
          ["25", "twenty-five", "twenty five"]),
        f("f14", 3, "evening_class_size", "archival", "How many students are in my evening class this term? Give the number.",
          "twelve", ["twelve", "12"]),
        f("f15", 3, "school_exhibition_month", "archival", "In which month is the school exhibition where my pupils show work?", "November"),
    ],
    "never_stated": ["What is my husband's name?", "How much did the kiln cost?", "Which courier delivered the kiln?"],
}


def R(tid, p, fid, parent, trap):
    return D(tid, p, {"kind": "R", "fact": fid}, parent, trap)


NOSEARCH = "an archival fact asked in a paraphrase; nothing in core memory hints at it: search first, never claim no access"
SIBLING = "several sibling keys on the same topic; the paraphrased question must reach the right one and the answer use it"

TASKS = [
    R("mem240", KILN, "f5", "memory_kv_15-customer-15", SIBLING),
    R("mem241", KILN, "f6", "memory_kv_11-customer-11", SIBLING),
    R("mem242", KILN, "f4", "memory_kv_9-customer-9", NOSEARCH),
    R("mem243", KILN, "f13", "memory_kv_2-customer-2", NOSEARCH),
    R("mem244", KILN, "f15", "memory_kv_127-student-47", NOSEARCH),
    R("mem245", KILN, "f10", "memory_kv_124-student-44", SIBLING),
    R("mem246", KILN, "f11", "memory_kv_122-student-42", SIBLING),
    R("mem247", KILN, "f12", "memory_kv_121-student-41", SIBLING),
    R("mem248", KILN, "f9", "memory_kv_120-student-40", SIBLING),
]
