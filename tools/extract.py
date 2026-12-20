"""Builds worlds/botw/data/locations.json from your own extracted game files (romfs + aoc1).

    botw_ap/.venv/Scripts/python -I tools/extract.py "<Savage Wind folder>/extracted"   (oead: the shops)

Every location is one gamedata flag the client reads from game_data.sav: true = checked.
"""
import json
import math
import os
import re
import sys
import zlib
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nin  # noqa: E402

EX = sys.argv[1]
ROMFS, AOC = os.path.join(EX, "romfs"), os.path.join(EX, "aoc1")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "worlds", "botw", "data", "locations.json")


def rd(*p):
    with open(os.path.join(*p), "rb") as f:
        return f.read()


# flag name -> hash (validates every flag we emit really exists)
gd = nin.sarc(nin.sarc(rd(ROMFS, "Pack", "Bootup.pack"))["GameData/gamedata.ssarc"])
FLAGS = {}
for blob in gd.values():
    for kind, entries in nin.byml(blob).items():
        for e in entries:
            FLAGS[e["DataName"]] = (kind, e["HashValue"] & 0xFFFFFFFF)

msg = nin.sarc(nin.sarc(rd(ROMFS, "Pack", "Bootup_USen.pack"))["Message/Msg_USen.product.ssarc"])
LOC_NAMES = nin.msbt(msg["StaticMsg/LocationMarker.msbt"])
DUNGEON_NAMES = nin.msbt(msg["StaticMsg/Dungeon.msbt"])

title = nin.sarc(rd(ROMFS, "Pack", "TitleBG.pack"))
field = nin.byml(rd(AOC, "Map", "MainField", "Static.smubin"))

# named places for "nearest landmark" names
places = []
for m in field["LocationMarker"] + field["LocationPointer"]:
    name = LOC_NAMES.get(m.get("MessageID", ""))
    if name and not m["MessageID"].startswith("Dungeon"):
        t = m["Translate"]
        places.append((t["X"], t["Z"], name))


def near(x, z):
    return min(places, key=lambda p: (p[0] - x) ** 2 + (p[1] - z) ** 2)[2]


locs = []
seen = set()
height = {}  # flag -> y, where a location has one (the plateau test)


_drop_cache = {}


def vanilla(params):
    """what a chest held, as worlds/botw/items.py's give actions (the client gives it when that kind of check is off):
    rupees into the wallet, an arrow bundle as its arrows, else the actor; None: nothing to give back (its small key,
    the Hestu's maracas and Travel Medallion chests: items of their own)"""
    a = (params or {}).get("DropActor")
    if not a or a in ("KeySmall", "Obj_Maracas", "Obj_WarpDLC"):
        return None
    if a not in _drop_cache:
        import oead
        p = os.path.join(ROMFS, "Actor", "Pack", f"{a}.sbactorpack")
        out = [f"{a} 1"]
        if os.path.exists(p):
            for f in oead.Sarc(oead.yaz0.decompress(rd(p))).get_files():
                if f.name.endswith(".bgparamlist"):
                    t = oead.aamp.ParameterIO.to_text(oead.aamp.ParameterIO.from_binary(bytes(f.data)))
                    rupees = re.search(r"RupeeValue: (\d+)", t)
                    arrows = re.search(r"ArrowNum: (\d+)", t)
                    group = re.search(r"SameGroupActorName: !str64 (\w+)", t)
                    if rupees:
                        out = [f"!add CurrentRupee {rupees.group(1)}"]
                    elif arrows and group:
                        out = [f"{group.group(1)} {arrows.group(1)}"]
        _drop_cache[a] = out
    return _drop_cache[a]


def add(name, cat, flag, x=None, z=None, dlc=False, **extra):
    if flag not in FLAGS or flag in seen:
        return
    seen.add(flag)
    locs.append(dict(name=name, category=cat, flag=flag, hash=FLAGS[flag][1], dlc=dlc,
                     pos=[round(x), round(z)] if x is not None else None, **extra))


