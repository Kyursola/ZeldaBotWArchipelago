"""The world's data, from your own game files: worlds/botw/data/locations.json, every check there is (worlds/botw/
locations.py says what a line holds), and regions.json, the towers' regions.

    python tools/extract.py "<Savage Wind folder>/extracted"

A check is one of the flags the game saves: on, the thing is done. Its id comes from the flag, so a check can be renamed
or moved here, never lost. The runes each one takes aren't in any game file: tools/runes.json (tools/runes.py). Run after
it: tools/map_points.py (the game's own tracker).
"""
import json
import math
import re
import sys
from collections import Counter, defaultdict
from functools import cache

import areas
import byml
import nin
from game import AOC, Game
from overlay import ACTORS, Actors, Messages, crc
from runes import known_runes
from shops import shop_slots
from world import DATA, items

BALLAD = {"dlc": True, "ballad": True}  # what the Champions' Ballad opens, once the four Divine Beasts are freed
BEASTS = {"RemainsWater": "Vah Ruta", "RemainsWind": "Vah Medoh", "RemainsFire": "Vah Rudania",
          "RemainsElectric": "Vah Naboris"}
PLATEAU = items.REGION_NAMES.index("Great Plateau")

# overworld chests nobody can open: Hateno Village's in front of the inn (Purple Rupee) and Rassla Lake's (Royal Shield)
# fall through the ground as they appear, Aris Beach's in the sea (Opal) is stuck in it, Magnesis can't lift it
UNREACHABLE = {"MainField_TBox_Field_Stone_753815850", "MainField_TBox_Field_Iron_2279135900",
               "MainField_TBox_Field_Iron_2675135236"}
# chests that hold an item of every seed: nothing to give back when they aren't checks
OWN_ITEMS = {"KeySmall", "Obj_Maracas", "Obj_WarpDLC"}
CRACK = 4.0  # (metres from a cracked wall: the check is behind it, not just near one)
GERUDO_TOWN = 90.0  # (metres from its map marker: inside the walls, where only the Gerudo Set gets Link in)

NOT_QUESTS = {"GanonQuest", "bf2_collabo"}  # the goal itself; an event that can't be started any more
# minigames have no name in the quest log: what the game calls the place, or who runs it
MINIGAMES = {"MiniGame_ParasailArchery": "Flight Range", "MiniGame_HillTower_BirdMan": "Bird-Man Research Study",
             "MiniGame_Bowling": "Snowball Bowling", "MiniGame_HorsebackArchery": "Mounted Archery Camp",
             "MiniGame_SmashGolf": "Tabantha Bridge Golf", "ShieldofKolog_mini": "Damia's Korok Challenge",
             "SunazarashiRace_mini": "Sand-Seal Rally", "GoronCamp_mini": "Gut Check Rock",
             "MiniGame_TimeLimitHunting": "Dantz's Hunting Challenge", "MiniGame_ShieldSurfing": "Shield Surfing",
             "MiniGame_KitakkareBF": "Aya's Challenge", "MiniGame_HorseRace": "Highland Stable Horse Race",
             "Gerudo_CarryIce_mini": "Ice Delivery", "MiniGame_ParasailRide": "Mimo's Paraglider Course",
             "MiniGame_GambleTreasureBox": "Treasure Chest Gamble", "MiniGame_Crosscountry": "Footrace",
             "MiniGame100enemy": "Trial of the Sword - All Trials"}
NOBODY = "???"  # (who gives a quest that starts as Link gets there: a voice)
LESSON = "TutorialDungeon"  # the four moves a shrine teaches: a quest that nobody gives and no log names
ON_PLATEAU = {"FirstTower_Finish", "FindDungeon_Finish"}  # (the quests done there)
EVERYWHERE = {"Captured Memories", "Captured Memory 14",  # (every memory first)
              "A Gift from the Monks", "EX The Champions' Ballad"}
