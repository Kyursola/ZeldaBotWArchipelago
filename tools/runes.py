"""The runes each check takes, which no game file says: tools/runes.json, {a check's flag: its runes} - "bomb",
"magnesis + stasis" (both), "magnesis/cryonis" (either), "all" (nobody says: no guess that it takes none). tools/extract.py
puts them in the world's data, with what the game's own files do say (cracked walls, buried chests).

    python tools/runes.py <EIdras world data folder> <Map Genie map data .json>   # makes runes.json again, from:

- the EIdras world's logic.csv (github.com/EIdras/BOTW-Archipelago), by flag, where it has the check
- else the Map Genie marker of the same kind nearest to it: its how-to, read for a rune, a bomb, and a chest underwater or
  buried (Magnesis)
- for a Korok, Zelda Dungeon's how-tos too (runes_koroks.json)
Neither source is shipped: what comes from them is only these words.
"""
import csv
import json
import math
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
NOTES, KOROKS = HERE / "runes.json", HERE / "runes_koroks.json"
WORDS = {"bomb": "Progressive Remote Bomb", "magnesis": "Magnesis", "stasis": "Progressive Stasis", "cryonis": "Cryonis"}

# Map Genie's categories, by the kind of our checks they hold (chests are filed by what's in them), and how near (metres)
# a marker must be to be the check's
SHRINES = 6816
KINDS = {6836: "Korok", 6833: "Chest", 6834: "Chest", 6830: "Chest", 6831: "Chest", 6832: "Chest", 6868: "Chest"}
REACH = {"Korok": 25.0, "Chest": 12.0}
HOW_TO = {"magnesis": r"magnesis|magnet|buried|dig |underground|under the ground|underwater"
                      r"|bottom of the (lake|pond|river|water)|in the water",
          "cryonis": r"cryonis|ice (pillar|block)", "stasis": r"stasis", "bomb": r"\bbombs?\b(?! arrow)"}
NOT_HOW = re.compile(r"\*\*(Weapon Type|Attack Power|Durability|Other effect|Scales into|Armor|Defense|Set bonus|Upgrade)"
                     r"[\s\S]*$")  # (what the chest holds)


def read(notes):
    """a line's words: ({all of these}, {one of these})"""
    every, one = set(), set()
    for part in notes.split(" + ") if notes else ():
        if part == "all":
            every.update(WORDS)
        elif "/" in part:
            one.update(part.split("/"))
        else:
            every.add(part)
    return every, one


def write(every, one=()):
    order = list(WORDS).index
    return " + ".join((["all"] if len(every) == len(WORDS) else sorted(every, key=order)) +
                      (["/".join(sorted(one, key=order))] if one else []))


def known_runes():
    """(a check's flag, words to add) -> ({all of these items}, {one of these items})"""
    known = json.loads(NOTES.read_text(encoding="utf8"))

    def runes(flag, more=()):
        every, one = read(known.get(flag, ""))
        return {WORDS[w] for w in every | set(more)}, {WORDS[w] for w in one}
    return runes


def eidras(folder):
    """{flag: its runes}; theirs are written "a|b/c" (a, and one of b and c)"""
    flags = {l["name"]: l["gamedata_flag"] for l in json.loads((folder / "locations.json").read_text(encoding="utf8"))}
    word = lambda s: next(w for w in WORDS if w in s.lower())
    out = {}
    with open(folder / "logic.csv", encoding="utf8") as f:
        for row in csv.DictReader(f):
            said, every, one = (row["runes"] or "").strip(), set(), set()
            for part in said.split("|") if said not in ("", "none", "all") else ():
                if "/" in part:
                    one.update(map(word, part.split("/")))
                else:
                    every.add(word(part))
            if row["location"] in flags:
                out[flags[row["location"]]] = "all" if said == "all" else write(every, one)
    return out


def fit(points):
    """the a, b, c with value = a * u + b * v + c that suit [(u, v, value)] best (least squares)"""
    m = [[sum(p[i] * p[j] for p in points) for j in range(4)] for i in range(3)]
    for i in range(3):
        k = max(range(i, 3), key=lambda r: abs(m[r][i]))
        m[i], m[k] = m[k], m[i]
        for r in {0, 1, 2} - {i}:
            f = m[r][i] / m[i][i]
            m[r] = [a - f * b for a, b in zip(m[r], m[i])]
    return [m[i][3] / m[i][i] for i in range(3)]


def map_genie(path, shrines):
    """{kind: [(x, z, its runes)]} of its markers, put on the game's map by the shrines both have ({name: (x, z)})"""
    marks = json.loads(path.read_text(encoding="utf8"))["locations"]
    at = lambda m: (float(m["longitude"]), float(m["latitude"]), 1.0)
    both = [(at(m), shrines[m["title"]]) for m in marks if m["category_id"] == SHRINES and m["title"] in shrines]
    axes = [fit([(*here, pos[k]) for here, pos in both]) for k in (0, 1)]
    out = {kind: [] for kind in REACH}
    for m in marks:
        text, kind = m["description"] or "", KINDS.get(m["category_id"])
        if kind and "Master Mode Only" not in text and "Can't be opened" not in text:
            how = NOT_HOW.sub("", text)
            out[kind].append((*(sum(a * b for a, b in zip(axis, at(m))) for axis in axes),
                              write({w for w, said in HOW_TO.items() if re.search(said, how, re.I)})))
    return out


def main(folder, genie):
    from world import locations
    theirs, koroks = eidras(pathlib.Path(folder)), json.loads(KOROKS.read_text(encoding="utf8"))
    marks = map_genie(pathlib.Path(genie), {l["name"]: l["pos"] for l in locations.LOCATIONS if l["category"] == "Shrine"})
    out, count = {}, {"EIdras": 0, "Map Genie": 0, "nobody": 0}
    for l in locations.LOCATIONS:
        said, kind = theirs.get(l["flag"]), l["category"]
        if said is not None:
            count["EIdras"] += 1
        elif kind in REACH:
            x, z, said = min(marks[kind], key=lambda m: math.dist(m[:2], l["pos"]))
            near = math.dist((x, z), l["pos"]) <= REACH[kind]
            count["Map Genie" if near else "nobody"] += 1
            said = said if near else "all"
        every, one = read(said or "")
        said = write(every | read(koroks.get(l["flag"], ""))[0], one)
        if said:
            out[l["flag"]] = said
    NOTES.write_text(json.dumps(dict(sorted(out.items())), indent=0) + "\n", encoding="utf8", newline="\n")
    print(f"{len(out)} checks that take runes; who says: {count} -> {NOTES}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
