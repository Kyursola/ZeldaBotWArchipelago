"""What each check needs before logic expects it. Plain data and functions, no Archipelago import: the world
(__init__.py) and the in-game map (tools/map_points.py) read the same rules.

need(l) puts together, whatever the options:
- off the Great Plateau, the Paraglider
- what data/locations.json says of the check itself ("needs", and "any": one of those). tools/extract.py: its runes
  (tools/runes.py: the EIdras world's logic, Map Genie's how-tos; all four where neither says), the Flamebreaker Set where
  Death Mountain burns, the Gerudo Set inside Gerudo Town's walls
- what the game itself asks for (NEEDS below), Hestu's seeds, the Champions' Ballad, the Master Sword's hearts
- the small key of a shrine with a locked door (with randomize_small_keys: the world drops it otherwise)
- all that the quest it waits for needs ("after", AFTER), and with region lock the other regions it sends Link to ("also",
  the quest's own map markers; ELSEWHERE, what they don't show)
"""
from typing import NamedTuple

from .items import CHAMPION_POWERS, MASTER_SWORD, PARAGLIDER, REGION_NAMES, RUNES, SMALL_KEYS
from .locations import BEASTS, BY_NAME, CLEARED, SHRINE_DUNGEON, hestu_seeds, shrine_of

# freeing a Divine Beast is a game state, not an item: an event on its "Cleared" check, which what comes after needs
FREED = {b: f"{b} Freed" for b in BEASTS}
ALL_FREED = list(FREED.values())
FREED_AT = {CLEARED[b]["name"]: FREED[b] for b in BEASTS}
CAMERA = "Camera"  # (an event at Hateno's tech lab: Purah gives it back for the blue flame, whatever Locked Mementos holds)
CAMERA_REGION = REGION_NAMES.index("Hateno")
MARACAS = "Hestu's Maracas"
HESTU_SEEDS = hestu_seeds()  # (at his own prices: hestu_max_price has the world count again)
SENSOR = "Progressive Sheikah Sensor"