# the album's photos -> about where each is remembered (the RememberTag nearest). None for 012: it has no scene
MEMORIES = {0: (-254, -98), 1: (-681, 1224), 2: (-3501, -421), 3: (-3193, 2536), 4: (1417, -1538), 5: (-1091, -1302),
            6: (-1612, 688), 7: (173, 1935), 8: (-364, -996), 9: (3744, -2656), 10: (3143, 1148), 11: (701, 434),
            13: (1984, 1913)}
# Hestu's trades: what each costs in Korok Seeds (his event flow, Npc_OldKorok)
HESTU = {"Weapon": [1, 2, 3, 5, 8, 12, 17, 25, 35, 45, 55], "Bow": [1, 2, 3, 5, 8, 12, 17, 25],
         "Shield": [1, 2, 3, 4, 5, 10, 10, 10, 10, 10, 15, 15, 15, 15, 15, 20]}
NO_PHOTO = {"Enemy_Ganon", "Enemy_GanonBeast"}  # (the goal's fight)
# (the Champions' Ballad's: Molduking and the Igneo Talus Titan come with its EX quests)
DLC_ACTORS = {"Enemy_Golem_Fire_R", "Enemy_SandwormR", "Priest_Boss_Normal", "Weapon_Sword_502"}
BOSSES = {"Enemy_Giant": "Hinox", "Enemy_Golem": "Talus", "Enemy_Sandworm": "Molduga"}
# shop sanity's kinds (worlds/botw/options.py ShopTypes): a settlement's shops; the rest are merchants on the roads, at
# ruins and bridges, who come and go
TOWNS = {"Kakariko Village", "Hateno Village", "Goron City", "Gerudo Town", "Kara Kara Bazaar", "Rito Village",
         "Zora's Domain", "Lurelin Village", "Tarrey Town", "Korok Forest"}
SHOPKEEPERS = {"Npc_TripMaster": "Beedle", "TwnObj_AncientOven": "Ancient Oven"}  # (by how their actor's name starts)
PINNED = {"Memory", "Hestu", "Main Quest", "Shrine Quest", "Side Quest", "Minigame"}  # (shown at the place they are near)


def check(name, category, flag, pos=None, **more):
    return {"name": name.strip(), "category": category, "flag": flag, "pos": pos, **more}


def numbered(rows):
    """[(where, check)]: checks of one name told apart, "... #1" the westernmost"""
    same = defaultdict(list)
    for where, c in rows:
        same[c["name"]].append((where, c))
    for name, group in same.items():
        for n, (_, c) in enumerate(sorted(group, key=lambda g: g[0]), 1):
            yield {**c, "name": f"{name} #{n}"} if len(group) > 1 else c


def nearest(points, x, z):
    return min(points, key=lambda p: (p[0] - x) ** 2 + (p[1] - z) ** 2)


def params(o):
    return o.get("!Parameters") or {}


def flat(o):
    """where a map's object is, seen from above"""
    return o["Translate"][0], o["Translate"][2]


