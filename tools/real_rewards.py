"""What isn't a check in a seed gives what the game put there, with its own name, picture and words. The other tools make
every chest and every Korok give the Archipelago Item, whatever the seed's options; this one, run after them, keeps the
real reward's name next to it in the same files and lists in <overlay>/ap_rewards.txt the few bytes that tell one from
the other. Savage Wind (runtime/ap_rewards.c) reads them as the real ones where the seed has no check.

    <overlay file> <its size>                             a line starting with "F "
    <place in it> <Archipelago byte> <real byte> <flag>   hex but the place; flag: the location's, its crc32

A file's bytes must be where the game reads them: the map units are stored (Yaz0 without compression), and the static
ones, packed compressed in AocMainField.pack, keep those few bytes as they are (yaz0_keep).

Not here: the small things with an item of their own in every seed (Hestu's maracas, the Travel Medallion), what quests,
minigames and Hestu give.

    botw_ap/.venv/Scripts/python -I tools/real_rewards.py "<Savage Wind>/extracted" <overlay folder>
"""
import json
import os
import re
import struct
import sys
import zlib

import oead

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import byml  # noqa: E402
import nin  # noqa: E402
from ap_item import NAME, put  # noqa: E402
from give_trigger import rstb_update  # noqa: E402
from shops import field_units  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LOCATIONS = json.load(open(os.path.join(HERE, "..", "worlds", "botw", "data", "locations.json"), encoding="utf8"))
# the chests that can be given back, by their flag: what makes two of them checks or not together
CHESTS = {l["flag"]: (l["category"], l["dlc"], l.get("master_mode"), "small_key" in l) for l in LOCATIONS
          if "vanilla" in l or "small_key" in l}
KOROK = next(l["hash"] for l in LOCATIONS if l["category"] == "Korok")  # (all 900 are checks or none is)
KOROK_FLOW = "EventFlow/Demo017_0.bfevfl"
RSTB = "System/Resource/ResourceSizeTable.product.srsizetable"


def unyaz(raw):
    return bytes(oead.yaz0.decompress(raw)) if raw[:4] == b"Yaz0" else bytes(raw)


def slots(data):
    """where each object of a map unit (BYML) has its DropActor: [place or None], in the objects' order"""
    u32 = lambda o: struct.unpack_from("<I", data, o)[0]
    keys_off = u32(4)
    keys = [data[keys_off + u32(keys_off + 4 + 4 * k):data.index(b"\0", keys_off + u32(keys_off + 4 + 4 * k))]
            for k in range(u32(keys_off) >> 8)]

    def find(off, key):
        for k in range(u32(off) >> 8):
            if keys[u32(off + 4 + 8 * k) & 0xFFFFFF] == key:
                return off + 8 + 8 * k
        return None

    objs = u32(find(u32(12), b"Objs"))
    n = u32(objs) >> 8
    out = []
    for k in range(n):
        params = find(u32(objs + 4 + ((n + 3) & ~3) + 4 * k), b"!Parameters")
        out.append(find(u32(params), b"DropActor") if params and data[params - 1] == 0xC1 else None)
    return out


def unit(now, game, prefix, done):
    """A map unit of the overlay (unpacked), its chests' real contents read from the game's own: (the unit with both
    names, [(place, Archipelago Item's 4 bytes, the real 4 bytes, flag)]), or (None, []) with no chest to give back"""
    m = byml.read(now)
    real = {o["HashId"]: (o.get("!Parameters") or {}).get("DropActor") for o in byml.read(game).get("Objs", [])}
    back = {}  # object's index -> flag
    for i, o in enumerate(m.get("Objs", [])):
        flag = f"{prefix}_{o.get('UnitConfigName')}_{o['HashId']}"
        p = o.get("!Parameters")
        if flag in CHESTS and p["DropActor"] == NAME and real.get(o["HashId"]):
            p["DropActor"] = real[o["HashId"]]
            back[i] = flag
            done.add(flag)
    if not back:
        return None, []
    version = struct.unpack_from("<H", now, 2)[0]
    new = bytearray(byml.write(m, version, more=(NAME,)))  # (written with the real ones: same objects stay shared)
    table = struct.unpack_from("<I", new, 8)[0]
    ap = next(k for k in range(struct.unpack_from("<I", new, table)[0] >> 8)
              if new.startswith(NAME.encode() + b"\0", table + struct.unpack_from("<I", new, table + 4 + 4 * k)[0]))
    at, swaps = slots(bytes(new)), {}
    for i, flag in back.items():
        if at[i] in swaps:  # (two chests alike share their parameters: both checks, or neither)
            assert CHESTS[swaps[at[i]][2]] == CHESTS[flag], f"{flag}: shares its contents with another kind of chest"
            continue
        swaps[at[i]] = (struct.pack("<I", ap), bytes(new[at[i]:at[i] + 4]), flag)
    for o, (a, _, _) in swaps.items():
        new[o:o + 4] = a
    assert byml.read(bytes(new)) == byml.read(now), "the unit changed"
    return bytes(new), [(o, a, r, flag) for o, (a, r, flag) in sorted(swaps.items())]


def stored(at):
    """where byte `at` of the unpacked data is in a Yaz0 file without compression (nin.yaz0_store)"""
    return 16 + at // 8 * 9 + 1 + at % 8


def yaz0_keep(data, align, keep):
    """Yaz0 with the bytes at `keep` written as themselves and copied by nothing else in it, so each can be changed in
    the packed file: (packed, {place: place in the packed file}). Every other piece as oead packs it."""
    raw = bytes(oead.yaz0.compress(data, data_alignment=align))
    held = bytearray(len(data) + 1)
    for k in keep:
        held[k] = 1
    ops, i, at = [], 16, 0  # (place, length 0: itself, or the copy's bytes)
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


