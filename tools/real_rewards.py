"""What a check, and what isn't one, shows. The other tools make every chest, Korok, shrine, quest... give the Archipelago
Item, whatever the seed. Which ones are checks, and whose item each holds, only the room knows; so this one, run after
them, leaves in the same files room for each answer, and lists in ap_rewards.txt the bytes that tell them apart. Savage
Wind (runtime/ap_rewards.c) puts the right ones in as the game reads them:
  - not a check in this seed (chests, Koroks): what the game put there, its own name, picture and words with it
  - a check with an item of yours: that item's look-alike (own_items.py, Item_AP_<code>)
  - a check with another player's item: the Archipelago Item (Item_AP_00), as the files have it
  - Hestu's trades: the price the seed gives them (hestu_max_price), and his words for it

ap_rewards.txt, a line each:
    I <item id> <code> [<code of the 2nd copy>...]    the look-alikes
    X shrine|terminal <dungeon> <flag>, X upgrade <n> <flag>   the checks of the events every shrine (or Purah) shares
    T <table> <default bytes>, then = <code> <bytes>  what stands for each code somewhere (the name itself: table N)
    U <number> <flag> <flag>...                       a map unit's chests, and the first of the names they have for them
                                                      in its string table (one each)
    F <overlay file> <its size> [kept|unpacked <place> <size>]   kept: the game keeps the file as it is; unpacked: it keeps
                                                      what the Yaz0 (stored) file at that place in it holds
    E <event flow> <its size>                         the flow itself, wherever it is in memory
                                                      (a map unit, .smubin: unpacked too, if the game has it already)
    <place> <byte> <the game's own byte> <flag> [<table> <byte of it> <flag, event, chest or price>]
A flag is a location's, as its crc32 ("-": none). An event: @shrine, @terminal, @upgrade, @korok (the one Link is at). A
chest: #<its number>, counted from 0 through all the U lines. A price: $<the game's own>; table H has what stands for each
(its code: the number in base 36).

The game takes no map unit whose names aren't in order (byml.accepted; one chest's look-alike written over its own name
made the whole tile vanish, and the game crashed at its title). So a unit's names are the chests' together: the seed's
codes in order, "N <byte of it> #n" the n-th one's, and "S <byte of it> #n" is chest n's way to its name, the number of a
string of the table.

A file's bytes must be where the game reads them: the map units and event packs are stored (Yaz0 without compression),
and the static units, packed compressed in AocMainField.pack, keep those few bytes as they are (nin.yaz0_keep).

Not here: what the game's own thing would double (Hestu's maracas, the Travel Medallion: items of every seed; what quests,
minigames and Hestu give when they aren't checks), the minigames' and Hestu's checks (always the Archipelago Item).
"""
import re
import struct
from typing import NamedTuple

import byml
import flows
import nin
from ap_item import NAME
from game import AOC, TITLE
from overlay import ACTORS, crc, resource
from own_items import CODE, code36, looks
from strip_rewards import HEROES, KOROK_FLOW, strip
from world import items, locations

LIST = "ap_rewards.txt"
FIELD_PACK = AOC + "Pack/AocMainField.pack"
TALK = r"EventFlowMsg/Npc_OldKorok:talk(\d\d)"
KOROK = "@korok"  # (all 900 are checks or none is: they have one event)
TRADES = "Npc_OldKorok", "OldKorok_Help"  # (Hestu's events: what they take is a number of theirs, what he says a message's)
EVENTS = {"Npc_DungeonPriest001": "@shrine", "Demo033_0": "@shrine", "Demo003_0": "@terminal", "Demo032_0": "@upgrade"}
LOCATIONS = locations.LOCATIONS
BY_FLAG = {l["flag"]: l for l in LOCATIONS if "min" not in l}
CHESTS = {l["flag"] for l in LOCATIONS if "Chest" in l["category"]}


def hexed(flag):
    return f"{crc(flag):08x}"


class Row(NamedTuple):
    """a byte of a file that says one thing or another"""
    at: int
    byte: int  # as the file has it
    own: int  # the game's own
    flag: str = "-"
    table: str = ""
    k: int = 0
    whose: object = "-"  # (a unit's chest: its place among them, until the list numbers them all)