# what the game asks for beyond Paraglider + runes, by the check's name or how it starts (a shrine's chests share their
# shrine's)
NEEDS = {
    # (the old man's paraglider is for four shrines cleared: the plateau's, whose monks each ask for their own rune)
    "The Isolated Plateau": RUNES,
    # (the Divine Beasts, their chests too: every rune inside; up Vah Ruta's waterfalls; to see Riju in Gerudo Town, then
    # against Vah Naboris's lightning. Each one's quest ends once it's freed)
    "Vah Ruta": [*RUNES, "Zora Armor"], "Vah Medoh": RUNES, "Vah Rudania": RUNES,
    "Vah Naboris": [*RUNES, "Gerudo Set", "Thunder Helm"],
    **{f"Divine Beast {b}": [freed] for b, freed in FREED.items()},
    "Misae Suma Shrine": ["Gerudo Set"],  # (behind The Perfect Drink, which Gerudo Town's bar makes)
    "Dagah Keek Shrine": ["Vah Ruta Freed", "Zora Armor"], "The Ceremonial Song": ["Zora Armor"],
    "Diving is Beauty!": ["Zora Armor"], "Mah Eliya Shrine": ["Zora Armor"],
    "Bareeda Naag Shrine": ["Vah Medoh Freed"], "Voo Lota Shrine": ["Vah Medoh Freed"],
    "Recital at Warbler's Nest": ["Vah Medoh Freed"], "Shop - Teba": ["Vah Medoh Freed"],
    "Face the Frost Talus": ["Vah Medoh Freed"], "Find Kheel": ["Vah Medoh Freed"],
    "The Jewel Trade": ["Vah Rudania Freed"],
    "Raqa Zunzo Shrine": ["Vah Naboris Freed"], "The Undefeated Champ": ["Vah Naboris Freed"],
    "The Search for Barta": ["Vah Naboris Freed"], "The Mystery Polluter": ["Vah Naboris Freed"],
    # (the Camera: quests and shrines that need photos)
    "Captured Memories": [CAMERA], "Find the Fairy Fountain": [CAMERA], "Robbie's Research": [CAMERA],
    "A Shady Customer": [CAMERA], "Slated for Upgrades": [CAMERA], "By Firefly's Light": [CAMERA],
    "Sunshroom Sensing": [CAMERA], "Stalhorse: Pictured!": [CAMERA], "Lynel Safari": [CAMERA],
    "Legendary Rabbit Trial": [CAMERA], "Leviathan Bones": [CAMERA],
    "Guardian Slideshow": [CAMERA], "Shoqa Tatone Shrine": [CAMERA],  # (its shrine rises after the photos)
    "A Fragmented Monument": [CAMERA], "Kah Yah Shrine": [CAMERA],
    "The Eighth Heroine": [CAMERA, "Gerudo Set"],
    # (inside Gerudo Town: Forbidden City Entry first)
    "The Seven Heroines": ["Gerudo Set"], "Medicinal Molduga": ["Gerudo Set"], "The Secret Club's Secret": ["Gerudo Set"],
    "Tools of the Trade": ["Gerudo Set"], "The Perfect Drink": ["Gerudo Set"], "The Silent Swordswomen": ["Gerudo Set"],
    # (Tarrey Town's first: Greyson, in Death Mountain's Southern Mine; Goron City sells the Goron Spice)
    "From the Ground Up": ["Flamebreaker Set"], "Curry for What Ails You": ["Flamebreaker Set"],
    "My Hero": [MASTER_SWORD],
    "Free the Divine Beasts": ALL_FREED, "Shop - Kilton": ALL_FREED,  # (his stock grows with each beast)
    "A Gift from the Monks": ALL_FREED + ["Zora Armor"],  # (every shrine: the beasts' and Dagah Keek's too)
}
# a check that waits for a quest the game's quest list doesn't name ("after": what it does): Tarrey Town grows with its
# quest, newcomer by newcomer - its shops' keepers and the quests given there come with them
AFTER = {k: "From the Ground Up" for k in ("Shop - Granté (Tarrey Town)", "Shop - Rhondson (Tarrey Town)",
                                           "Shop - Pelison (Tarrey Town)", "Shop - Fyson (Tarrey Town)", "A Parent's Love",
                                           "Hobbies of the Rich")}
# region lock: the other regions a check sends Link to that its quest's map markers don't show
ELSEWHERE = {
    "From the Ground Up": ["Eldin", "Wasteland", "Tabantha", "Lanayru"],  # (Greyson, Rhondson, Fyson, Kapson)
    "The Weapon Connoisseur": ["Akkala"],  # (the ancient sword: Robbie's)
    "Curry for What Ails You": ["Eldin"], "A Wife Washed Away": ["Lake"], "Riddles of Hyrule": ["Wasteland"],
    "The Eighth Heroine": ["Gerudo"], "The Forgotten Sword": ["Gerudo"], "Secret of the Snowy Peaks": ["Gerudo"],
    "Leviathan Bones": ["Hebra", "Eldin", "Wasteland"], "Guardian Slideshow": ["Central"],
    "A Freezing Rod": ["Hebra"], "The Bird in the Mountains": ["Hebra"], "Cliffside Etchings": ["Hebra"],
    "Shop - Kilton": ["Akkala"],  # (first met at Skull Lake)
    # (the EX treasures: where their chests are)
    "EX Treasure: Ancient Mask": ["Central"], "EX Treasure: Twilight Relic": ["Central"],
    "EX Treasure: Fairy Clothes": ["Central"], "EX Treasure: Phantasma": ["Central"],
    "EX Treasure: Usurper King": ["Faron"], "EX Treasure: Dark Armor": ["Faron"], "EX Ancient Horse Rumors": ["Ridgeland"],
}
# Compendium photos found only inside a Divine Beast (its blight, Vah Rudania's Sentry)
COMPENDIUM_IN_BEAST = {"Enemy_SiteBoss_Spear": "Vah Ruta", "Enemy_SiteBoss_Bow": "Vah Medoh",
                       "Enemy_SiteBoss_Lsword": "Vah Rudania", "Enemy_SiteBoss_Sword": "Vah Naboris",
                       "RemainsFire_Drone_A_01": "Vah Rudania"}