class Hyrule(Game):
    """the game's files, and what the parts below look up in them"""
    def __init__(self, ex):
        super().__init__(ex)
        files = areas.boot(self)
        self.flags = {e["DataName"] for data in nin.sarc(files["GameData/gamedata.ssarc"]).values()
                      for entries in byml.read(data).values() for e in entries}
        self.regions, self.climate = areas.regions(files), areas.Climate(files)
        self.msg = Messages("USen", self.read("Pack/Bootup_USen.pack"))
        self.actors = Actors(self.read(ACTORS))
        self.quests = [q for q in byml.read(self.title["Quest/QuestProduct.sbquestpack"]) if q["Name"] not in NOT_QUESTS]
        self.field = byml.read(self.read(AOC + "Map/MainField/Static.smubin"))
        self.markers = [m for m in self.field["LocationMarker"] + self.field["LocationPointer"] if m.get("MessageID")]
        self.at = {}  # a place, by its label: (x, z)
        for m in self.markers:
            self.at.setdefault(m["MessageID"], (m["Translate"]["X"], m["Translate"]["Z"]))
        self.named = [(m["Translate"]["X"], m["Translate"]["Z"], self.place(m["MessageID"])) for m in self.markers
                      if not m["MessageID"].startswith("Dungeon") and self.place(m["MessageID"])]
        self.who = defaultdict(list)  # where each kind of object of the overworld is
        for u in self.units:
            for o in u.objs:
                self.who[o["UnitConfigName"]].append(flat(o))
        self.edge = self._plateau_edge()

    def place(self, label):
        """the game's name for a place, or None"""
        files = (self.msg[f"StaticMsg/{name}"] for name in ("LocationMarker", "Dungeon"))
        return next((msbt[label] for msbt in files if label in msbt), None)

    def called(self, actor):
        """the game's name for an actor, or for the one it is a double of (Kass, met here and there), or None"""
        same = self.actors[actor].get("systemSameGroupActorName") if actor in self.actors else None
        return self.msg.actor(actor) or same and self.msg.actor(same)

    def named_at(self, name):
        return next((x, z) for x, z, n in self.named if n == name)

    def near(self, x, z):
        """the named place nearest to there"""
        return nearest(self.named, x, z)[2]

    def held(self, chest):
        """{"vanilla": what a chest holds in the game, as worlds/botw/items.py's actions}: what Link gets when that kind of
        chest isn't a check"""
        name = params(chest).get("DropActor")
        if not name or name in OWN_ITEMS:
            return {}
        line = self.actors[name] if name in self.actors else {}
        if line.get("rupeeRupeeValue"):
            return {"vanilla": [f"!add CurrentRupee {line['rupeeRupeeValue']}"]}
        if line.get("arrowArrowNum") and line.get("systemSameGroupActorName"):  # (a bundle: its arrows)
            return {"vanilla": [f"{line['systemSameGroupActorName']} {line['arrowArrowNum']}"]}
        return {"vanilla": [f"{name} 1"]}

    def inside(self, pack):
        """[(a map of that pack, its objects)]"""
        return [(rel, byml.read(data).get("Objs", [])) for rel, data in nin.sarc(self.read(pack)).items()
                if rel.endswith(".smubin")]

    @cache
    def in_base(self, tile):
        """the objects a map unit has without the add-on content"""
        rels = [f"Map/MainField/{tile}/{tile}_{kind}.smubin" for kind in ("Static", "Dynamic")]
        return {o["HashId"] for rel in rels
                for o in byml.read(self.title[rel] if rel in self.title else self.read(rel)).get("Objs", [])}

    def _plateau_edge(self):
        """The Great Plateau's outline: the areas at the foot of its cliffs that send Link back, which the game deletes once
        he has the paraglider (their centres, in order around it)"""
        out = []
        for u in self.units:
            by = {o["HashId"]: o for o in u.objs} if u.tile in ("D-6", "D-7", "E-6", "E-7") and u.kind == "Static" else {}
            for o in by.values():
                for l in o.get("LinksToObj", []) if params(o).get("SaveFlag") == "IsGet_PlayerStole2" else ():
                    area = by.get(l["DestUnitHashId"], {})
                    if l["DefinitionName"] == "Delete" and area.get("UnitConfigName") == "Area":
                        out.append((*flat(area), area["Translate"][1]))
        x, z = (sum(p[k] for p in out) / len(out) for k in (0, 1))
        return sorted(out, key=lambda p: math.atan2(p[1] - z, p[0] - x))

    def on_plateau(self, x, z, y=None):
        """inside that outline and (where its height is known) well above the foot of the cliff nearest to it: a spot below
        them never counts as up there (the other way round only asks for the paraglider too soon)"""
        within = False
        for (x1, z1, _), (x2, z2, _) in zip(self.edge, self.edge[1:] + self.edge[:1]):
            if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1):
                within = not within
        return within and (y is None or y > nearest(self.edge, x, z)[2] + 25)


# ---- the checks, kind by kind
def shrines(h):
    """(120-135: the Champions' Ballad's)"""
    for n in range(136):
        d = f"Dungeon{n:03d}"
        if h.place(d):
            yield check(h.place(d), "Shrine", f"Clear_{d}", h.at[d], dungeon=d, plateau=h.on_plateau(*h.at[d]),
                        **BALLAD if n >= 120 else {})