def numbered(items):
    """items: (base, cat, flag, x, z, extra) -> names 'base #n' sorted west->east so they stay stable."""
    groups = defaultdict(list)
    for it in items:
        groups[it[0]].append(it)
    for base, g in groups.items():
        g.sort(key=lambda it: (it[3], it[4]))
        for n, (b, cat, flag, x, z, extra) in enumerate(g, 1):
            add(f"{b} #{n}" if len(g) > 1 else b, cat, flag, x, z, **extra)


# --- shrines (base 000-119, Champions' Ballad 120-135) ---
dungeon_pos = {m["MessageID"]: m["Translate"] for m in field["LocationMarker"] if m.get("MessageID", "").startswith("Dungeon")}
for n in range(136):
    d = f"Dungeon{n:03d}"
    nm = LOC_NAMES.get(d) or DUNGEON_NAMES.get(d)
    if not nm:
        continue
    t = dungeon_pos.get(d, {"X": None, "Z": None})
    add(nm, "Shrine", f"Clear_{d}", t["X"], t["Z"], dlc=n >= 120, dungeon=d)

# --- towers ---
for m in field["LocationMarker"]:
    mid = re.fullmatch(r"Tower(\d\d)", m.get("MessageID", ""))
    if mid:
        add(f"{LOC_NAMES[m['MessageID']]} Activated", "Tower", f"MapTower_{mid.group(1)}", m["Translate"]["X"], m["Translate"]["Z"])

# --- koroks ---
height.update({k["Flag"]: k["Translate"]["Y"] for k in field["KorokLocation"]})
numbered([(f"Korok Seed - {near(k['Translate']['X'], k['Translate']['Z'])}", "Korok", k["Flag"],
           k["Translate"]["X"], k["Translate"]["Z"], {}) for k in field["KorokLocation"]])

# --- overworld chests (MainField map units; DLC versions of a unit win). Not: three nobody can open - Hateno Village's
# in front of the inn (Purple Rupee) and Rassla Lake's (Royal Shield) fall through the ground when they appear, Aris
# Beach's in the sea (Opal) is stuck in it, Magnesis can't lift it ---
UNREACHABLE = {"MainField_TBox_Field_Stone_753815850", "MainField_TBox_Field_Iron_2279135900",
               "MainField_TBox_Field_Iron_2675135236"}
chests = []
for tile in sorted(os.listdir(os.path.join(ROMFS, "Map", "MainField"))):
    if not re.fullmatch(r"[A-J]-\d", tile):
        continue
    for kind in ("Static", "Dynamic"):
        aoc = os.path.join(AOC, "Map", "MainField", tile, f"{tile}_{kind}.smubin")
        if os.path.exists(aoc):
            blob = rd(aoc)
        elif kind == "Static":
            blob = title[f"Map/MainField/{tile}/{tile}_Static.smubin"]
        else:
            blob = rd(ROMFS, "Map", "MainField", tile, f"{tile}_Dynamic.smubin")
        for o in nin.byml(blob).get("Objs", []):
            u = o["UnitConfigName"]
            if u.startswith("TBox_") and f"MainField_{u}_{o['HashId']}" not in UNREACHABLE:
                x, y, z = o["Translate"]
                p = o.get("!Parameters") or {}
                height[f"MainField_{u}_{o['HashId']}"] = y
                # (only in Master Mode; only during the One-Hit Obliterator's trial, a Champions' Ballad quest)
                extra = {"master_mode": True} if p.get("IsHardModeActor") else {"dlc": True} if p.get("IsIchigekiActor") else {}
                if vanilla(p):
                    extra["vanilla"] = vanilla(p)
                chests.append((f"Chest - {near(x, z)}", "Chest", f"MainField_{u}_{o['HashId']}", x, z, extra))
numbered(chests)