class Listing:
    def __init__(self):
        self.tables, self.units, self.files, self.count, self.chests = {}, [], {}, 0, set()

    def table(self, name, default, values):
        """what stands for each code: which of its bytes tell them apart"""
        self.tables[name] = default, values
        return [k for k in range(len(default)) if any(v[k] != default[k] for v in values.values())]

    def unit(self, base, flags, rows):
        """a map unit's rows, its chests numbered"""
        first, self.count = self.count, self.count + len(flags)
        self.units.append(f"U {base} {' '.join(map(hexed, flags))}")
        self.chests.update(flags)
        return [r._replace(whose=f"#{first + r.whose}") for r in rows]

    def file(self, head, rows, where=lambda at: at):
        """a file's rows (head: its line, from the letter on; where: a row's place in it)"""
        rows = [r._replace(at=where(r.at)) for r in rows]
        have = self.files.setdefault(head, {})
        assert not have.keys() & {r.at for r in rows} and len({r.at for r in rows}) == len(rows), head
        have.update((r.at, f"{r.at} {r.byte:02x} {r.own:02x} {r.flag}" + (f" {r.table} {r.k} {r.whose}" if r.table else ""))
                    for r in rows)

    def lines(self):
        ids = {}
        for x in looks():
            ids.setdefault(items.ITEM_IDS[x.item], []).append(x.code)
        yield from (f"I {i} {' '.join(codes)}" for i, codes in ids.items())
        for l in LOCATIONS:
            if l["category"] in ("Shrine", "Rune Terminal"):
                yield f"X {'shrine' if l['category'] == 'Shrine' else 'terminal'} {int(l['dungeon'][7:])} {l['hash']:08x}"
            elif l["category"] == "Rune Upgrade":
                yield f"X upgrade {l['min']} {l['hash']:08x}"
        for name, (default, values) in self.tables.items():
            yield f"T {name} {default.hex()}"
            yield from (f"= {code} {v.hex()}" for code, v in values.items())
        yield from self.units
        for head, rows in self.files.items():
            yield head
            yield from (rows[at] for at in sorted(rows))


def u32(n):
    return struct.pack("<I", n)


def named_in(data):
    """where the Archipelago Item's name is in an event flow"""
    return [at for at in range(len(data)) if data.startswith(NAME.encode() + b"\0", at)] if NAME.encode() in data else []


def code_rows(at, whose, flag="-", own=NAME[CODE:].encode()):
    """the code in the name at that place"""
    return [Row(at + CODE + k, ord(NAME[CODE + k]), own[k], flag, "N", k, whose) for k in range(2)]