def towers(h):
    for m in h.markers:
        tower = re.fullmatch(r"Tower(\d\d)", m["MessageID"])
        if tower:
            pos = h.at[m["MessageID"]]
            yield check(f"{h.place(m['MessageID'])} Activated", "Tower", f"MapTower_{tower[1]}", pos,
                        plateau=h.on_plateau(*pos))


def behind_cracks(h):
    """whether a place is behind a wall that a bomb opens"""
    cracks = [o["Translate"] for u in h.units for o in u.objs if o["UnitConfigName"] == "WallCrack"]
    return lambda place: min(math.dist(place, c) for c in cracks) <= CRACK


def koroks(h, cracked):
    rows = []
    for k in h.field["KorokLocation"]:
        x, y, z = (k["Translate"][a] for a in "XYZ")
        rows.append(((x, z), check(f"Korok Seed - {h.near(x, z)}", "Korok", k["Flag"], (x, z),
                                   plateau=h.on_plateau(x, z, y), needs=["bomb"] if cracked((x, y, z)) else [])))
    return numbered(rows)


def chests(h, cracked):
    """The overworld's. What only the add-on content's version of a map unit has is DLC: the EX armor, the ancient horse
    gear, the Travel Medallion"""
    rows = []
    for u in h.units:
        for o in u.objs:
            flag, p, (x, y, z) = f"MainField_{o['UnitConfigName']}_{o['HashId']}", params(o), o["Translate"]
            if not o["UnitConfigName"].startswith("TBox_") or flag in UNREACHABLE:
                continue
            # (only in Master Mode; only during the One-Hit Obliterator's trial, a quest of the Champions' Ballad)
            kind = {"master_mode": True} if p.get("IsHardModeActor") else BALLAD if p.get("IsIchigekiActor") else \
                {"dlc": True} if o["HashId"] not in h.in_base(u.tile) else {}
            needs = ["bomb"] * cracked((x, y, z)) + ["magnesis"] * bool(p.get("IsInGround"))  # (buried: it pulls it out)
            rows.append(((x, z), check(f"Chest - {h.near(x, z)}", "Chest", flag, (x, z), plateau=h.on_plateau(x, z, y),
                                       needs=needs, **kind, **h.held(o))))
    return numbered(rows)


def inside_shrine(h, shrine):
    """(its chests, its terminal if it gave a rune, whether it is the one that teaches)"""
    pack = f"Pack/{shrine['dungeon']}.pack"
    here = {k: shrine[k] for k in ("pos", "plateau")}
    rows, terminals, teaches = [], [], False
    for rel, objs in h.inside(pack if h.has(pack) else AOC + pack):
        for o in objs if "/CDungeon/" in rel else ():
            unit, flag = o["UnitConfigName"], f"CDungeon_{o['UnitConfigName']}_{o['HashId']}"
            if unit.startswith("TBox_"):
                more = {"master_mode": params(o).get("IsHardModeActor")}
                if params(o).get("DropActor") == "KeySmall":  # (the key of the shrine's one locked door)
                    door, = [q["HashId"] for q in objs if q["UnitConfigName"] == "ShutterKey"]
                    more["small_key"] = {"key": f"{shrine['dungeon']}_SmallKey00", "door": f"CDungeon_ShutterKey_{door}"}
                rows.append((flat(o), check(f"{shrine['name']} Chest", "Shrine Chest", flag, **here, **more, **h.held(o),
                                            **BALLAD if "ballad" in shrine else {})))
            elif unit == "DgnObj_DownloadTerminal_A_01":
                terminals.append(check(f"{shrine['name']} Terminal", "Rune Terminal", flag, **here,
                                       dungeon=shrine["dungeon"]))
            teaches |= unit == "Npc_" + LESSON
    return [*numbered(rows)], terminals, teaches


def rune_upgrades(h):
    """Purah's: how many were bought, a number the game keeps"""
    for n in (1, 2, 3):
        yield check(f"Hateno Ancient Tech Lab - Rune Upgrade {n}", "Rune Upgrade", "Hateno_SheikPad_Lv2_Total",
                    h.named_at("Hateno Ancient Tech Lab"), min=n, id=f"Hateno_SheikPad_Lv2_Total>={n}")


