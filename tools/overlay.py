"""The overlay folder while it is made, for every tool that puts something in it (build_overlay.py). A file is read as the
tools before left it: the overlay's copy, else the game's. What several of them change is opened once, kept here, and
written by save(): the archives, each language's messages, the actor table, the game data's flags, the list of events,
the sizes. The overworld's map units are real_rewards.py's to write: it has the last word on them."""
import copy
import os
import struct
import zlib
from functools import cached_property

import byml
import nin
import textures
from game import AOC, BOOT, Game

SIZES = "System/Resource/ResourceSizeTable.product.srsizetable"
ACTORS = "Actor/ActorInfo.product.sbyml"
EVENTS = "Event/EventInfo.product.sbyml"  # (in BOOT)


def crc(name):
    return zlib.crc32(name.encode())


def resource(rel):
    """a file's name in the size table: without its packing's "s" """
    head, ext = rel.rsplit(".", 1)
    head = "Aoc/0010/" + head[len(AOC):] if head.startswith(AOC) else head
    return f"{head}.{ext[1:] if ext.startswith('s') else ext}"


class Messages:
    """A language's messages: messages["ActorType/Item"] is that file, an nin.Msbt to read and to add to"""
    def __init__(self, lang, raw):
        self.lang, self.raw, self.key = lang, raw, f"Message/Msg_{lang}.product.ssarc"
        self.pack = nin.sarc(raw)
        self.packed = nin.yaz0(self.pack[self.key])
        self.files, self.open = nin.sarc(self.packed), {}

    def __getitem__(self, name):
        if name not in self.open:
            self.open[name] = nin.Msbt(self.files[name + ".msbt"])
        return self.open[name]

    def new(self, name):
        """an empty message file under that name"""
        self.open[name] = nin.Msbt(self.files["EventFlowMsg/Dummy.msbt"])
        return self.open[name]

    @cached_property
    def _actors(self):
        return [self[k[:-len(".msbt")]] for k in self.files if k.startswith("ActorType/")]

    def actor(self, name, what="Name"):
        """the game's word for an actor (what: Name, Desc), or None"""
        label = f"{name}_{what}"
        return next((m[label] for m in self._actors if label in m), None)

    def write(self):
        """(the language's pack, how big its messages are)"""
        for name, m in self.open.items():
            if m.changed:
                self.files[name + ".msbt"] = bytes(m)
        data = nin.sarc_write(self.files, self.packed)
        self.pack[self.key] = nin.yaz0_store(data, nin.yaz0_align(self.pack[self.key]))
        return nin.sarc_write(self.pack, self.raw), len(data)


class Actors:
    """The actor table: actors["Item_Ore_J"] is that actor's line"""
    def __init__(self, raw):
        data = nin.yaz0(raw)
        self.align, self.version, self.table = nin.yaz0_align(raw), byml.version(data), byml.read(data)
        self.lines = {a["name"]: a for a in self.table["Actors"]}

    def __contains__(self, name):
        return name in self.lines

    def __getitem__(self, name):
        return self.lines[name]

    def add(self, name, like, **values):
        """a new actor, with another's line but for these values (the ones that line has)"""
        assert name not in self.lines, name
        line = self.lines[name] = copy.deepcopy(self.lines[like])
        for k, v in {"name": name, **values}.items():
            if k in line:
                line[k] = type(line[k])(v)
        return line

    def write(self):
        lines = {crc(a["name"]): a for a in self.lines.values()}
        hashes = sorted(lines)
        self.table["Actors"] = [lines[h] for h in hashes]
        self.table["Hashes"] = [byml.U32(h) if h >> 31 else byml.S32(h) for h in hashes]
        return byml.write(self.table, self.version)