# --- shrine chests (CDungeon map inside each DungeonNNN.pack) ---
shrine_name = {l["dungeon"]: l["name"] for l in locs if l["category"] == "Shrine"}
for d, nm in shrine_name.items():
    p = os.path.join(ROMFS, "Pack", f"{d}.pack")
    dlc = not os.path.exists(p)
    if dlc:
        p = os.path.join(AOC, "Pack", f"{d}.pack")
    if not os.path.exists(p):
        continue
    pack = nin.sarc(rd(p))
    items = []
    for k, v in pack.items():
        if k.endswith(".smubin") and "/CDungeon/" in k:
            for o in nin.byml(v).get("Objs", []):
                if o["UnitConfigName"].startswith("TBox_"):
                    x, _, z = o["Translate"]
                    hard = {"master_mode": True} if (o.get("!Parameters") or {}).get("IsHardModeActor") else {}
                    if vanilla(o.get("!Parameters")):
                        hard["vanilla"] = vanilla(o.get("!Parameters"))
                    if (o.get("!Parameters") or {}).get("DropActor") == "KeySmall":  # (the key to its one locked door)
                        door = next(q for q in nin.byml(v)["Objs"] if q["UnitConfigName"] == "ShutterKey")
                        hard["small_key"] = {"key": f"{d}_SmallKey00", "door": f"CDungeon_ShutterKey_{door['HashId']}"}
                    items.append((f"{nm} Chest", "Shrine Chest", f"CDungeon_{o['UnitConfigName']}_{o['HashId']}", x, z,
                                  {"dlc": dlc, **hard}))
    numbered(items)

# --- the Great Plateau shrines' terminals (each gave its rune; now the rune is an item and the terminal a check: its own
# flag goes on when Link uses it) ---
for d, nm in shrine_name.items():
    p = os.path.join(ROMFS, "Pack", f"{d}.pack")
    if not os.path.exists(p):
        continue
    for k, v in nin.sarc(rd(p)).items():
        if k.endswith(".smubin") and "/CDungeon/" in k:
            for o in nin.byml(v).get("Objs", []):
                if o["UnitConfigName"] == "DgnObj_DownloadTerminal_A_01":  # (where the shrine is on the map)
                    add(f"{nm} Terminal", "Rune Terminal", f"CDungeon_DgnObj_DownloadTerminal_A_01_{o['HashId']}",
                        dungeon_pos[d]["X"], dungeon_pos[d]["Z"], dungeon=d)

# --- Purah's rune upgrades at the Hateno Ancient Tech Lab (Remote Bomb+, Stasis+, Sheikah Sensor+): now items, so
# buying one is a check - how many were bought, a counter the game keeps (the client reads "flag >= min") ---
lab = next(p for p in places if p[2] == "Hateno Ancient Tech Lab")
for n in (1, 2, 3):
    key = f"Hateno_SheikPad_Lv2_Total>={n}"
    locs.append(dict(name=f"Hateno Ancient Tech Lab - Rune Upgrade {n}", category="Rune Upgrade",
                     flag="Hateno_SheikPad_Lv2_Total", min=n, hash=zlib.crc32(key.encode()), dlc=False,
                     pos=[round(lab[0]), round(lab[1])]))

# --- divine beasts and Hyrule Castle (their own map packs) ---
BEASTS = {"RemainsWater": "Vah Ruta", "RemainsWind": "Vah Medoh", "RemainsFire": "Vah Rudania",
          "RemainsElectric": "Vah Naboris"}
for key, nm in BEASTS.items():
    add(f"{nm} Cleared", "Divine Beast", f"Clear_{key}")
    # (its Heart Container is no check: tools/strip_rewards.py makes it an Archipelago Item, which sets no flag)
    pack = nin.sarc(rd(ROMFS, "Pack", f"{key}.pack"))
    items = []
    for k, v in pack.items():
        if k.endswith(".smubin"):
            for o in nin.byml(v).get("Objs", []):
                if o["UnitConfigName"].startswith("TBox_"):
                    x, _, z = o["Translate"]
                    hard = {"master_mode": True} if (o.get("!Parameters") or {}).get("IsHardModeActor") else {}
                    if vanilla(o.get("!Parameters")):
                        hard["vanilla"] = vanilla(o.get("!Parameters"))
                    items.append((f"{nm} Chest", "Divine Beast Chest", f"MainFieldDungeon_{o['UnitConfigName']}_{o['HashId']}", x, z, hard))
    numbered(items)

