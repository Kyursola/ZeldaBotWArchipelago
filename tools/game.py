"""The game's own files, from Savage Wind's `extracted` folder: the game's (romfs) and its add-on content's (aoc1), by the
path the game itself reads them at: "Pack/Bootup.pack", "aoc/0010/Pack/AocMainField.pack"."""
import glob
import os
import re
from functools import cached_property

import byml
import nin

AOC = "aoc/0010/"
TITLE, BOOT = "Pack/TitleBG.pack", "Pack/Bootup.pack"


class Unit:
    """One of the overworld's map units, as the game reads it (the add-on content's copy wins)"""
    def __init__(self, tile, kind, rel, raw):
        self.tile, self.kind, self.rel, self.raw = tile, kind, rel, raw  # (kind: Static, Dynamic; rel None: in TITLE only)
        self.changed = False
        self.held = {}  # the overlay's: what each chest it changed holds in the game, by its HashId

    @cached_property
    def map(self):
        return byml.read(self.raw)

    @property
    def objs(self):
        return self.map.get("Objs", [])


class Game:
    def __init__(self, ex):
        self.ex = os.path.abspath(ex)
        self.romfs, self.aoc = os.path.join(self.ex, "romfs"), os.path.join(self.ex, "aoc1")

    def original(self, rel):
        """where the game's own file is"""
        return os.path.join(self.aoc, rel[len(AOC):]) if rel.startswith(AOC) else os.path.join(self.romfs, rel)

    def has(self, rel):
        return os.path.exists(self.original(rel))

    def read(self, rel):
        with open(self.original(rel), "rb") as f:
            return f.read()

    def files(self, folder, ext):
        """the files of a folder, the add-on content's after the game's"""
        return [prefix + folder + "/" + os.path.basename(p) for prefix in ("", AOC)
                for p in sorted(glob.glob(os.path.join(self.original(prefix + folder), "*" + ext)))]

    @cached_property
    def langs(self):
        """the languages the game has: ["CNzh", "EUde", ...]"""
        found = (re.fullmatch(r"Bootup_([A-Z]{2}[a-z]{2})\.pack", f) for f in os.listdir(os.path.join(self.romfs, "Pack")))
        return sorted(m[1] for m in found if m)

    @cached_property
    def title(self):
        """the title pack: what the game keeps from the start (nothing here changes it)"""
        return nin.Sarc(Game.read(self, TITLE))

    @cached_property
    def units(self):
        out = []
        for tile in sorted(os.listdir(os.path.join(self.romfs, "Map", "MainField"))):
            for kind in ("Static", "Dynamic") if re.fullmatch(r"[A-J]-\d", tile) else ():
                rel = f"Map/MainField/{tile}/{tile}_{kind}.smubin"
                if Game.has(self, AOC + rel):
                    rel = AOC + rel
                if kind == "Static" and not Game.has(self, rel):
                    out.append(Unit(tile, kind, None, self.title[rel]))
                else:
                    out.append(Unit(tile, kind, rel, Game.read(self, rel)))
        return out