# the Great Plateau's four shrines each need their own rune (their terminal gives nothing now)
SHRINE_RUNE = {"Dungeon041": "Progressive Remote Bomb", "Dungeon038": "Magnesis", "Dungeon009": "Progressive Stasis",
               "Dungeon065": "Cryonis"}


class Need(NamedTuple):
    """What a check needs in logic; hearts: enough to pull the Master Sword (master_sword_hearts)"""
    all: frozenset  # items and events
    any: frozenset = frozenset()  # one of these, if there are any
    seeds: int = 0  # Korok Seeds
    sensors: int = 0  # copies of the Sheikah Sensor
    hearts: bool = False
    regions: frozenset = frozenset()  # region lock: the regions to reach besides the check's own


EVERY_REGION = frozenset(range(len(REGION_NAMES)))


def _of(table, name, nothing):
    """a table's line for a check: its name, or how it starts"""
    return next((v for k, v in table.items() if name == k or name.startswith(k + " ")), nothing)


def _game_asks(l):
    if l["category"] == "Memory":  # (each memory is one of the Camera's photos)
        return [CAMERA]
    if l["category"] == "Compendium":
        beast = COMPENDIUM_IN_BEAST.get(l["actor"])
        return [CAMERA, FREED[beast]] if beast else [CAMERA]
    return _of(NEEDS, l["name"].split(" Chest")[0], ())


def need(l):
    """what the check needs, options aside"""
    every, seeds, sensors, hearts = {*l.get("needs", ()), *_game_asks(l)}, 0, 0, False
    regions = {*l.get("also", ()), *map(REGION_NAMES.index, _of(ELSEWHERE, l["name"], ()))}
    if not l["plateau"]:
        every.add(PARAGLIDER)
    if l["category"] == "Hestu":
        every.add(MARACAS)
        seeds = HESTU_SEEDS[l["name"]]
    elif l["flag"].startswith("100enemy_"):  # (the Trial of the Sword: from the sword's pedestal, once pulled)
        every |= {*CHAMPION_POWERS, *ALL_FREED, MASTER_SWORD}
        hearts = True
    elif l.get("ballad"):  # (it opens once all four beasts are freed; their powers too, to be safe)
        every |= {*CHAMPION_POWERS, *ALL_FREED}
    elif l["flag"] == "Get_MasterSword_Finish":  # (The Hero's Sword: pulling it)
        hearts = True
    elif l["name"] == "Sunshroom Sensing":  # (Symin asks once the Sheikah Sensor + is in: both copies)
        sensors = 2
    elif l["flag"] == "OldKorok_Help_Finish":  # (The Priceless Maracas)
        every.add(MARACAS)
    shrine = shrine_of(l)
    if shrine and "small_key" not in l and shrine.removesuffix(" Shrine") in SMALL_KEYS:
        # (past its locked door: the shrine's end and its other chests - some may be before it, needing less)
        every.add(f"Small Key ({shrine})")
    if shrine and l["plateau"] and l["category"] != "Rune Terminal" and SHRINE_DUNGEON[shrine] in SHRINE_RUNE:
        every.add(SHRINE_RUNE[SHRINE_DUNGEON[shrine]])
    n = Need(frozenset(every), frozenset(l.get("any", ())), seeds, sensors, hearts,
             EVERY_REGION if l["region"] < 0 else frozenset(regions))
    first = BY_NAME.get(_of(AFTER, l["name"], None) or l.get("after"))
    if first:  # (the quest before it: all of its own needs, where it is too)
        f = need(first)
        assert not (n.any and f.any), l["name"]
        n = Need(n.all | f.all, n.any or f.any, max(n.seeds, f.seeds), max(n.sensors, f.sensors), n.hearts or f.hearts,
                 n.regions | f.regions | {first["region"]})
    return n._replace(regions=n.regions - {l["region"], -1})


def strict(l, n):
    """rune_logic strict: an overworld chest or Korok Seed off the plateau needs all four runes, whatever the data says"""
    return n._replace(all=n.all | set(RUNES)) if l["category"] in ("Chest", "Korok") and not l["plateau"] else n