# --- memories (pulling the Master Sword is the quest The Hero's Sword: its own flag also goes on when the sword is
# received from the multiworld) ---
# A memory is done when its scene has played. Its album photo's flag isn't that: Purah puts the first twelve in the album
# at once (Demo032_0), and 008 is on from a new game's start. The photo's flag still gives the check its id (the client
# reads "flag >= min"). Photo 012 is set by nothing in the game files and has no scene: no check.
for n in [*range(12), 13]:
    locs.append(dict(name=f"Captured Memory {n + 1}", category="Memory", flag=f"IsPlayed_Demo{126 + min(n, 12)}_0",
                     min=1, hash=zlib.crc32(f"IsGet_MemoryPhoto_{n:03d}".encode()), dlc=False, pos=None, photo=n))

# --- quests: the flag of the last step = done ---
qname = {}
for k, v in msg.items():
    if k.startswith("QuestMsg/QL_"):
        for lab, txt in nin.msbt(v).items():
            if lab.endswith("_Name"):
                qname[lab[3:-5]] = txt
SKIP_QUESTS = {"GanonQuest", "bf2_collabo"}  # the goal itself; an event that can't be started any more
DLC_QUESTS = {"BalladOfHeroes", "BalladOfHeroGerudo", "BalladOfHeroGoron", "BalladOfHeroZora", "BalladOfHeroRito",
              "CarryingBlueFireEXMini", "TutorialDungeon",
              "100enemy", "MiniGame100enemy"}  # (the Trial of the Sword's: the Master Trials)
# (minigames have no quest-log name: what the game calls the place, or who runs it)
MINIGAME_NAMES = {"MiniGame_ParasailArchery": "Flight Range", "MiniGame_HillTower_BirdMan": "Bird-Man Research Study",
                  "MiniGame_Bowling": "Snowball Bowling", "MiniGame_HorsebackArchery": "Mounted Archery Camp",
                  "MiniGame_SmashGolf": "Tabantha Bridge Golf", "ShieldofKolog_mini": "Damia's Korok Challenge",
                  "SunazarashiRace_mini": "Sand-Seal Rally", "GoronCamp_mini": "Gut Check Rock",
                  "MiniGame_TimeLimitHunting": "Dantz's Hunting Challenge", "MiniGame_ShieldSurfing": "Shield Surfing",
                  "MiniGame_KitakkareBF": "Aya's Challenge", "MiniGame_HorseRace": "Highland Stable Horse Race",
                  "Gerudo_CarryIce_mini": "Ice Delivery", "MiniGame_ParasailRide": "Mimo's Paraglider Course",
                  "MiniGame_GambleTreasureBox": "Treasure Chest Gamble", "MiniGame_Crosscountry": "Footrace",
                  "MiniGame100enemy": "Trial of the Sword - All Trials"}
quests = nin.byml(title["Quest/QuestProduct.sbquestpack"])
aocq = os.path.join(AOC, "Pack", "AocMainField.pack")
for q in quests:
    n = q["Name"]
    if n in SKIP_QUESTS:
        continue
    cat = {"Main": "Main Quest", "Sub": "Shrine Quest", "Mini": "Side Quest"}[q["Type"]]
    if n.startswith("MiniGame") or n.endswith("_mini"):
        cat = "Minigame"
    add(qname.get(n) or MINIGAME_NAMES.get(n, n), cat, q["Steps"][-1]["NextFlag"],
        dlc=n in DLC_QUESTS or n.startswith("EX_"), orderer=q.get("Orderer", ""), quest=n)

# --- the Trial of the Sword (DLC): each of its three trials ---
for n, part in (("Junior", "Beginning"), ("Middle", "Middle"), ("Senior", "Final")):
    add(f"Trial of the Sword - {part} Trials", "Side Quest", f"100enemy_Clear_{n}", dlc=True)

