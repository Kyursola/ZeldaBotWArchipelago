"""What a check, and what isn't one, shows. The other tools make every chest, Korok, shrine, quest... give the Archipelago
Item, whatever the seed. Which ones are checks, and whose item each holds, only the room knows; so this one, run after
them, leaves in the same files room for each answer, and lists in <overlay>/ap_rewards.txt the bytes that tell them
apart. Savage Wind (runtime/ap_rewards.c) puts the right ones in as the game reads them:
  - not a check in this seed (chests, Koroks): what the game put there, its own name, picture and words with it
  - a check with an item of yours: that item's look-alike (tools/own_items.py, Item_AP_<code>), but not in a shrine's
    or a Divine Beast's chest: there the Archipelago Item, and the item's own scene when it comes. Ja Baij's room
    (Dungeon041) was not drawn, on every visit, with a look-alike of yours in each of its chests (Item_AP_5N, 1B), and
    drawn again with the Archipelago Item in both (user play test 2026-12-21); why, not found
  - a check with another player's item: the Archipelago Item (Item_AP_00), as the files have it

ap_rewards.txt, a line each:
    I <item id> <code> [<code of the 2nd copy>...]    the look-alikes
    X shrine|terminal <dungeon> <flag>, X upgrade <n> <flag>   the checks of the events every shrine (or Purah) shares
    T <table> <default bytes>, then = <code> <bytes>  what stands for each code somewhere (the name itself: table N)
    F <overlay file> <its size> [kept|unpacked <place> <size>]   kept: the game keeps the file as it is; unpacked: it keeps
                                                      what the Yaz0 (stored) file at that place in it holds
    E <event flow> <its size>                         the flow itself, wherever it is in memory
                                                      (a map unit, .smubin: unpacked too, if the game has it already)
    <place> <byte> <the game's own byte> <flag> [<table> <byte of it> <flag or event>]
A flag is a location's, as its crc32 ("-": none). An event: @shrine, @terminal, @upgrade, @korok (the one Link is at).

A file's bytes must be where the game reads them: the map units and event packs are stored (Yaz0 without compression),
and the static units, packed compressed in AocMainField.pack, keep those few bytes as they are (yaz0_keep).

Not here: what the game's own thing would double (Hestu's maracas, the Travel Medallion: items of every seed; what quests,
minigames and Hestu give when they aren't checks), the minigames' and Hestu's checks (always the Archipelago Item).

    botw_ap/.venv/Scripts/python -I tools/real_rewards.py "<Savage Wind>/extracted" <overlay folder>
"""
import glob
import json
import os
import struct
import sys
import zlib

import oead

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import byml  # noqa: E402
import nin  # noqa: E402
from ap_item import NAME, put  # noqa: E402
from give_trigger import rstb_update  # noqa: E402
from own_items import looks  # noqa: E402
from shops import field_units  # noqa: E402
from texts import langs  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LOCATIONS = json.load(open(os.path.join(HERE, "..", "worlds", "botw", "data", "locations.json"), encoding="utf8"))
BY_FLAG = {l["flag"]: l for l in LOCATIONS if "min" not in l}
# the chests that can be given back, by their flag: what makes two of them checks or not together
CHESTS = {f for f, l in BY_FLAG.items() if "vanilla" in l or "small_key" in l}
KOROK = next(l["hash"] for l in LOCATIONS if l["category"] == "Korok")  # (all 900 are checks or none is)
KOROK_FLOW = "Demo017_0"
BEASTS = {"Zora": "Clear_RemainsWater", "Rito": "Clear_RemainsWind", "Goron": "Clear_RemainsFire",
          "Gerudo": "Clear_RemainsElectric"}
EVENTS = {"Npc_DungeonPriest001": "@shrine", "Demo033_0": "@shrine", "Demo003_0": "@terminal", "Demo032_0": "@upgrade"}
RSTB = "System/Resource/ResourceSizeTable.product.srsizetable"
CODE = len(NAME) - 2  # (the code's place in an Archipelago Item's name)


