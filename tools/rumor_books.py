"""The stables' Rumor Mill books tell rumors of the seed (worlds/botw/rumors.py) before their own text.

A book's event asks whether to read it, then shows its text (label Book00). In between go: AP_Read_<n>, the flag that tells
the client which book Link reads, and the rumors' own text, EventFlowMsg/Archipelago's AP_Rumor<n> - only while AP_Rumors is
on: the client has written them (runtime/ui/ap_rumors.mm, ap_texts.mm: that text has room, and nothing in it). The four
books of the Super Rumor Mill EX have two events, their own and their DLC quest's (TreasureHunt01 to 04), which starts as
the text is read: both are changed, in every pack that has them.
"""
import flows
import nin
from give_trigger import MESSAGES
from world import locations

ROOM = 700  # characters (ap_rumors.mm keeps to what there is)
READY, READ, TEXT = "AP_Rumors", "AP_Read_{}", "AP_Rumor{}"
BOOKS = [actor for actor, _ in locations.BOOKS]
QUESTS = [f"TreasureHunt0{n}" for n in range(1, 5)]


def texts(f):
    """[(the book, the event that shows its text)] of a flow"""
    out = []
    for e in f.flowchart.events:
        act, p = flows.action(e)
        if act == "Demo_Talk" and str(p.get("MessageId", "")).endswith(":Book00"):
            out.append((e.data.actor.v.identifier.name, e))
    return out


def tell_first(fl, book, own):
    """the rumors, then the book's own text"""
    n = BOOKS.index(book)
    tell = fl.action(book, "Demo_Talk", {**own.data.params.data, "MessageId": f"{MESSAGES}:{TEXT.format(n)}"})
    read = fl.system("Demo_FlagON", {"FlagName": READ.format(n)}, tell)
    fl.redirect(own, fl.flag(READY, read, own))
    tell.data.nxt = flows.make_index(own)


def main(ov):
    ov.flags([READY, *(READ.format(n) for n in range(len(BOOKS)))], "event")
    changed = set()
    for name in BOOKS + QUESTS:
        rel, key = f"Event/{name}.sbeventpack", f"EventFlow/{name}{flows.EXT}"
        raw = ov.read(rel)
        files = nin.sarc(raw)
        f = flows.read(files[key])
        fl, shown = flows.Flow(f), texts(f)
        assert shown and {book for book, _ in shown} <= set(BOOKS), f"{name}: not a book's event"
        for book, own in shown:
            tell_first(fl, book, own)
            changed.add(book)
        files[key] = flows.write(f)
        ov.need(key, len(files[key]), new=True)
        data = nin.sarc_write(files, nin.yaz0(raw))
        ov.write(rel, nin.yaz0_pack(data, nin.yaz0_align(raw)), len(data), new=True)
    assert changed == set(BOOKS)
    for msg in ov.messages.values():
        msg[MESSAGES].add({TEXT.format(n): "".ljust(ROOM - 1, "\0") for n in range(len(BOOKS))})
    ov.log(f"rumors: {len(BOOKS)} books, {len(QUESTS)} of their quests")