def beasts(h):
    """the Divine Beasts and their chests, where each one waits (its Heart Container is no check: that sets no flag)"""
    # (two markers each: this one, and where it sits once freed)
    waits = {m.get("WarpDestMapName"): (m["Translate"]["X"], m["Translate"]["Z"]) for m in h.field["LocationMarker"]}
    for key, beast in BEASTS.items():
        here = {"pos": waits[f"MainFieldDungeon/{key}"], "spot": beast}
        yield check(f"{beast} Cleared", "Divine Beast", f"Clear_{key}", **here)
        objs = [o for _, objs in h.inside(f"Pack/{key}.pack") for o in objs if o["UnitConfigName"].startswith("TBox_")]
        yield from numbered([(flat(o), check(
            f"{beast} Chest", "Divine Beast Chest", f"MainFieldDungeon_{o['UnitConfigName']}_{o['HashId']}", **here,
            master_mode=params(o).get("IsHardModeActor"), **h.held(o))) for o in objs])


def memories(h):
    """A memory is done when its scene has played. Its photo's flag isn't that (Purah puts the first twelve in the album at
    once, and 008 is there from the start) but it still gives the check its id"""
    for n, about in MEMORIES.items():
        pos = nearest(h.who["RememberTag"], *about)
        assert math.dist(pos, about) < 30, n
        yield check(f"Captured Memory {n + 1}", "Memory", f"IsPlayed_Demo{126 + min(n, 12)}_0", pos, min=1,
                    id=f"IsGet_MemoryPhoto_{n:03d}")


def marked(q):
    """the places a quest's steps show on the map, in order"""
    spots = [a.get("Location") or a for s in q["Steps"] for k in ("IndicatorActors", "IndicatorLocations")
             for a in s.get(k) or []]
    return [(p["X"], p["Z"]) for p in spots]


def quest_place(h, q):
    """where whoever gives a quest stands, if there's one of them; else its place on the map, who is in its first steps,
    the first place it sends Link to"""
    giver = h.who.get(q.get("Orderer"), [])
    if len(giver) == 1:
        return giver[0]
    if q.get("Location") in h.at:
        return h.at[q["Location"]]
    first = [h.who[a["Name"]][0] for s in q["Steps"][:2] for a in s.get("Actors") or [] if h.who.get(a["Name"])]
    return [*first, *giver, *marked(q)][0]


def quests(h, teacher):
    """the quests and the minigames: the flag of the last step, done"""
    titles = {label[3:-5]: text for name in h.msg.files if name.startswith("QuestMsg/QL_")
              for label, text in h.msg[name.removesuffix(".msbt")].items() if label.endswith("_Name")}
    titles[LESSON] = h.place(teacher["dungeon"] + "_sub")
    names = {n: (titles.get(n) or MINIGAMES.get(n, n)).strip() for n in (q["Name"] for q in h.quests)}
    done = {q["Steps"][-1]["NextFlag"]: names[q["Name"]] for q in h.quests}
    places = {"Seek Out Impa": h.who["Npc_Kakariko001"][0],  # (given on the plateau, done at Impa's)
              "A Gift from the Monks": h.named_at("Forgotten Temple")}  # (no one gives it: the last shrine does)
    for q in h.quests:
        n, name, flag = q["Name"], names[q["Name"]], q["Steps"][-1]["NextFlag"]
        kind = "Minigame" if n.startswith("MiniGame") or n.endswith("_mini") else \
            {"Main": "Main Quest", "Sub": "Shrine Quest", "Mini": "Side Quest"}[q["Type"]]
        if n == LESSON:
            yield check(name, kind, flag, teacher["pos"], spot=teacher["name"])
            continue
        pos = places.get(name) or quest_place(h, q)
        more = {} if name in places else {"spot": h.place(q.get("Location"))}  # (the place its line in the log gives)
        giver = h.called(q.get("Orderer"))
        more["giver"] = None if giver == NOBODY else giver
        if n.startswith("BalladOf"):
            more |= BALLAD
        elif q.get("AocVersion"):  # (the Trial of the Sword, the EX rumors and treasures)
            more["dlc"] = True
        if name not in EVERYWHERE:  # (region lock: where else it sends Link)
            more["also"] = sorted({h.regions.at(*p) for p in marked(q)} - {h.regions.at(*pos), PLATEAU})
        yield check(name, kind, flag, pos, plateau=flag in ON_PLATEAU, after=done.get(q.get("QuestDependencyFlag")),
                    **more)