def unyaz(raw):
    return bytes(oead.yaz0.decompress(raw)) if raw[:4] == b"Yaz0" else bytes(raw)


def crc(flag):
    return zlib.crc32(flag.encode())


class Byml:
    """a BYML's bytes, to find where its values are"""
    def __init__(self, data):
        self.d = data
        self.keys, self.strs = (self.table(self.u32(o)) for o in (4, 8))

    def u32(self, o):
        return struct.unpack_from("<I", self.d, o)[0]

    def table(self, off):
        """[(place, string)]"""
        out = []
        for k in range(self.u32(off) >> 8):
            o = off + self.u32(off + 4 + 4 * k)
            out.append((o, self.d[o:self.d.index(b"\0", o)]))
        return out

    def find(self, off, key):
        """where the value under `key` is, in the container at `off`; None: no such key"""
        for k in range(self.u32(off) >> 8):
            if self.keys[self.u32(off + 4 + 8 * k) & 0xFFFFFF][1] == key:
                return off + 8 + 8 * k
        return None

    def items(self, off):
        """where each value of the array at `off` is"""
        n = self.u32(off) >> 8
        return [off + 4 + ((n + 3) & ~3) + 4 * k for k in range(n)]


def unit(now, game, prefix, done):
    """A map unit of the overlay (unpacked), its chests' real contents read from the game's own: (the unit with both
    names and a name of its own for every chest, rows: [(place, byte, the game's own, flag, code's byte or None)]), or
    (None, []) with no chest in it"""
    m = byml.read(now)
    real = {o["HashId"]: (o.get("!Parameters") or {}).get("DropActor") for o in byml.read(game).get("Objs", [])}
    mine = {}  # object's index -> (flag, the real one or None)
    for i, o in enumerate(m.get("Objs", [])):
        flag = f"{prefix}_{o.get('UnitConfigName')}_{o['HashId']}"
        p = o.get("!Parameters")
        if flag in BY_FLAG and p.get("DropActor") == NAME:
            own = real.get(o["HashId"]) if flag in CHESTS else None
            mine[i] = (flag, own)
            # (a name of its own, two bytes no text has for its code until it's written)
            p["DropActor"] = NAME[:CODE] + chr(1 + len(mine) // 100) + chr(1 + len(mine) % 100)
            done.add(flag)
    if not mine:
        return None, []
    new = bytearray(byml.write(m, struct.unpack_from("<H", now, 2)[0], more={own for _, own in mine.values() if own},
                               apart={id(m["Objs"][i]["!Parameters"]) for i in mine}))
    b = Byml(bytes(new))
    number = {s: k for k, (_, s) in enumerate(b.strs)}
    objs, rows = b.items(b.u32(b.find(b.u32(12), b"Objs"))), []
    for i, (flag, own) in mine.items():
        at = b.find(b.u32(b.find(b.u32(objs[i]), b"!Parameters")), b"DropActor")
        name = b.strs[b.u32(at)][0]
        new[name + CODE:name + CODE + 2] = NAME[CODE:].encode()
        rows += [(name + CODE + k, ord(NAME[CODE + k]), ord(NAME[CODE + k]), flag, k) for k in range(2)]
        if own:
            a, r = new[at:at + 4], struct.pack("<I", number[own.encode()])
            rows += [(at + k, a[k], r[k], flag, None) for k in range(4) if a[k] != r[k]]
    assert len({r[0] for r in rows}) == len(rows)
    assert byml.read(bytes(new)) == byml.read(now), "the unit changed"
    return bytes(new), sorted(rows, key=lambda r: r[0])


def stored(at):
    """where byte `at` of the unpacked data is in a Yaz0 file without compression (nin.yaz0_store)"""
    return 16 + at // 8 * 9 + 1 + at % 8


def yaz0_keep(data, align, keep):
    """Yaz0 with the bytes at `keep` written as themselves and copied by nothing else in it, so each can be changed in
    the packed file: (packed, {place: place in the packed file}). Every other piece as oead packs it."""
    raw = bytes(oead.yaz0.compress(data, data_alignment=align, level=9))
    held = bytearray(len(data) + 1)
    for k in keep:
        held[k] = 1
    ops, i, at = [], 16, 0  # (place, None: the byte itself, or the copy's bytes)
    while at < len(data):
        code = raw[i]
        i += 1
        for bit in range(7, -1, -1):
            if at >= len(data):
                break
            if code >> bit & 1:
                ops.append((at, None))
                i += 1
                at += 1
                continue
            b1, b2 = raw[i], raw[i + 1]
            dist, n, step = ((b1 & 0xF) << 8 | b2) + 1, (b1 >> 4) + 2, 2
            if not b1 >> 4:
                n, step = raw[i + 2] + 0x12, 3
            if 1 in held[at - dist:at - dist + n] or 1 in held[at:at + n]:
                ops += [(k, None) for k in range(at, at + n)]
            else:
                ops.append((at, raw[i:i + step]))
            i += step
            at += n
    out, where = bytearray(raw[:16]), {}
    for k in range(0, len(ops), 8):
        head = len(out)
        out.append(0)
        for j, (o, copy) in enumerate(ops[k:k + 8]):
            if copy is None:
                out[head] |= 0x80 >> j
                if held[o]:
                    where[o] = len(out)
                out.append(data[o])
            else:
                out += copy
    return bytes(out), where


def msbt_places(data):
    """a message file's {label: (where its text's number is, that number)}"""
    o = 0x20
    for _ in range(struct.unpack_from("<H", data, 0x0E)[0]):
        size = struct.unpack_from("<I", data, o + 4)[0]
        if data[o:o + 4] == b"LBL1":
            base, out = o + 16, {}
            for k in range(struct.unpack_from("<I", data, base)[0]):
                n, at = struct.unpack_from("<II", data, base + 4 + 8 * k)
                at += base
                for _ in range(n):
                    ln = data[at]
                    out[data[at + 1:at + 1 + ln].decode()] = (at + 1 + ln, struct.unpack_from("<I", data, at + 1 + ln)[0])
                    at += 5 + ln
            return out
        o = (o + 16 + size + 15) & ~15
    raise ValueError("no labels")


def sarc_at(data, name):
    """where a file of an unpacked SARC starts"""
    return struct.unpack_from("<I", data, 0x0C)[0] + nin._sarc_ranges(data)[name][0]


def main(ex, out):
    romfs, aoc = os.path.join(ex, "romfs"), os.path.join(ex, "aoc1")
    rd = lambda p: open(p, "rb").read()
    real_size = os.path.getsize
    files, how, grown, chests = {}, {}, {}, set()  # files: rel -> its rows' lines, by place; how: what follows "F"'s size
    codes = [c for _, _, c, *_ in looks()]
    tables = {"N": (NAME[CODE:].encode(), {c: c.encode() for c in codes})}

    def row(rel, place, a, r, flag, table=None, k=0, whose=None):
        line = f"{place} {a:02x} {r:02x} {flag if isinstance(flag, str) else format(flag, '08x')}"
        if table:
            line += f" {table} {k} {whose if isinstance(whose, str) else format(whose, '08x')}"
        files.setdefault(rel, {})
        assert place not in files[rel], (rel, place)
        files[rel][place] = line

    def keep(rel, rows, where, look=True):
        """look: a check of the player's own shows its look-alike (else the Archipelago Item, the name's bytes kept)"""
        for o, a, r, flag, k in rows:
            row(rel, where(o), a, r, crc(flag), *(("N", k, crc(flag)) if k is not None and look else ()))

    def size_name(rel):
        rel = ("Aoc/0010/" + rel[len("aoc/0010/"):]) if rel.startswith("aoc/0010/") else rel
        return rel.replace(".smubin", ".mubin")

    # ---- the overworld's chests: the loose units, and the static ones again in AocMainField.pack (the copy the game reads)
    statics = {}
    for _, kind, rel, raw in field_units(ex):
        p = rel and os.path.join(out, rel)
        if not p or not os.path.exists(p):
            continue
        mine = rd(p)
        now = unyaz(mine)
        new, rows = unit(now, unyaz(raw), "MainField", chests)
        if new is None:
            continue
        assert mine[:4] == b"Yaz0", rel
        align = struct.unpack_from(">I", mine, 8)[0]
        put(out, rel, nin.yaz0_store(new, align))
        keep(rel, rows, stored)
        how[rel] = f" unpacked 0 {len(new)}"
        grown[size_name(rel)] = len(new) - len(now)
        if kind == "Static":
            statics[rel[len("aoc/0010/"):]] = (new, align, rows)
    rel = "aoc/0010/Pack/AocMainField.pack"
    pack = oead.Sarc(rd(os.path.join(out, rel)))
    w, where = oead.SarcWriter.from_sarc(pack), {}
    for f in pack.get_files():
        if f.name in statics:
            new, align, rows = statics[f.name]
            w.files[f.name], where[f.name] = yaz0_keep(new, align, [r[0] for r in rows])
        elif bytes(f.data[:4]) == b"Yaz0":  # (the rest packed tighter: the game keeps the pack whole, it mustn't grow)
            b = bytes(f.data)
            tight = bytes(oead.yaz0.compress(unyaz(b), data_alignment=struct.unpack_from(">I", b, 8)[0], level=9))
            if len(tight) < len(b):
                w.files[f.name] = tight
    data = bytes(w.write()[1])
    put(out, rel, data)
    how[rel] = " kept"
    for name, (_, _, rows) in statics.items():
        keep(rel, rows, lambda o, n=name, b=sarc_at(data, name): b + where[n][o])
    more = len(data) - real_size(os.path.join(aoc, "Pack", "AocMainField.pack"))
    # ---- the shrines' and the Divine Beasts': units stored inside a pack that isn't compressed
    for nm in [f"Dungeon{i:03d}" for i in range(137)] + ["RemainsWater", "RemainsWind", "RemainsFire", "RemainsElectric"]:
        for src, pre in ((aoc, "aoc/0010/"), (romfs, "")):
            rel, p = f"{pre}Pack/{nm}.pack", os.path.join(src, "Pack", nm + ".pack")
            if not os.path.exists(p) or not os.path.exists(os.path.join(out, rel)):
                continue
            data, game, todo = rd(os.path.join(out, rel)), nin.sarc(rd(p)), {}
            for k, v in nin.sarc(data).items():
                if not k.endswith(".smubin") or (nm.startswith("Dungeon") and "/CDungeon/" not in k):
                    continue
                now = unyaz(v)
                new, rows = unit(now, unyaz(game[k]),
                                 "CDungeon" if nm.startswith("Dungeon") else "MainFieldDungeon", chests)
                if new is None:
                    continue
                assert v[:4] == b"Yaz0", k
                data = nin.sarc_replace_inplace(data, k, nin.yaz0_store(new, struct.unpack_from(">I", v, 8)[0]))
                todo[k] = rows
                grown[size_name(pre + k)] = len(new) - len(now)
            if todo:
                put(out, rel, data)
                for k, rows in todo.items():  # (no look-alike in there: see the top)
                    keep(rel, rows, lambda o, b=sarc_at(data, k): b + stored(o), look=False)
            break
    want = {f for f, l in BY_FLAG.items() if "Chest" in l["category"]}

    # ---- the events. The Korok's gift: its words for the seed, changed in place by strip_rewards.py (the game keeps the
    # pack); elsewhere the one name an event has for its gift, in a pack read when it's needed
    rel = "Pack/TitleBG.pack"
    data = rd(os.path.join(out, rel))
    flow = f"EventFlow/{KOROK_FLOW}.bfevfl"
    mine, game = nin.sarc(data)[flow], nin.sarc(rd(os.path.join(romfs, rel)))[flow]
    assert len(mine) == len(game) and NAME.encode() in mine and NAME.encode() not in game, flow
    at, how[rel] = sarc_at(data, flow), " kept"
    names = [o for o in range(len(mine)) if mine.startswith(NAME.encode() + b"\0", o)]
    korok = {}
    for k in range(len(mine)):
        o = next((o for o in names if 0 <= k - o - CODE < 2), None)
        if o is not None:
            korok[k] = (mine[k], game[k], KOROK, "N", k - o - CODE, "@korok")
        elif mine[k] != game[k]:
            korok[k] = (mine[k], game[k], KOROK)
    for k, r in korok.items():
        row(rel, at + k, *r)
        row(KOROK_FLOW, k, *r)  # (and the flow itself: the game has its own copy of it from the start)
    korok_size = len(mine)
    whose = dict(EVENTS)
    for line in open(os.path.join(out, "ap_flows.txt"), encoding="ascii"):  # (tools/quest_rewards.py)
        name, flag = line.split()
        if flag in BY_FLAG:
            whose.setdefault(name, crc(flag))
    flows, quests = {}, set()
    for pre in ("", "aoc/0010/"):
        for p in sorted(glob.glob(os.path.join(out, pre, "Event", "*.sbeventpack"))):
            rel, raw = f"{pre}Event/{os.path.basename(p)}", rd(p)
            data, found = unyaz(raw), []
            for k, v in nin.sarc(data).items():
                name = os.path.basename(k)[:-len(".bfevfl")]
                if not k.endswith(".bfevfl") or (name not in whose and name != "ClearRemains"):
                    continue
                at = [o for o in range(len(v)) if v.startswith(NAME.encode() + b"\0", o)] if NAME.encode() in v else []
                if name == "ClearRemains":  # (a power each: in place of the game's own names)
                    game = nin.sarc(rd(os.path.join(romfs, "Event", os.path.basename(p))))[k]
                    assert len(game) == len(v) and len(at) == 4
                    found += [(k, o, crc(BEASTS[game[o + len("Obj_HeroSoul_"):game.index(b"\0", o)].decode()])) for o in at]
                elif at:
                    found += [(k, o, whose[name]) for o in at]
                    if name in EVENTS:
                        flows[name] = (len(v), at, whose[name])
                    else:
                        quests.add(name)
            if not found:
                continue
            put(out, rel, nin.yaz0_store(data, struct.unpack_from(">I", raw, 8)[0]))
            for k, o, flag in found:
                for j in range(2):
                    c = ord(NAME[CODE + j])
                    row(rel, stored(sarc_at(data, k) + o + CODE + j), c, c, "-", "N", j, flag)

    # ---- the shops: each slot has an Archipelago Item of its own (tools/shop_items.py); its picture is the one the actor
    # table names, its name and words the ones the message file's labels lead to
    def table(name, default, values):
        """which of a table's bytes tell its codes apart"""
        tables[name] = (default, values)
        return [k for k in range(len(default)) if any(v[k] != default[k] for v in values.values())]

    slots = {f"Item_AP_{l['flag'][len('AP_Shop_'):]}": crc(l["flag"]) for l in LOCATIONS if l["category"] == "Shop"}
    slot = lambda actor: slots.get(actor.rstrip("_"))
    rel = "Actor/ActorInfo.product.sbyml"
    raw = rd(os.path.join(out, rel))
    d = unyaz(raw)
    assert nin.yaz0_store(d, struct.unpack_from(">I", raw, 8)[0]) == raw, rel
    b = Byml(d)
    num, pics = lambda s: struct.pack("<I", next(k for k, (_, t) in enumerate(b.strs) if t == s.encode())), {}
    named = {}
    for at in b.items(b.u32(b.find(b.u32(12), b"Actors"))):
        e = b.u32(at)
        name = b.strs[b.u32(b.find(e, b"name"))][1].decode()
        if name.startswith("Item_AP_"):
            named[name] = b.find(e, b"itemUseIconActorName")
    for c in codes:
        pics[c] = d[named[f"Item_AP_{c}"]:][:4]
    ks = table("P", num(NAME), pics)
    shown = {n: o for n, o in named.items() if slot(n)}
    for n, o in shown.items():
        assert d[o:o + 4] == num(NAME), n
        for k in ks:
            row(rel, stored(o + k), d[o + k], d[o + k], "-", "P", k, slot(n))
    how[rel] = f" unpacked 0 {len(d)}"
    for lang in langs(romfs):
        rel, key = f"Pack/Bootup_{lang}.pack", f"Message/Msg_{lang}.product.ssarc"
        pack = rd(os.path.join(out, rel))
        raw = nin.sarc(pack)[key]
        d = unyaz(raw)
        assert nin.yaz0_store(d, struct.unpack_from(">I", raw, 8)[0]) == raw, rel
        base, msg = sarc_at(pack, key), sarc_at(d, "ActorType/Item.msbt")
        labels = msbt_places(nin.sarc(d)["ActorType/Item.msbt"])
        for what in ("Name", "Desc"):
            # (a slot's own words stay for others' items: its bytes as they are for "00", which the table can't say)
            vals = {c: struct.pack("<I", labels[f"Item_AP_{c}_{what}"][1]) for c in codes}
            table(f"{lang}{what[0]}", struct.pack("<I", labels[f"{NAME}_{what}"][1]), vals)
            for n in shown:
                o, mine = labels[f"{n}_{what}"]
                mine = struct.pack("<I", mine)
                for k in range(4):
                    if any(v[k] != mine[k] for v in vals.values()):
                        row(rel, base + stored(msg + o + k), mine[k], mine[k], "-", f"{lang}{what[0]}", k, slot(n))
        how[rel] = f" unpacked {base} {len(d)}"

    # ---- the size table: what each one takes more than before
    sizes = rd(os.path.join(out, RSTB))
    t = unyaz(sizes)
    size = {struct.unpack_from("<I", t, 12 + 8 * k)[0]: struct.unpack_from("<I", t, 16 + 8 * k)[0]
            for k in range(struct.unpack_from("<I", t, 4)[0])}
    need = {n: size[crc(n)] + (g + 63 & ~31) for n, g in grown.items() if g > 0 and crc(n) in size}
    put(out, RSTB, rstb_update(sizes, need))
    with open(os.path.join(out, "ap_rewards.txt"), "w", encoding="ascii", newline="\n") as f:
        by_item = {}
        for i, _, c, *_ in looks():
            by_item.setdefault(i, []).append(c)
        f.writelines(f"I {i} {' '.join(c)}\n" for i, c in by_item.items())
        for l in LOCATIONS:
            if l["category"] in ("Shrine", "Rune Terminal"):
                f.write(f"X {'shrine' if l['category'] == 'Shrine' else 'terminal'} {int(l['dungeon'][7:])} {l['hash']:08x}\n")
            elif l["category"] == "Rune Upgrade":
                f.write(f"X upgrade {l['min']} {l['hash']:08x}\n")
        for n, (default, values) in tables.items():
            f.write(f"T {n} {default.hex()}\n")
            f.writelines(f"= {c} {v.hex()}\n" for c, v in values.items())
        files_korok = files.pop(KOROK_FLOW)
        f.write(f"E {KOROK_FLOW} {korok_size}\n")
        f.writelines(files_korok[o] + "\n" for o in sorted(files_korok))
        for rel, rows in files.items():
            f.write(f"F {rel} {real_size(os.path.join(out, rel))}{how.get(rel, '')}\n")
            f.writelines(rows[o] + "\n" for o in sorted(rows))
        for name, (n, at, flag) in flows.items():
            f.write(f"E {name} {n}\n")
            f.writelines(f"{o + CODE + j} 30 30 - N {j} {flag}\n" for o in at for j in range(2))
    print(f"rewards: {len(chests)} of {len(want)} chests, {len(shown)} shop slots, {len(quests)} quests' events, "
          f"{len(files)} files, {sum(map(len, files.values()))} bytes listed, AocMainField.pack {more:+d} bytes")
    if want - chests:
        print("not found:", ", ".join(sorted(want - chests)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
