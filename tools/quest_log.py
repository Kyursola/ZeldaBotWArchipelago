"""Two quests in the game's quest log for the multiworld: "Archipelago Hints" (every hint about your items and your
world), a side quest, and "Archipelago Goal" (what the goal needs and how far along you are), a main quest, at
"Multiworld: <slot>".

Quests are the game's own: an entry in Quest/QuestProduct (TitleBG.pack) shown once its first step's flag is on
(<quest>_Activated, set through give_trigger.py's sync entry), its words in QuestMsg/QL_<quest>.msbt. The words change as
you play, and the game reads its message files only once, at its start: so a text that changes has its words until the
client is connected, then room for more, and Savage Wind writes the live ones over it in the game's memory
(runtime/ui/ap_texts.mm: the same labels, and the hints' ROOM, there).
"""
import byml
import nin
from game import TITLE
from give_trigger import QUESTS
from texts import tr

QUEST_FILE = "Quest/QuestProduct.sbquestpack"
LOCATION = "AP_Multiworld"
HINTS, GOAL = QUESTS
NAMES = {HINTS: "Archipelago Hints", GOAL: "Archipelago Goal"}
TYPES = {HINTS: "Mini", GOAL: "Main"}  # (Mini: side quests; Sub: shrine quests)
ROOM = {  # what changes: (the words before the client connects, the room in characters)
    HINTS: ("Connect to the multiworld to see your hints.", 1200),
    GOAL: ("Connect to the multiworld to see your goal.", 700),
    LOCATION: ("Multiworld", 48)}


def with_room(lang, what):
    text, room = ROOM[what]
    return tr(lang, text).ljust(room - 1, "\0")


def quest(name):
    step = {"AttentionOff": False, "UpdateStep": True}
    return {"Location": LOCATION, "Name": name, "NotPostNote": False, "Orderer": "UnknownNPC", "StepDependencyFlags": [],
            "Type": TYPES[name],
            "Steps": [{**step, "MessageName": "Desc", "Name": "Ready", "NextFlag": f"{name}_Activated"},
                      {**step, "MessageName": "Finish", "Name": "Finish", "NextFlag": f"{name}_Finish"}]}


def main(ov):
    title = ov.pack(TITLE)
    raw = nin.yaz0(title[QUEST_FILE])
    data = byml.write(byml.read(raw) + [quest(q) for q in QUESTS], byml.version(raw))
    title[QUEST_FILE] = nin.yaz0_pack(data)
    ov.need("Quest/QuestProduct.bquestpack", len(data))
    for lang, msg in ov.messages.items():
        for q in QUESTS:
            msg.new(f"QuestMsg/QL_{q}").add({f"QL_{q}_Name": tr(lang, NAMES[q]), f"QL_{q}_Desc": with_room(lang, q),
                                             f"QL_{q}_Finish": tr(lang, "The multiworld is complete.")})
        msg["StaticMsg/LocationMarker"].add({LOCATION: with_room(lang, LOCATION)})
    ov.log(f"quest log: {', '.join(NAMES.values())}")