def sword_trials(h):
    """the Trial of the Sword (DLC), each of its three parts, where the sword was"""
    for n, part in (("Junior", "Beginning"), ("Middle", "Middle"), ("Senior", "Final")):
        yield check(f"Trial of the Sword - {part} Trials", "Side Quest", f"100enemy_Clear_{n}",
                    h.who["TwnObj_Village_Korok_DekuTree_A_01"][0], dlc=True)


def hestu(h):
    """Hestu's trades, each kind's in their order (price: in Korok Seeds), then what he gives once all are done"""
    pos = nearest(h.who["Npc_OldKorok"], *h.at["Cokiri"])
    for kind, costs in HESTU.items():
        for n, price in enumerate(costs, 1):
            yield check(f"Hestu - {kind} Slot {n}", "Hestu", f"Npc_OldKorok_{kind}{n:02d}", pos, price=price)
    yield check("Hestu's Gift", "Hestu", "Npc_OldKorok_FullComp", pos)


def compendium(h):
    """each entry's photo, wherever it's taken (golden monsters: only in Master Mode)"""
    for flag in sorted(h.flags):
        actor = flag.removeprefix("IsRegisteredPictureBook_")
        if actor != flag and actor not in NO_PHOTO and h.msg.actor(actor):
            yield check(f"Compendium - {h.msg.actor(actor)}", "Compendium", flag, actor=actor,
                        master_mode=actor.endswith("_Gold"), **BALLAD if actor in DLC_ACTORS else {})


def bosses(h):
    """every Hinox, Stalnox, Talus and Molduga of the overworld, each its own"""
    rows = []
    for u in h.units:
        for o in u.objs:
            unit, (x, y, z) = o["UnitConfigName"], o["Translate"]
            flag = f"MainField_IsDefeat_{unit}_{o['HashId']}"
            kind = next((v for k, v in BOSSES.items() if unit.startswith(k)), None)
            if kind and flag in h.flags:
                name = h.msg.actor(re.sub(r"_AllDay$|_R$", "", unit)) or kind
                rows.append(((x, z), check(f"Boss - {name} - {h.near(x, z)}", "Boss", flag, (x, z),
                                           plateau=h.on_plateau(x, z, y), **BALLAD if unit in DLC_ACTORS else {})))
    return numbered(rows)


def places(h):
    """every named place found (the flag counts the visits)"""
    rows = []
    for m in h.markers:
        pos, name = (m["Translate"]["X"], m["Translate"]["Z"]), h.place(m["MessageID"])
        if m.get("SaveFlag", "").startswith("Location_") and name:
            rows.append((pos, check(f"Discover {name}", "Location", m["SaveFlag"], pos, plateau=h.on_plateau(*pos),
                                    **BALLAD if re.fullmatch(r"Dungeon1[23]\d", m["MessageID"]) else {})))
    return numbered(rows)


def shops(h):
    """every slot of every shop (tools/shops.py); its flag is one tools/shop_sanity.py adds to the game's"""
    def called(ware):
        """(a ware laid out in the world may have no name of its own: the item it is. Isha has two sets of the same jewels)"""
        same = h.actors[ware].get("systemSameGroupActorName") if ware in h.actors else None
        same = same or re.sub(r"^Animal_(Insect|Fish)_", r"Item_\1Get_", ware)
        second = " #2" if ware.startswith("Obj_Head_") else ""
        return h.msg.actor(ware) or h.msg.actor(same) and h.msg.actor(same) + second or ware

    for s in shop_slots(h):
        npc, pos = s["npc"], s["pos"]
        who = next((v for k, v in SHOPKEEPERS.items() if npc.startswith(k)), None) or h.msg.actor(npc) or \
            h.msg.actor(re.sub(r"_(\d|DLC2nd)$", "", npc)) or npc  # (a merchant's second self, as Rhondson's in Tarrey Town)
        where = h.near(*pos) if pos else "traveling"
        kind = "Beedle" if who == "Beedle" else "Kilton and Tech Labs" if who in ("Kilton", "Ancient Oven") else \
            "Town Shops" if where in TOWNS else "Traveling Merchants"
        yield check(f"Shop - {who} ({where}) - {called(s['item'])}", "Shop", s["flag"], pos, shop_type=kind,
                    unsold=s["unsold"])