# --- Hestu's trades: each pouch upgrade's own flag, and what it costs in Korok Seeds (his event flow
# Npc_OldKorok: 1 2 3 5 8 12 17 25 35 45 55 / 1 2 3 5 8 12 17 25 / 1 2 3 4 5 10x5 15x5 20). korok_seeds: enough to
# reach it whatever else was bought first - its own and the earlier levels', and the other two kinds in full ---
HESTU = {"Weapon": [1, 2, 3, 5, 8, 12, 17, 25, 35, 45, 55], "Bow": [1, 2, 3, 5, 8, 12, 17, 25],
         "Shield": [1, 2, 3, 4, 5, 10, 10, 10, 10, 10, 15, 15, 15, 15, 15, 20]}
for kind, costs in HESTU.items():
    others = sum(sum(c) for k, c in HESTU.items() if k != kind)
    for n in range(len(costs)):
        add(f"Hestu - {kind} Slot {n + 1}", "Hestu", f"Npc_OldKorok_{kind}{n + 1:02d}",
            korok_seeds=sum(costs[:n + 1]) + others)
add("Hestu's Gift", "Hestu", "Npc_OldKorok_FullComp", korok_seeds=sum(sum(c) for c in HESTU.values()))

# --- Hyrule Compendium: each entry's photo (IsRegisteredPictureBook_<actor> goes on when it's registered). Not: Calamity
# Ganon and Dark Beast Ganon (the goal's fight) ---
ACTOR_NAMES = {}
for k, v in msg.items():
    if k.startswith("ActorType/") and k.endswith(".msbt"):
        for lab, txt in nin.msbt(v).items():
            if lab.endswith("_Name"):
                ACTOR_NAMES.setdefault(lab[:-5], txt)
NO_PHOTO = {"Enemy_Ganon", "Enemy_GanonBeast"}
# (the Champions' Ballad's: Molduking and the Igneo Talus Titan come with its EX quests; golden monsters only in Master
# Mode)
DLC_ACTORS = {"Enemy_Golem_Fire_R", "Enemy_SandwormR", "Priest_Boss_Normal", "Weapon_Sword_502"}
for f in sorted(FLAGS):
    a = f[24:]
    if f.startswith("IsRegisteredPictureBook_") and a not in NO_PHOTO and ACTOR_NAMES.get(a):
        add(f"Compendium - {ACTOR_NAMES[a]}", "Compendium", f, dlc=a in DLC_ACTORS, actor=a,
            **({"master_mode": True} if a.endswith("_Gold") else {}))

# --- boss sanity: every Hinox, Stalnox, Talus and Molduga of the overworld, each its own (MainField_IsDefeat_<unit>_
# <HashId> goes on when it falls) ---
from shops import field_units  # noqa: E402
BOSS_KIND = {"Giant": "Hinox", "Golem": "Talus", "Sandworm": "Molduga"}
bosses = []
for _, _, _, raw in field_units(EX):
    for o in nin.byml(raw).get("Objs", []):
        flag = f"MainField_IsDefeat_{o['UnitConfigName']}_{o['HashId']}"
        kind = next((v for k, v in BOSS_KIND.items() if o["UnitConfigName"].startswith(f"Enemy_{k}")), None)
        if kind and flag in FLAGS:
            x, y, z = o["Translate"]
            height[flag] = y
            nm = ACTOR_NAMES.get(re.sub(r"_AllDay$|_R$", "", o["UnitConfigName"]), kind)
            bosses.append((f"Boss - {nm} - {near(x, z)}", "Boss", flag, x, z,
                           {"dlc": o["UnitConfigName"] in DLC_ACTORS}))
numbered(bosses)

# --- location sanity: every named place found (Location_<marker> counts the visits: on at the first). Its map marker
# is where it is ---
places_found = []
for m in field["LocationMarker"] + field["LocationPointer"]:
    sf, mid = m.get("SaveFlag", ""), m.get("MessageID", "")
    nm = LOC_NAMES.get(mid) or DUNGEON_NAMES.get(mid)
    if sf.startswith("Location_") and nm:
        dlc = bool(re.fullmatch(r"Dungeon1[2-3]\d", mid))  # (the Champions' Ballad's shrines)
        places_found.append((f"Discover {nm}", "Location", sf, m["Translate"]["X"], m["Translate"]["Z"], {"dlc": dlc}))
