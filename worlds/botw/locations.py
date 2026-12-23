"""Every check, and Hyrule's regions. Plain data, no Archipelago import: the world and the tools (tools/world.py) read
the same.

A check is a gamedata flag the game itself saves; its id is LOC_BASE + the flag's hash (crc32 of its name), so the client
needs no table of names. data/locations.json (tools/extract.py makes it from the game's own files), a check a line:
    name, category, flag, hash, dlc (with it, ballad: only once the Champions' Ballad is open), master_mode
    pos [x, z]: where it is on the map - its shrine, its Divine Beast, whoever gives the quest (None: nowhere, a photo or
        a traveling merchant's); spot: what that place is called, when the check's name doesn't say; giver: who gives the
        quest (none: it starts as Link gets there)
    region (data/regions.json; -1: no one region, all of them), also: the others its quest sends Link to
    plateau: on the Great Plateau, before the Paraglider
    needs, any: the items it takes, all of the first and one of the second; after: the quest it waits for
    min: the flag is a count, done at that number        vanilla: what the chest held, as items.py's actions
    unsold: a shop's that Link may never be offered - no check, it only keeps its id
    dungeon, small_key, price, shop_type, actor: its category's own
"""
import json
import pkgutil

from .items import REGION_NAMES

LOC_BASE = 7_400_000_000


def load(name):
    return json.loads(pkgutil.get_data(__package__, f"data/{name}.json").decode("utf8"))


LOCATIONS = load("locations")
LOC_IDS = {l["name"]: LOC_BASE + l["hash"] for l in LOCATIONS}
BY_NAME = {l["name"]: l for l in LOCATIONS}
# the towers' regions, and from each one those Link can go into (tools/areas.py)
REGIONS = load("regions")
PLATEAU, ADJACENT = REGIONS["plateau"], REGIONS["adjacent"]
assert REGIONS["names"] == REGION_NAMES

# a category's option (none: always checks)
CATEGORY_OPTION = {"Korok": "koroks", "Chest": "chests", "Shrine Chest": "shrine_chests",
                   "Divine Beast Chest": "divine_beast_chests", "Tower": "towers", "Memory": "memories",
                   "Main Quest": "quests", "Shrine Quest": "quests", "Side Quest": "quests", "Minigame": "minigames",
                   "Hestu": "hestu", "Shop": "shop_sanity", "Compendium": "compendium", "Boss": "boss_sanity",
                   "Location": "location_sanity"}
SHOP_TYPES = sorted({l["shop_type"] for l in LOCATIONS if "shop_type" in l})
SHRINE_DUNGEON = {l["name"]: l["dungeon"] for l in LOCATIONS if l["category"] == "Shrine"}
SHRINES = [l for l in LOCATIONS if l["category"] == "Shrine" and not l["dlc"]]  # (the base game's 120)
MEMORIES = [l for l in LOCATIONS if l["category"] == "Memory"]
BEASTS = ["Vah Ruta", "Vah Medoh", "Vah Rudania", "Vah Naboris"]
CLEARED = {b: BY_NAME[f"{b} Cleared"] for b in BEASTS}  # each Divine Beast's own check
# what Hestu's trades cost, in Korok Seeds: he has words for these prices only
HESTU_PRICES = sorted({l["price"] for l in LOCATIONS if "price" in l})

# the books that tell rumors (rumors.py): (the game's actor, where it is). APPEND ONLY: AP_Read_<n> is the n-th's
BOOKS = [("TwnObj_UmayadoBook_01", "Rito Stable"), ("TwnObj_UmayadoBook_02", "Outskirt Stable"),
         ("TwnObj_UmayadoBook_03", "Wetland Stable"), ("TwnObj_UmayadoBook_04", "East Akkala Stable"),
         ("TwnObj_UmayadoBook_05", "Lakeside Stable"), ("TwnObj_UmayadoBook_06", "Woodland Stable"),
         ("TwnObj_UmayadoBook_07", "South Akkala Stable"), ("TwnObj_UmayadoBook_08", "Riverside Stable"),
         ("TwnObj_UmayadoBook_09", "Highland Stable"), ("TwnObj_Village_SheikerBook_A_01", "Kakariko Village"),
         ("TwnObj_KarakaraBook_A_01", "Kara Kara Bazaar")]


def hestu_seeds(most=HESTU_PRICES[-1]):
    """how many Korok Seeds each of Hestu's checks may take, whatever was bought first: every trade but the later ones of
    its kind; for his gift, all of them. most: what the dearer trades cost instead (hestu_max_price)"""
    trades = [(l["name"], l["flag"][:-2], min(l["price"], most)) for l in LOCATIONS if "price" in l]
    left = {kind: sum(p for _, k, p in trades if k == kind) for _, kind, _ in trades}
    every, out = sum(left.values()), {}
    for name, kind, price in trades:
        left[kind] -= price
        out[name] = every - left[kind]
    return {**out, "Hestu's Gift": every}


def shrine_of(l):
    """the shrine a check is in, by name ("Ja Baij Shrine"), or None"""
    name = l["name"].split(" Chest")[0].removesuffix(" Terminal")
    return name if name in SHRINE_DUNGEON else None


def region_name(l):
    return REGION_NAMES[l["region"]] if l["region"] >= 0 else None