def every_check(h):
    cracked, known = behind_cracks(h), [*shrines(h)]
    rooms = [inside_shrine(h, s) for s in known]
    teacher, = [s for s, (_, _, teaches) in zip(known, rooms) if teaches]
    for kind in (known, towers(h), koroks(h, cracked), chests(h, cracked), *(found for found, _, _ in rooms),
                 *(terminals for _, terminals, _ in rooms), rune_upgrades(h), beasts(h), memories(h), quests(h, teacher),
                 sword_trials(h), hestu(h), compendium(h), bosses(h), places(h), shops(h)):
        yield from kind


# ---- what they all have
def line(h, c, runes, shrine):
    """a check as the file has it (shrine: the line of the one it is in, whose needs it shares)"""
    pos, every, one = c["pos"], *runes(c["flag"], c.get("needs", ()))
    if pos and h.climate.burning(*pos):
        every.add("Flamebreaker Set")
    if c["category"] in ("Chest", "Shop") and pos and math.dist(pos, h.at["Gerudo"]) < GERUDO_TOWN:
        every.add("Gerudo Set")
    if c["category"] == "Shrine Chest":
        every.update(shrine.get("needs", ()))
        one.update(shrine.get("any", ()))
    if pos and c["category"] in PINNED and not c.get("spot"):
        c["spot"] = h.near(*pos)
    out = {"name": c["name"], "category": c["category"], "flag": c["flag"], "hash": crc(c.get("id", c["flag"])),
           "dlc": c.get("dlc", False), "plateau": c.get("plateau", False), "pos": pos and [round(v) for v in pos],
           "region": h.regions.at(*pos) if pos and c["name"] not in EVERYWHERE else -1}
    more = {**c, "needs": sorted(every), "any": sorted(one - every), "id": None}
    return out | {k: v for k, v in more.items() if k not in out and v}


def main(ex):
    h, runes = Hyrule(ex), known_runes()
    lines, shrine, seen = [], {}, set()
    for c in every_check(h):
        which = c["flag"], c.get("min")
        if which in seen or c["category"] != "Shop" and c["flag"] not in h.flags:
            continue  # (an object the game keeps no flag for)
        seen.add(which)
        lines.append(line(h, c, runes, shrine.get(c["name"].split(" Chest")[0])))
        if c["category"] == "Shrine":
            shrine[c["name"]] = lines[-1]
    names = Counter(l["name"] for l in lines)
    for l in lines:  # (Archipelago wants them all different)
        if names[l["name"]] > 1:
            l["name"] += f" ({l['flag']})"
    names = {l["name"] for l in lines}
    assert len(names) == len({l["hash"] for l in lines}) == len(lines)
    assert all(l.get("after", l["name"]) in names for l in lines)
    (DATA / "locations.json").write_text("[\n" + ",\n".join(json.dumps(l, ensure_ascii=False) for l in lines) + "\n]\n",
                                         encoding="utf8", newline="\n")
    (DATA / "regions.json").write_text(json.dumps(
        {"names": items.REGION_NAMES, "plateau": PLATEAU, "adjacent": areas.ways(h.regions, items.REGION_NAMES)}) + "\n",
        encoding="utf8", newline="\n")
    for (kind, dlc), n in sorted(Counter((l["category"], l["dlc"]) for l in lines).items()):
        print(f"{kind:20}{'DLC' if dlc else '':4}{n:5}")
    print(len(lines), "checks ->", DATA)


if __name__ == "__main__":
    main(sys.argv[1])
