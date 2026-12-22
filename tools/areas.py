"""The game's own maps of Hyrule's areas (Ecosystem in Bootup.pack): which Sheikah Tower's map a place is on - the regions
that region lock opens one by one; Savage Wind reads the same grid (runtime/ap_region.c) - and what climate it has.

    python tools/areas.py "<Savage Wind folder>/extracted"   # the regions, and from which one Link can go into which
"""
import struct
import sys

import byml
import nin
from game import BOOT, Game

BURNING = {"EldinClimateLv1", "EldinClimateLv2"}  # (Death Mountain: Link burns there without fire protection)
# Regions that touch, but where Link can't go from the first into the second without a step in a third one. Tried on the
# game's own relief (Terrain/A/MainField): walking, 30 m of climbing between two places to stand on (a single stamina
# wheel), 80 m of swimming, and any way down.
NO_WAY = {("Woodland", "Akkala"), ("Akkala", "Woodland"),      # (8 m, at the northern edge of the world)
          ("Central", "Wasteland"), ("Wasteland", "Central"),  # (the bogs at the bottom of the canyon by the plateau)
          ("Central", "Gerudo"), ("Gerudo", "Central"),        # (the same bogs, under the highlands' cliffs)
          ("Tabantha", "Gerudo"), ("Gerudo", "Tabantha"),      # (cliffs)
          ("Ridgeland", "Hebra")}                              # (cliffs: down them only)


class Areas:
    """A map of areas: a header (0x00112233, its rows, how many metres each is deep, 0), where each row starts (u32, in
    u16 units after that table), then the rows, from the north (z = -4000): runs of (area, metres), from the west
    (x = -5000)"""
    def __init__(self, packed):
        d = nin.yaz0(packed)
        magic, count, self.step, _ = struct.unpack_from("<4I", d)
        assert magic == 0x00112233, "not a map of areas"
        base = 16 + 4 * count
        starts = [base + 2 * at for at in struct.unpack_from(f"<{count}I", d, 16)] + [len(d)]
        self.rows = []  # each: [(x where it starts, x where it ends, area)]
        for start, end in zip(starts, starts[1:]):
            x, row = -5000, []
            for at in range(start, end - 3, 4):
                area, wide = struct.unpack_from("<HH", d, at)
                row.append((x, x + wide, area))
                x += wide
            self.rows.append(row)

    def row(self, z):
        return self.rows[min(max(int((z + 4000) // self.step), 0), len(self.rows) - 1)]

    def at(self, x, z):
        row = self.row(z)
        return next((area for _, end, area in row if x < end), row[-1][2])

    def borders(self):
        """{area: the areas next to it}"""
        out = {area: set() for row in self.rows for _, _, area in row}
        touch = [(a[2], b[2]) for row in self.rows for a, b in zip(row, row[1:])]
        touch += [(a[2], b[2]) for up, down in zip(self.rows, self.rows[1:]) for a in up for b in down
                  if a[0] < b[1] and b[0] < a[1]]
        for a, b in touch:
            if a != b:
                out[a].add(b)
                out[b].add(a)
        return out


def ways(regions, names):
    """for each region, those Link can go into from it"""
    near = regions.borders()
    return [[j for j in sorted(near[i]) if (names[i], names[j]) not in NO_WAY] for i in sorted(near)]


def boot(game):
    return nin.sarc(game.read(BOOT))


def regions(files):
    """the towers' (files: Bootup.pack's): region n is the area of tower MapTower_<n + 1>"""
    return Areas(files["Ecosystem/MapTower.sbeco"])


class Climate:
    def __init__(self, files):
        self.areas = Areas(files["Ecosystem/FieldMapArea.sbeco"])
        self.of = {a["AreaNumber"]: a.get("Climate") for a in byml.read(files["Ecosystem/AreaData.sbyml"])}

    def burning(self, x, z):
        return self.of.get(self.areas.at(x, z)) in BURNING


if __name__ == "__main__":
    from world import items
    names = items.REGION_NAMES
    for name, near in zip(names, ways(regions(boot(Game(sys.argv[1]))), names)):
        print(f"{name:14} -> {', '.join(names[n] for n in near)}")