class Overlay(Game):
    def __init__(self, ex, out, log=print):
        super().__init__(ex)
        self.out, self.log = os.path.abspath(out), log
        self._packs, self._sizes, self._grown = {}, {}, {}
        self._flags = {"saved": [], "event": [], "spawn": []}
        self._numbers = {}
        self.events = {}  # new or changed lines of the list of events: {name: line}
        self.gifts = {}  # {event flow: the flag of the check its Archipelago Item stands for}

    # ---- files
    def path(self, rel):
        return os.path.join(self.out, rel)

    def has(self, rel):
        return os.path.exists(self.path(rel)) or super().has(rel)

    def read(self, rel):
        if not os.path.exists(self.path(rel)):
            return super().read(rel)
        with open(self.path(rel), "rb") as f:
            return f.read()

    def original_file(self, rel):
        """the game's own"""
        return super().read(rel)

    def made(self, folder, ext):
        """the game's files of a folder that have a copy in the overlay"""
        return [rel for rel in self.files(folder, ext) if os.path.exists(self.path(rel))]

    def write(self, rel, data, size=None, new=False):
        """size: how big the resource is unpacked, for the size table (new: one the game doesn't have)"""
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        with open(self.path(rel), "wb") as f:
            f.write(data)
        if size is not None:
            self.need(resource(rel), size, new)

    def write_text(self, rel, lines):
        self.write(rel, "".join(line + "\n" for line in lines).encode())

    def need(self, name, size, new=False):
        """the game must keep room for a resource of that size (new: one its size table doesn't have; otherwise what the
        table doesn't have the game sizes itself, from the file). For one that is little more than its file: see grew"""
        had, was_new = self._sizes.get(name, (0, False))
        self._sizes[name] = max(had, size + 0x1000), was_new or new

    def grew(self, name, more):
        """that resource is so much bigger than the game's own: as much more room as that, whatever the game makes of it
        in there, and no more (the map's are in memory together)"""
        self._grown[name] = more

    # ---- what several tools change
    def pack(self, rel):
        """an archive to change file by file, every other one kept where it is"""
        if rel not in self._packs:
            self._packs[rel] = nin.Sarc(self.read(rel))
        return self._packs[rel]

    @cached_property
    def boot(self):
        """{name: bytes} of Bootup.pack, laid out anew when it's written"""
        return nin.sarc(self.read(BOOT))

    @cached_property
    def actors(self):
        return Actors(self.read(ACTORS))

    @cached_property
    def hud(self):
        """the pictures of the game's menus and screen (textures.hud)"""
        return textures.hud(self.romfs)

    @cached_property
    def messages(self):
        """{language: Messages}"""
        return {lang: Messages(lang, self.read(f"Pack/Bootup_{lang}.pack")) for lang in self.langs}

    def flags(self, names, kind):
        """yes/no flags of the game data: saved; event (not saved, for events); spawn (not saved, and seen by the spawn
        events too)"""
        self._flags[kind] += names

    def numbers(self, names, saved):
        self._numbers.update(dict.fromkeys(names, saved))

    def known(self):
        """the game data added so far"""
        return {*self._numbers, *(f for names in self._flags.values() for f in names)}

    @cached_property
    def _hashes(self):
        return {o["HashId"] for u in self.units if u.rel for o in u.objs}

    def new_hash(self, seed):
        """a HashId no object of the overworld has"""
        h = crc(seed)
        while h in self._hashes or not h:
            h = h + 1 & 0xFFFFFFFF
        self._hashes.add(h)
        return byml.U32(h)

    # ---- written at the end
    def save(self):
        self._save_flags()
        if self.events:
            data = nin.yaz0(self.boot[EVENTS])
            table = byml.read(data) | self.events
            data = byml.write(table, byml.version(data))
            self.boot[EVENTS] = nin.yaz0_pack(data)
            self.need(resource(EVENTS), len(data))
        self.write(BOOT, nin.sarc_write(self.boot, self.original_file(BOOT)))
        for rel, pack in self._packs.items():
            self.write(rel, bytes(pack))
        for lang, m in self.messages.items():
            data, size = m.write()
            self.write(f"Pack/Bootup_{lang}.pack", data)
            self.need(resource(m.key), size)
        data = self.actors.write()
        self.write(ACTORS, nin.yaz0_store(data, self.actors.align), len(data))

    def _save_flags(self):
        def line(name, saved, **values):
            return {"DataName": name, "DeleteRev": byml.S32(-1), "HashValue": byml.S32(crc(name)), "InitValue": byml.S32(0),
                    "IsEventAssociated": False, "IsOneTrigger": False, "IsProgramReadable": True,
                    "IsProgramWritable": True, "IsSave": saved, "ResetType": byml.S32(0), **values}
        yes = {"MaxValue": True, "MinValue": False}
        number = {"MaxValue": byml.S32(999999), "MinValue": byml.S32(0)}
        packed = self.boot["GameData/gamedata.ssarc"]
        like = nin.yaz0(packed)
        files = nin.sarc(like)
        # (the first bool list is a revival one, the game's per-object flags: the events' go there. The spawn events'
        # checks read a flag only from a plain one, and the saved ones must not be in one the Blood Moon resets)
        plain = next(n for n in files if n.startswith("/bool_data"))
        lists = {next(n for n in files if "bool_data" in n): [line(f, False, **yes) for f in self._flags["event"]],
                 plain: [line(f, saved, **yes) for kind, saved in (("saved", True), ("spawn", False))
                         for f in self._flags[kind]],
                 next(n for n in files if n.startswith("/s32_data")):
                     [line(f, saved, **number) for f, saved in self._numbers.items()]}
        for name, lines in lists.items():
            table = byml.read(files[name])
            entries, = table.values()
            assert not {e["DataName"] for e in entries} & {e["DataName"] for e in lines}, "a flag the game has"
            entries += lines
            files[name] = byml.write(table, byml.version(files[name]))
        data = nin.sarc_write(files, like)
        self.boot["GameData/gamedata.ssarc"] = nin.yaz0_pack(data)
        self.need("GameData/gamedata.sarc", len(data))
        # the save's format lists the saved ones
        saved = [*self._flags["saved"], *(f for f, s in self._numbers.items() if s)]
        like = nin.yaz0(self.boot["GameData/savedataformat.ssarc"])
        files, last = nin.sarc(like), "/saveformat_5.bgsvdata"  # (game_data.sav's last part: 2712 of its 8192)
        table = byml.read(files[last])
        what, entries = table["file_list"][:2]
        entries += [{"DataName": f, "HashValue": byml.S32(crc(f))} for f in saved]
        assert what["file_name"] == "game_data.sav" and len(entries) <= 8192
        files[last] = byml.write(table, byml.version(files[last]))
        data = nin.sarc_write(files, like)
        self.boot["GameData/savedataformat.ssarc"] = nin.yaz0_pack(data)
        self.need("GameData/savedataformat.sarc", len(data))

    def save_sizes(self):
        """the size table, last: a resource bigger than it says and the game crashes as it loads it"""
        data = nin.yaz0(self.original_file(SIZES))
        magic, n, others = struct.unpack_from("<4sII", data, 0)
        assert magic == b"RSTB"
        words = struct.unpack_from(f"<{2 * n}I", data, 12)
        table = dict(zip(words[::2], words[1::2]))
        for name, (size, new) in self._sizes.items():
            h = crc(name)
            if h in table or new:
                table[h] = max(table.get(h, 0), size)
        for name, more in self._grown.items():
            if more > 0 and crc(name) in table:
                table[crc(name)] += more + 63 & ~31
        lines = b"".join(struct.pack("<II", *line) for line in sorted(table.items()))
        self.write(SIZES, nin.yaz0_pack(struct.pack("<4sII", magic, len(table), others) + lines + data[12 + 8 * n:]))