# ---- the chests
def tell_apart(unit, prefix, held, version):
    """a map unit (its objects) written so that each of its chests can name another item: (its bytes, the number of the
    first of their names in its string table, the chests' flags, rows: whose: the chest's place among them); held: what each
    chest held in the game, by its HashId"""
    mine = []
    for i, o in enumerate(unit.get("Objs", [])):
        flag, p = f"{prefix}_{o.get('UnitConfigName')}_{o['HashId']}", o.get("!Parameters")
        if flag in BY_FLAG and p.get("DropActor") == NAME:
            can = "vanilla" in BY_FLAG[flag] or "small_key" in BY_FLAG[flag]
            mine.append((i, flag, p, held.get(o["HashId"]) if can else None))
    assert len(mine) <= 6 * 36, "more chests than names between the codes and the shops' Archipelago Items"
    for n, (_, _, p, _) in enumerate(mine):  # (names no code can be, in order, right after the others' "00")
        p["DropActor"] = NAME[:CODE] + chr(0x5B + n // 36) + chr(0x5B + n % 36)
    data = bytearray(byml.write(unit, version, more={own for *_, own in mine if own}, apart={id(p) for _, _, p, _ in mine}))
    if not mine:
        return bytes(data), 0, [], []
    places = byml.Places(data)
    number = {s: k for k, (_, s) in enumerate(places.strings)}
    base = number[mine[0][2]["DropActor"].encode()]
    objs, rows = places.items(places.get(places.root, "Objs")), []
    for n, (i, flag, p, own) in enumerate(mine):
        name = places.strings[base + n][0]
        assert number[p["DropActor"].encode()] == base + n
        p["DropActor"] = NAME
        data[name + CODE:name + CODE + 2] = NAME[CODE:].encode()
        rows += code_rows(name, n)
        at = places.get(places.get(objs[i], "!Parameters", True), "DropActor")
        now, was = u32(base + n), u32(number[own.encode()] if own else base + n)
        for k in range(4):
            if len({u32(base + j)[k] for j in range(len(mine))} | {was[k]}) > 1:
                rows.append(Row(at + k, now[k], was[k], hexed(flag) if own else "-", "S", k, n))
    return bytes(data), base, [flag for _, flag, _, _ in mine], rows


def overworld(ov, out):
    """the loose units, and the static ones again in the add-on content's field pack (the copy the game reads)"""
    statics = {}
    for u in ov.units:
        if not u.changed:
            continue
        game = nin.yaz0(u.raw)
        data, *chests = tell_apart(u.map, "MainField", u.held, byml.version(game))
        rows, align = out.unit(*chests), nin.yaz0_align(u.raw)
        packed = nin.yaz0_store(data, align)
        ov.write(u.rel, packed)
        ov.grew(resource(u.rel), len(data) - len(game))
        out.file(f"F {u.rel} {len(packed)} unpacked 0 {len(data)}", rows, nin.stored)
        if u.kind == "Static":
            statics[u.rel.removeprefix(AOC)] = data, align, rows
    raw = ov.read(FIELD_PACK)
    files, where = nin.sarc(raw), {}
    for name, data in files.items():
        if name in statics:
            new, align, rows = statics[name]
            files[name], where[name] = nin.yaz0_keep(new, align, [r.at for r in rows])
        elif data[:4] == b"Yaz0":  # (the rest packed tighter: the game keeps the pack whole, it mustn't grow)
            files[name] = min(nin.yaz0_pack(nin.yaz0(data), nin.yaz0_align(data), 9), data, key=len)
    assert statics.keys() <= files.keys()
    pack = nin.Sarc(nin.sarc_write(files, raw))
    ov.write(FIELD_PACK, bytes(pack))
    for name, (_, _, rows) in statics.items():
        start, at = pack.at(name), where[name]
        out.file(f"F {FIELD_PACK} {len(pack.data)} kept", rows, lambda o: start + at[o])
    return len(pack.data) - len(raw)


def dungeons(ov, out):
    """the shrines and the Divine Beasts: a pack each, not compressed, with its map units in it"""
    for name in [f"Dungeon{i:03d}" for i in range(137)] + list(HEROES):
        rel = next((r for r in (f"{AOC}Pack/{name}.pack", f"Pack/{name}.pack") if ov.has(r)), None)
        if not rel:
            continue
        pack, rows = nin.Sarc(ov.read(rel)), {}
        for key, raw in pack.items():
            if not key.endswith(".smubin"):
                continue
            game = nin.yaz0(raw)
            unit = byml.read(game)
            held, changed = strip(unit.get("Objs", []), hearts=name in HEROES)
            if changed:
                data, *chests = tell_apart(unit, "CDungeon" if "/CDungeon/" in key else "MainFieldDungeon", held,
                                           byml.version(game))
                pack[key], rows[key] = nin.yaz0_store(data, nin.yaz0_align(raw)), out.unit(*chests)
                ov.grew(resource((AOC if rel.startswith(AOC) else "") + key), len(data) - len(game))
        if rows:
            ov.write(rel, bytes(pack))
        for key in rows:
            start = pack.at(key)
            out.file(f"F {rel} {len(pack.data)}", rows[key], lambda o: start + nin.stored(o))


# ---- Hestu's trades
def said(flow):
    """{price: the number of the message Hestu says it with}: the talk right before each trade"""
    out = {}
    for e in flows.read(flow).flowchart.events:
        line = re.fullmatch(TALK, str(flows.action(e)[1].get("MessageId")))
        for trade in flows.after(e) if line else ():
            p = getattr(trade.data, "params", None)
            for price in (v for k, v in (p.data if p else {}).items() if k.startswith("PorchNuts")):
                assert out.setdefault(price, line[1]) == line[1]
    return out


def trades(flow, words):
    """the bytes of the prices in one of Hestu's events: what a trade asks for, what it takes (the same, below zero) and
    the message that says it. Where they are: the event written again with other ones"""
    prices, numbers = sorted(words), {n: p for p, n in words.items()}
    rows = []
    for spoken in (False, True):
        f = flows.read(flow)
        for e in f.flowchart.events:
            p = getattr(e.data, "params", None)
            seeds = p and p.data.get("PorchItemName") == "Obj_KorokNuts"
            for k, v in (p.data if p else {}).items():
                line = re.fullmatch(TALK, str(v)) if spoken else None
                if line and line[1] in numbers:
                    p.data[k] = v[:-2] + chr(65 + prices.index(numbers[line[1]])) + "!"
                elif not spoken and isinstance(v, int) and (k.startswith(("PorchNuts", "PayNuts", "PeyNuts")) or
                                                            seeds and k in ("Count", "Value") and abs(v) > 1):
                    p.data[k] = (64 + prices.index(abs(v))) * (1 if v > 0 else -1)
        other = flows.write(f)
        assert len(other) == len(flow)
        for at in (k for k in range(len(flow)) if flow[k] != other[k]):
            if spoken and other[at] != ord("!"):  # (the message's first digit, the second right after it)
                price = prices[other[at] - 65]
                rows += [Row(at + k, flow[at + k], flow[at + k], "-", "H", 2 + k, f"${price}") for k in range(2)]
            elif not spoken:
                below = other[at] > 127
                price = prices[(256 - other[at] if below else other[at]) - 64]
                assert flow[at] == (256 - price if below else price)
                rows.append(Row(at, flow[at], flow[at], "-", "H", int(below), f"${price}"))
    return rows


# ---- the events
def events(ov, out):
    """the Koroks' gift: its words for the seed, changed in place by strip_rewards.py (the game keeps the pack, and has a
    copy of the flow from the start). Elsewhere the one name an event has for its gift, in a pack read when it's needed"""
    pack, game = nin.Sarc(ov.read(TITLE)), ov.title[KOROK_FLOW]
    flow, rows = pack[KOROK_FLOW], {}
    assert len(flow) == len(game)
    for at in named_in(flow):
        rows.update((r.at, r) for r in code_rows(at, KOROK, KOROK, game[at + CODE:]))
    assert rows
    rows = list((rows | {k: Row(k, a, b, KOROK) for k, (a, b) in enumerate(zip(flow, game)) if a != b and k not in rows})
                .values())
    start = pack.at(KOROK_FLOW)
    out.file(f"F {TITLE} {len(pack.data)} kept", rows, lambda o: start + o)
    out.file(f"E {event_of(KOROK_FLOW)} {len(flow)}", rows)

    quests, shared = set(), {}
    words = said(nin.Sarc(ov.read("Event/Npc_OldKorok.sbeventpack"))["EventFlow/Npc_OldKorok.bfevfl"])
    assert sorted(words) == locations.HESTU_PRICES
    out.table("H", bytes(4), {code36(n): bytes([n, 256 - n]) + words[n].encode() for n in words})
    for rel in ov.made("Event", ".sbeventpack"):
        raw, rows = ov.read(rel), {}
        pack = nin.Sarc(raw)
        for key, flow in pack.items():
            name = event_of(key)
            if name == "ClearRemains":  # (a power each: in place of the game's own names)
                game = nin.Sarc(ov.original_file(rel))[key]
                beast = {hero.encode(): f"Clear_{b}" for b, hero in HEROES.items()}
                rows[key] = [r for at in named_in(flow)
                             for r in code_rows(at, hexed(beast[game[at + len("Obj_HeroSoul_"):game.index(b"\0", at)]]))]
                assert len(rows[key]) == 2 * len(beast)
            elif name in TRADES:
                rows[key] = trades(flow, words)
                shared[name] = f"E {name} {len(flow)}", rows[key]
            elif name in EVENTS or ov.gifts.get(name) in BY_FLAG:
                rows[key] = [r for at in named_in(flow) for r in code_rows(at, EVENTS.get(name) or hexed(ov.gifts[name]))]
                if name in EVENTS:
                    shared[name] = f"E {name} {len(flow)}", rows[key]
                elif rows[key]:
                    quests.add(name)
        if any(rows.values()):
            packed = nin.yaz0_store(bytes(pack), nin.yaz0_align(raw))
            ov.write(rel, packed)
            for key in rows:
                start = pack.at(key)
                out.file(f"F {rel} {len(packed)}", rows[key], lambda o: nin.stored(start + o))
    for head, rows in shared.values():
        out.file(head, rows)
    return len(quests)


def event_of(key):
    return key.rsplit("/", 1)[1].removesuffix(".bfevfl")


# ---- the shops
def shops(ov, out):
    """each slot has an Archipelago Item of its own (shop_sanity.py): its picture is the one the actor table names, its name
    and words the ones the message file's labels lead to"""
    slots = {f"Item_AP_s{l['flag'].removeprefix('AP_Shop_')}": f"{l['hash']:08x}" for l in LOCATIONS if l["category"] == "Shop"}
    codes = [x.code for x in looks()]
    raw = ov.read(ACTORS)
    data = nin.yaz0(raw)
    places = byml.Places(data)
    number, picture = {s: k for k, (_, s) in enumerate(places.strings)}, {}
    for at in places.items(places.get(places.root, "Actors")):
        name = places.strings[places.u32(places.get(at, "name", True))][1].decode()
        if name.startswith("Item_AP_"):
            picture[name] = places.get(at, "itemUseIconActorName", True)
    shown = {name: slots[name.rstrip("_")] for name in picture if name.rstrip("_") in slots}
    pics = {c: data[picture[f"Item_AP_{c}"]:][:4] for c in codes}
    default = u32(number[NAME.encode()])
    apart = out.table("P", default, pics)
    assert all(data[picture[name]:][:4] == default for name in shown)
    out.file(f"F {ACTORS} {len(raw)} unpacked 0 {len(data)}",
             [Row(picture[name] + k, default[k], default[k], "-", "P", k, whose) for name, whose in shown.items() for k in apart],
             nin.stored)
    for lang, msg in ov.messages.items():
        rel = f"Pack/Bootup_{lang}.pack"
        pack = nin.Sarc(ov.read(rel))
        raw = pack[msg.key]
        texts = nin.Sarc(raw)
        labels, start, inside = nin.Msbt(texts["ActorType/Item.msbt"]).places(), pack.at(msg.key), texts.at("ActorType/Item.msbt")
        rows = []
        for what in ("Name", "Desc"):
            # (a slot's own words stay for others' items: its bytes as they are for "00", which the table can't say)
            values = {c: u32(labels[f"Item_AP_{c}_{what}"][1]) for c in codes}
            out.table(lang + what[0], u32(labels[f"{NAME}_{what}"][1]), values)
            for name, whose in shown.items():
                at, mine = labels[f"{name}_{what}"][0], u32(labels[f"{name}_{what}"][1])
                rows += [Row(at + k, mine[k], mine[k], "-", lang + what[0], k, whose)
                         for k in range(4) if any(v[k] != mine[k] for v in values.values())]
        out.file(f"F {rel} {len(pack.data)} unpacked {start} {len(texts.data)}", rows, lambda o: start + nin.stored(inside + o))
    return len(shown)


def main(ov):
    out = Listing()
    out.table("N", NAME[CODE:].encode(), {x.code: x.code.encode() for x in looks()})
    more = overworld(ov, out)
    dungeons(ov, out)
    quests = events(ov, out)
    slots = shops(ov, out)
    ov.write_text(LIST, out.lines())
    ov.log(f"rewards: {len(out.chests)} of {len(CHESTS)} chests, {slots} shop slots, {quests} quests' events; "
           f"{len(out.files)} files, {sum(map(len, out.files.values()))} bytes listed; {FIELD_PACK} {more:+d} bytes")
    if CHESTS - out.chests:
        ov.log("not found: " + ", ".join(sorted(CHESTS - out.chests)))