numbered(places_found)  # (the four Great Fairy Fountains: #1-#4, west to east)
# (a boss or place in Death Mountain's burning areas: the Flamebreaker Set; worlds/botw/needs.py reads "needs")
from climate import Climate  # noqa: E402
climate = Climate(ROMFS)
for l in locs:
    if l["category"] in ("Boss", "Location") and l["pos"] and climate.burning(*l["pos"]):
        l["needs"] = ["Flamebreaker Set"]

# --- the Great Plateau: Link can't leave it without the paraglider. Its edge: the areas at the foot of its cliffs that
# send him back, which the game deletes once he has it (LinkTags with SaveFlag IsGet_PlayerStole2, Delete links); their
# centres, in order around the ring, outline it. A location inside is "plateau"; a shrine chest goes with its shrine ---
edge = []
for tile in ("D-6", "D-7", "E-6", "E-7"):
    m = nin.byml(rd(AOC, "Map", "MainField", tile, f"{tile}_Static.smubin"))
    by = {o["HashId"]: o for o in m["Objs"]}
    for o in m["Objs"]:
        if (o.get("!Parameters") or {}).get("SaveFlag") == "IsGet_PlayerStole2":
            for l in o.get("LinksToObj", []):
                a = by.get(l["DestUnitHashId"])
                if l["DefinitionName"] == "Delete" and a and a["UnitConfigName"] == "Area":
                    edge.append((a["Translate"][0], a["Translate"][2], a["Translate"][1]))
cx, cz = sum(e[0] for e in edge) / len(edge), sum(e[1] for e in edge) / len(edge)
edge.sort(key=lambda p: math.atan2(p[1] - cz, p[0] - cx))


def on_plateau(x, z, y=None):
    """inside the ring, and (where its height is known) well above the cliff foot nearest to it: a spot below the
    cliffs is never counted as up there (the other way round only asks for the paraglider sooner)"""
    inside = False
    for (x1, z1, _), (x2, z2, _) in zip(edge, edge[1:] + edge[:1]):
        if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1):
            inside = not inside
    foot = min(edge, key=lambda e: (e[0] - x) ** 2 + (e[1] - z) ** 2)[2]
    return inside and (y is None or y > foot + 25)


shrine_pos = {l["name"]: l["pos"] for l in locs if l["category"] == "Shrine" and l["pos"]}
for l in locs:
    pos = shrine_pos.get(l["name"].split(" Chest")[0]) if l["category"] == "Shrine Chest" else l["pos"]
    l["plateau"] = bool(pos and on_plateau(*pos, height.get(l["flag"]))) or         l["flag"] in ("FirstTower_Finish", "FindDungeon_Finish")

# --- shop sanity: every shop slot (tools/shops.py; its flag is added by tools/shop_sanity.py, so it isn't in the game's
# own data: no check against FLAGS) ---
from shops import shop_slots  # noqa: E402
NPC_NAMES, ITEM_NAMES = {}, {}
for k, v in msg.items():
    if k.startswith("ActorType/") and k.endswith(".msbt"):
        for lab, txt in nin.msbt(v).items():
            if lab.endswith("_Name"):
                (NPC_NAMES if k.endswith(("Npc.msbt", "NPC.msbt")) else ITEM_NAMES).setdefault(lab[:-5], txt)


def item_alias(a):
    """a shop's ware placed in the world (no name of its own) -> the item it is: Item_Plant_G -> Item_PlantGet_G..."""
    m = re.fullmatch(r"Obj_(\w+?)Arrow_A_01", a) or re.fullmatch(r"Obj_Arrow(Normal)_A_01", a)
    if m:
        return {"Normal": "NormalArrow", "Bomb": "BombArrow_A"}.get(m.group(1), m.group(1) + "Arrow")
    for pat, rep in ((r"Item_(Plant|Mushroom)_(\w+)", r"Item_\1Get_\2"), (r"Animal_(Insect|Fish)_(\w+)", r"Item_\1Get_\2"),
                     (r"Item_Enemy_Put_(\d+)", r"Item_Enemy_\1"), (r"Obj_Head_(\d+)", r"Armor_\1_Head")):
        if re.fullmatch(pat, a):
            return re.sub(pat, rep, a)
    return None