def main(ex, out):
    romfs, aoc = os.path.join(ex, "romfs"), os.path.join(ex, "aoc1")
    rd = lambda p: open(p, "rb").read()
    files, grown, chests = {}, {}, set()  # files: rel -> [(place, ap byte, real byte, flag's crc32)]
    real_size = os.path.getsize

    def keep(rel, swaps, where):
        rows = files.setdefault(rel, [])
        for o, a, r, flag in swaps:
            rows.extend((where(o + k), a[k], r[k], zlib.crc32(flag.encode())) for k in range(4) if a[k] != r[k])

    def size_name(rel):
        rel = ("Aoc/0010/" + rel[len("aoc/0010/"):]) if rel.startswith("aoc/0010/") else rel
        return rel.replace(".smubin", ".mubin")

    # the overworld: the loose units, and the static ones again in AocMainField.pack (the copy the game reads)
    statics = {}
    for _, kind, rel, raw in field_units(ex):
        p = rel and os.path.join(out, rel)
        if not p or not os.path.exists(p):
            continue
        mine = rd(p)
        now = unyaz(mine)
        new, swaps = unit(now, unyaz(raw), "MainField", chests)
        if new is None:
            continue
        assert mine[:4] == b"Yaz0", rel
        align = struct.unpack_from(">I", mine, 8)[0]
        put(out, rel, nin.yaz0_store(new, align))
        keep(rel, swaps, stored)
        grown[size_name(rel)] = len(new) - len(now)
        if kind == "Static":
            statics[rel[len("aoc/0010/"):]] = (new, align, swaps)
    rel = "aoc/0010/Pack/AocMainField.pack"
    pack = oead.Sarc(rd(os.path.join(out, rel)))
    w, where = oead.SarcWriter.from_sarc(pack), {}
    for name, (new, align, swaps) in statics.items():
        assert unyaz(bytes(pack.get_file(name).data))[:2] == b"YB", name
        w.files[name], where[name] = yaz0_keep(new, align, [o + k for o, *_ in swaps for k in range(4)])
    data = bytes(w.write()[1])
    put(out, rel, data)
    base, ranges = struct.unpack_from("<I", data, 0x0C)[0], nin._sarc_ranges(data)
    for name, (_, _, swaps) in statics.items():
        keep(rel, swaps, lambda o, n=name: base + ranges[n][0] + where[n][o])
    grown[size_name(rel)] = len(data) - real_size(os.path.join(aoc, "Pack", "AocMainField.pack"))
    # the shrines and the Divine Beasts: units stored inside a pack that isn't compressed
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
                new, swaps = unit(now, unyaz(game[k]),
                                  "CDungeon" if nm.startswith("Dungeon") else "MainFieldDungeon", chests)
                if new is None:
                    continue
                assert v[:4] == b"Yaz0", k
                data = nin.sarc_replace_inplace(data, k, nin.yaz0_store(new, struct.unpack_from(">I", v, 8)[0]))
                todo[k] = swaps
                grown[size_name(pre + k)] = len(new) - len(now)
            if todo:
                put(out, rel, data)
                base, ranges = struct.unpack_from("<I", data, 0x0C)[0], nin._sarc_ranges(data)
                for k, swaps in todo.items():
                    keep(rel, swaps, lambda o, k=k: base + ranges[k][0] + stored(o))
                grown[size_name(rel)] = len(data) - real_size(p)
            break
    missing = set(CHESTS) - chests
    # the Korok's gift: the event's words for its seed, changed in place by strip_rewards.py
    rel = "Pack/TitleBG.pack"
    data, theirs = rd(os.path.join(out, rel)), rd(os.path.join(romfs, rel))
    mine, game = nin.sarc(data)[KOROK_FLOW], nin.sarc(theirs)[KOROK_FLOW]
    assert len(mine) == len(game) and NAME.encode() in mine and NAME.encode() not in game, KOROK_FLOW
    at = struct.unpack_from("<I", data, 0x0C)[0] + nin._sarc_ranges(data)[KOROK_FLOW][0]
    files[rel] = [(at + k, mine[k], game[k], KOROK) for k in range(len(mine)) if mine[k] != game[k]]
    # the size table: what each one takes more than before
    sizes = rd(os.path.join(out, RSTB))  # (ap_item.py and the tools after it wrote one)
    table = unyaz(sizes)
    size = {struct.unpack_from("<I", table, 12 + 8 * k)[0]: struct.unpack_from("<I", table, 16 + 8 * k)[0]
            for k in range(struct.unpack_from("<I", table, 4)[0])}
    need = {n: size[zlib.crc32(n.encode())] + (g + 63 & ~31) for n, g in grown.items()
            if g > 0 and zlib.crc32(n.encode()) in size}
    put(out, RSTB, rstb_update(sizes, need))
    with open(os.path.join(out, "ap_rewards.txt"), "w", encoding="ascii", newline="\n") as f:
        for rel, rows in files.items():
            f.write(f"F {rel} {os.path.getsize(os.path.join(out, rel))}\n")
            f.writelines(f"{o} {a:02x} {r:02x} {h:08x}\n" for o, a, r, h in sorted(rows))
    print(f"real rewards: {len(chests)} of {len(CHESTS)} chests and the Koroks' seeds, {len(files)} files, "
          f"{len(need)} sizes grown")
    if missing:
        print("not found:", ", ".join(sorted(missing)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