# (shop sanity's kinds, worlds/botw/options.py ShopTypes: a settlement's shops; the rest are merchants on the roads and
# at ruins and bridges, who come and go)
TOWNS = {"Kakariko Village", "Hateno Village", "Goron City", "Gerudo Town", "Kara Kara Bazaar", "Rito Village",
         "Zora's Domain", "Lurelin Village", "Tarrey Town", "Korok Forest"}
for s in shop_slots(EX):
    base = re.sub(r"_(\d|DLC2nd)$", "", s["npc"])  # (a second copy of a merchant, as Rhondson's in Tarrey Town)
    who = ("Beedle" if s["npc"].startswith("Npc_TripMaster") else "Ancient Oven" if s["npc"].startswith("TwnObj_AncientOven")
           else NPC_NAMES.get(s["npc"]) or NPC_NAMES.get(base) or s["npc"])
    where = near(*s["pos"]) if s["pos"] else "traveling"
    what = ITEM_NAMES.get(s["item"]) or NPC_NAMES.get(s["item"]) or s["item"]
    if what == s["item"] and ITEM_NAMES.get(item_alias(s["item"])):
        # (Isha's second set of the same jewels: kept apart from the first)
        what = ITEM_NAMES[item_alias(s["item"])] + (" #2" if s["item"].startswith("Obj_Head_") else "")
    kind = ("Beedle" if who == "Beedle" else
            "Kilton and Tech Labs" if who in ("Kilton", "Ancient Oven", "Purah", "Robbie") else
            "Town Shops" if where in TOWNS else "Traveling Merchants")
    locs.append(dict(name=f"Shop - {who} ({where}) - {what}", category="Shop", flag=s["flag"], shop_type=kind,
                     hash=zlib.crc32(s["flag"].encode()), dlc=False, plateau=False,
                     pos=[round(s["pos"][0]), round(s["pos"][1])] if s["pos"] else None))

# --- region lock: each location's region (tools/regions.py; -1: no one place, it needs them all). Placed things by
# where they are (a shrine's chests and terminal: the shrine's), a quest by where whoever gives it stands, the Divine
# Beasts by where they rest, Hestu and the Trial of the Sword in the Korok Forest ---
from regions import NAMES as REGION_NAMES, PLATEAU, Grid  # noqa: E402
grid = Grid(EX)
who_pos, who_all = {}, defaultdict(list)
from shops import field_units  # noqa: E402
for _, _, _, raw in field_units(EX):
    for o in nin.byml(raw).get("Objs", []):
        who_pos.setdefault(o["UnitConfigName"], (o["Translate"][0], o["Translate"][2]))
        who_all[o["UnitConfigName"]].append((o["Translate"][0], o["Translate"][2]))
BEAST_REGION = {"Vah Ruta": 11, "Vah Medoh": 1, "Vah Rudania": 9, "Vah Naboris": 3}
for l in locs:
    pos = shrine_pos.get(l["name"].split(" Chest")[0]) if l["category"] == "Shrine Chest" else l["pos"]
    beast = next((b for b in BEAST_REGION if b in l["name"]), None)
    if beast and l["category"] in ("Divine Beast", "Divine Beast Chest", "Main Quest"):
        l["region"] = BEAST_REGION[beast]
    elif l["category"] == "Hestu" or l["flag"].startswith("100enemy_"):
        l["region"] = REGION_NAMES.index("Woodland")
    elif pos:
        l["region"] = grid.region(*pos)
    elif l.get("orderer") in who_pos:
        l["region"] = grid.region(*who_pos[l["orderer"]])
    else:
        l["region"] = -1
    l.pop("orderer", None)

# --- where the tracker pins what has no place of its own (spot; spot_at: the pin's name). Only the map: pos and region
# stay the logic's. A quest where whoever gives it stands (one of them: its place on the map, else who is in its first
# steps), a memory where it is remembered (RememberTag; MemoryPhotoSaveDistrictName gives the photos' order), a
# Divine Beast and its chests (inside: their own coordinates) where the beast waits, Hestu and the Trial at the forest ---
marker = {}
for m in field["LocationMarker"] + field["LocationPointer"]:
    if m.get("MessageID"):
        marker.setdefault(m["MessageID"], (m["Translate"]["X"], m["Translate"]["Z"]))
beast_at = {m["MessageID"]: (m["Translate"]["X"], m["Translate"]["Z"]) for m in field["LocationMarker"]
            if m.get("WarpDestMapName", "").startswith("MainFieldDungeon/Remains")}
quest_by = {q["Name"]: q for q in quests}
SPOT_WHO = {"Seek Out Impa": "Npc_Kakariko001"}  # (given on the plateau, done at Impa's)
# album photo -> about where (the RememberTag nearest is the spot)
MEMORY_AT = {0: (-254, -98), 1: (-681, 1224), 2: (-3501, -421), 3: (-3193, 2536), 4: (1417, -1538), 5: (-1091, -1302),
             6: (-1612, 688), 7: (173, 1935), 8: (-364, -996), 9: (3744, -2656), 10: (3143, 1148), 11: (701, 434),
             13: (1984, 1913)}
forest = marker["Cokiri"]


def nearest(pts, x, z):
    return min(pts, key=lambda p: (p[0] - x) ** 2 + (p[1] - z) ** 2)


def quest_spot(l, q):
    if l["name"] in SPOT_WHO:
        return who_all[SPOT_WHO[l["name"]]][0]
    o = q.get("Orderer", "")
    if len(who_all.get(o, ())) == 1:
        return who_all[o][0]
    if q.get("Location") in marker:
        return marker[q["Location"]]
    for s in q["Steps"][:2]:
        for a in s.get("Actors") or []:
            if who_all.get(a["Name"]):
                return who_all[a["Name"]][0]
    return who_all[o][0] if who_all.get(o) else None


for l in locs:
    spot, at = None, None
    beast = next((k for k, b in BEASTS.items() if l["name"].startswith(b)), None)
    if l["category"] in ("Divine Beast", "Divine Beast Chest") and beast:
        spot, at = beast_at[beast], BEASTS[beast]
    elif l["pos"]:
        pass
    elif l["category"] == "Memory":
        n = l.pop("photo")
        spot = nearest(who_all["RememberTag"], *MEMORY_AT[n])
        assert (spot[0] - MEMORY_AT[n][0]) ** 2 + (spot[1] - MEMORY_AT[n][1]) ** 2 < 30 ** 2, l["name"]
    elif l["category"] == "Hestu":
        spot = nearest(who_all["Npc_OldKorok"], *forest)
    elif l["flag"].startswith("100enemy_"):
        spot = who_all["TwnObj_Village_Korok_DekuTree_A_01"][0]
    elif l.get("quest") in quest_by:
        spot = quest_spot(l, quest_by[l["quest"]])
    if spot:
        l["spot"], l["spot_at"] = [round(spot[0]), round(spot[1])], at or near(*spot)
    l.pop("quest", None)
adj = grid.adjacency()
with open(os.path.join(os.path.dirname(OUT), "regions.json"), "w", encoding="utf8") as f:
    json.dump({"names": REGION_NAMES, "plateau": PLATEAU, "adjacent": [sorted(adj[i]) for i in range(len(REGION_NAMES))]},
              f, indent=1)

# names must be unique for AP
dupes = defaultdict(int)
for l in locs:
    dupes[l["name"]] += 1
for l in locs:
    if dupes[l["name"]] > 1:
        l["name"] = f"{l['name']} ({l['flag']})"

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf8") as f:
    json.dump(locs, f, indent=0, ensure_ascii=False)
cnt = defaultdict(int)
for l in locs:
    cnt[(l["category"], l["dlc"])] += 1
for k in sorted(cnt):
    print(f"{k[0]:20} dlc={k[1]!s:5} {cnt[k]}")
print("total", len(locs), "->", os.path.normpath(OUT))
