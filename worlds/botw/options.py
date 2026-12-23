from dataclasses import dataclass

from Options import (Choice, DefaultOnToggle, OptionCounter, OptionGroup, OptionSet, PerGameCommonOptions, Range,
                     StartInventoryPool, Toggle)

from .items import FILLER, TRAPS
from .locations import SHOP_TYPES


# ---- the goal
class Goal(Choice):
    """What wins:
    - calamity_ganon: defeating Calamity Ganon. The sanctum stays sealed until the requirements below are met.
    - divine_beasts: freeing all four Divine Beasts.
    - triforce_hunt: finding enough Triforce Shards, items of the multiworld (see Triforce Shards Required).
    - shrines: clearing enough of the 120 shrines (see Goal Shrines; 0 counts as all of them).
    - memories: recovering the 13 memories of the Camera's photos.
    The requirements below (champion powers, Master Sword, Divine Beasts, shrines) count for every goal."""
    display_name = "Goal"
    option_calamity_ganon = 0
    option_divine_beasts = 1
    option_triforce_hunt = 2
    option_shrines = 3
    option_memories = 4
    default = 0


class GoalShrines(Range):
    """The goal also needs this many of the 120 shrines cleared."""
    display_name = "Goal Shrines"
    range_start = 0
    range_end = 120
    default = 0


class RequiredChampionPowers(Range):
    """How many champion powers (Mipha's Grace, Daruk's Protection, Revali's Gale, Urbosa's Fury) the goal needs from the
    multiworld."""
    display_name = "Required Champion Powers"
    range_start = 0
    range_end = 4
    default = 4


class GoalNeedsMasterSword(Toggle):
    """The goal also needs the Master Sword item."""
    display_name = "Goal Needs Master Sword"


class GoalNeedsDivineBeasts(Toggle):
    """The goal also needs all four Divine Beasts freed."""
    display_name = "Goal Needs Divine Beasts"


class TriforceShardsRequired(Range):
    """Triforce Hunt: how many Triforce Shards win."""
    display_name = "Triforce Shards Required"
    range_start = 1
    range_end = 100
    default = 20


class TriforceShardsExtra(Range):
    """Triforce Hunt: how many more shards than required are in the multiworld, in percent (50: 30 shards for 20
    required)."""
    display_name = "Extra Triforce Shards"
    range_start = 0
    range_end = 200
    default = 50


class MasterSwordHearts(Range):
    """Heart Containers from the multiworld the Master Sword check expects in logic (13 hearts in game = 10 more)."""
    display_name = "Master Sword Hearts"
    range_start = 10  # (the game's own minimum: fewer and logic would expect the sword before the game allows it)
    range_end = 12
    default = 10


# ---- the checks
class Koroks(Range):
    """How many of the 900 Korok Seeds are checks, in percent: 100 (or true) for all, 0 (or false) for none, 25 for 225
    of them, spread evenly over Hyrule. The other Koroks give their own seed, as in the base game."""
    display_name = "Korok Seeds"
    range_start = 0
    range_end = 100
    default = 100


class Chests(Range):
    """How many of the overworld's 1166 treasure chests are checks, in percent: 100 (or true) for all, 0 (or
    false) for none. The other chests hold what they do in the base game."""
    display_name = "Overworld Chests"
    range_start = 0
    range_end = 100
    default = 100


class ShrineChests(DefaultOnToggle):
    """The 174 chests inside shrines are checks (12 more with Randomize Small Keys: the keys' own chests)."""
    display_name = "Shrine Chests"


class DivineBeastChests(DefaultOnToggle):
    """The 35 chests inside the four Divine Beasts are checks."""
    display_name = "Divine Beast Chests"


class Towers(DefaultOnToggle):
    """Activating each of the 15 Sheikah Towers is a check."""
    display_name = "Towers"


class Memories(DefaultOnToggle):
    """Each of the 13 memories remembered at its place is a check."""
    display_name = "Memories"


class Quests(DefaultOnToggle):
    """Main quests, shrine quests and side quests are checks (132)."""
    display_name = "Quests"


class Compendium(Toggle):
    """Each Hyrule Compendium entry photographed is a check (384; 4 more with the DLC, 4 more in Master Mode). In logic
    they need the Camera, from Purah at Locked Mementos."""
    display_name = "Hyrule Compendium"


class BossSanity(Toggle):
    """Defeating each Hinox, Stalnox, Talus and Molduga of the overworld is a check (84; with the DLC, the Molduking and
    the Igneo Talus Titan too)."""
    display_name = "Boss Sanity"


class LocationSanity(Toggle):
    """Discovering each named place on the map (its name appearing on screen the first time) is a check (303; 16 more
    with the DLC)."""
    display_name = "Location Sanity"


class Minigames(Toggle):
    """The 17 minigames (races, archery, snowball bowling...) are checks."""
    display_name = "Minigames"


class Hestu(DefaultOnToggle):
    """Hestu's 35 pouch upgrades and his gift are checks: trading him Korok Seeds sends a check instead of adding a
    slot. Weapon, Bow and Shield Slots come from the multiworld either way, and the Korok Seeds he takes join the pool."""
    display_name = "Hestu"


class HestuMaxPrice(Choice):
    """With Hestu on, the most Korok Seeds he asks for one slot: his dearer trades come down to it, and there are that many
    fewer seeds to find. All of his trades take 441 seeds at his own prices (55 for the dearest), 253 with 10 at most, 147
    with 5, 35 with 1. The game shows the new prices."""
    display_name = "Hestu's Highest Price"
    option_1 = 1
    option_2 = 2
    option_3 = 3
    option_4 = 4
    option_5 = 5
    option_8 = 8
    option_10 = 10
    option_12 = 12
    option_15 = 15
    option_17 = 17
    option_20 = 20
    option_25 = 25
    option_35 = 35
    option_45 = 45
    option_55 = 55
    default = 55


class KorokSeedsPerItem(Choice):
    """With Hestu on, how many Korok Seeds each Korok Seed item of the multiworld gives. More of them leave more room for
    other items: Hestu's 441 seeds take 441 items one by one, 45 by tens. When there are too few checks for the seeds,
    they come in bigger handfuls than asked."""
    display_name = "Korok Seeds per Item"
    option_1 = 1
    option_3 = 3
    option_5 = 5
    option_10 = 10
    default = 1


class DLC(Toggle):
    """What the Expansion Pass adds is checks too: the EX quests and their 26 chests, the Trial of the Sword, the
    Champions' Ballad's quests and 16 shrines. In logic the Trial and the Ballad need the four Divine Beasts freed and all
    four champion powers."""
    display_name = "DLC"


class MasterMode(Toggle):
    """You play Master Mode: the 117 overworld chests that only exist there are checks too."""
    display_name = "Master Mode"


class ShopSanity(Toggle):
    """Every slot of Hyrule's shops is a check (331; see Shop Types): town stores, armor shops, traveling merchants, Beedle
    at every stable, Kilton, the Akkala lab's Ancient Oven. Each sells one item of the multiworld, once; the game shows
    what it is and whose."""
    display_name = "Shop Sanity"


class ShopTypes(OptionSet):
    """With Shop Sanity on, which shops' slots are checks: "Town Shops" (134: the stores of the villages, Gerudo Town,
    Kara Kara Bazaar, Tarrey Town, Korok Forest), "Beedle" (79, at every stable), "Traveling Merchants" (95: the merchants
    on the roads and at ruins and bridges; they come and go, so they can be hard to find), "Kilton and Tech Labs" (23:
    Kilton and the Ancient Oven at the Akkala lab). A slot that isn't a check sells its own good from the start."""
    display_name = "Shop Types"
    valid_keys = frozenset(SHOP_TYPES)
    default = frozenset(SHOP_TYPES) - {"Traveling Merchants"}


# ---- how the world opens
class RandomizeRunesParaglider(DefaultOnToggle):
    """Remote Bombs, Magnesis, Stasis, Cryonis and the Paraglider are items in the multiworld. Off: each Great Plateau
    shrine's terminal gives its rune and the old man the Paraglider, as in the base game (the rune upgrades and the
    Sheikah Sensor stay in the multiworld)."""
    display_name = "Randomize Runes and Paraglider"


class EarlyParaglider(Choice):
    """Link can't leave the Great Plateau before the Paraglider. Where it can be, when it's randomized:
    - anywhere: wherever logic allows, however late another world gives it
    - early: in a check someone can reach from the start
    - early_own_world: in one of your own checks on the Great Plateau"""
    display_name = "Early Paraglider"
    option_anywhere = 0
    option_early = 1
    option_early_own_world = 2
    default = 1


class RandomizeSmallKeys(Toggle):
    """The small keys of the 13 shrines with a locked door are items in the multiworld, and the chests that held them
    are checks. Off: opening that chest gives the key, as in the base game."""
    display_name = "Randomize Small Keys"


class RuneLogic(Choice):
    """How logic decides what overworld chests and Korok Seeds off the Great Plateau need. Precise: each one's own
    needs (map data, checked against IGN's Korok guide, and the game's own buried chests and bombable walls). Strict:
    all four runes (Remote Bombs, Magnesis, Stasis, Cryonis) for every one, in case one needs a rune logic doesn't
    expect."""
    display_name = "Rune Logic"
    option_strict = 0
    option_precise = 1
    default = 1


class RegionLock(Toggle):
    """Hyrule opens region by region (the areas of its 15 Sheikah Towers), from the Great Plateau: each region's map
    comes from the multiworld (14 Map items) and opens it. A locked region is hidden in thick fog, and Link is sent
    back if he steps into it."""
    display_name = "Region Lock"


class StartingRegions(Range):
    """With Region Lock on, how many regions are open from the start, besides the Great Plateau. Link can get to each of them
    from the plateau, straight or through the others: none is cut off by a locked region."""
    display_name = "Starting Regions"
    range_start = 1
    range_end = 13
    default = 1


class StableRumors(OptionSet):
    """The Rumor Mill books tell rumors of this seed, before their own text. There are 11: one in nine of the 15 stables
    (Rito, Outskirt, Wetland, East Akkala, Lakeside, Woodland, South Akkala, Riverside, Highland), one in Kakariko Village
    and one at Kara Kara Bazaar. Each gives one hint: exactly where one of your items is, in any world (it is noted as a
    hint in the multiworld), or, every third book you read, who gives a long quest. Reading is free, a book never tells
    what you already know, and says so when there is nothing left to tell. What they tell of (none: the books only have
    their own text):
    - Key Items: the runes, the champion powers, the Master Sword and whatever else opens the way (not the Paraglider)
    - Equipment: the armor, the weapons, the bows, the shields and the horse gear
    - Region Maps: the maps that open the regions (off by itself with Region Lock off)
    - Long Quests: who gives a long quest, and where, those that hold something useful first (off by itself with Quests
      off)"""
    display_name = "Stable Rumors"
    valid_keys = ("Key Items", "Equipment", "Region Maps", "Long Quests")
    default = frozenset(valid_keys)


# ---- filler and traps
class FillerWeights(OptionCounter):
    """What the filler is made of: how often each kind comes up, compared with the others (0: never). Korok Seeds only
    count with Hestu off (all the seeds his trades take are in the multiworld otherwise)."""
    display_name = "Filler Weights"
    valid_keys = tuple(FILLER)
    min = 0
    max = 1000
    default = {"Arrows": 10, "Rupees": 12, "Recovery": 5, "Gems": 10, "Monster Parts": 15, "Ingredients": 20,
               "Weapons": 14, "Bows": 4, "Shields": 4, "Korok Seeds": 6}


class TrapPercentage(Range):
    """Share of the filler that is traps, each announced by the game's own banner: Thunderstorm, Blizzard, Downpour (that
    weather for 2 minutes), Midnight (jumps to night), No Warping, No Saving, Hunger (the game's own prohibitions, 90
    seconds), Ouch (half your hearts, never the last quarter), Rupee Drain (50 rupees), Warp (to a random stable),
    Heat, Cold (1 minute: they hurt), Fire (you catch fire, as on Death Mountain: 8 seconds), Fog, Darkness (2
    minutes), Thief (a weapon, bow or shield you aren't holding), Blood Moon (the game's own: midnight comes, the red
    moon rises and every monster slain returns). The environment traps work on the overworld only."""
    display_name = "Trap Percentage"
    range_start = 0
    range_end = 50
    default = 5


class TrapWeights(OptionCounter):
    """Which traps: how often each comes up, compared with the others (0: never)."""
    display_name = "Trap Weights"
    valid_keys = tuple(TRAPS)
    min = 0
    max = 1000
    default = {trap: 1 for trap in TRAPS}


@dataclass
class BotWOptions(PerGameCommonOptions):
    goal: Goal
    goal_shrines: GoalShrines
    required_champion_powers: RequiredChampionPowers
    goal_needs_master_sword: GoalNeedsMasterSword
    goal_needs_divine_beasts: GoalNeedsDivineBeasts
    triforce_shards_required: TriforceShardsRequired
    triforce_shards_extra: TriforceShardsExtra
    master_sword_hearts: MasterSwordHearts
    koroks: Koroks
    chests: Chests
    shrine_chests: ShrineChests
    divine_beast_chests: DivineBeastChests
    towers: Towers
    memories: Memories
    quests: Quests
    minigames: Minigames
    compendium: Compendium
    boss_sanity: BossSanity
    location_sanity: LocationSanity
    hestu: Hestu
    hestu_max_price: HestuMaxPrice
    korok_seeds_per_item: KorokSeedsPerItem
    dlc: DLC
    master_mode: MasterMode
    shop_sanity: ShopSanity
    shop_types: ShopTypes
    randomize_runes_paraglider: RandomizeRunesParaglider
    early_paraglider: EarlyParaglider
    randomize_small_keys: RandomizeSmallKeys
    rune_logic: RuneLogic
    region_lock: RegionLock
    starting_regions: StartingRegions
    stable_rumors: StableRumors
    filler_weights: FillerWeights
    trap_percentage: TrapPercentage
    trap_weights: TrapWeights
    start_inventory_from_pool: StartInventoryPool


OWN_OPTIONS = tuple(BotWOptions.__annotations__)[:-1]  # (this world's own: slot data holds them, for the trackers)

GROUPS = [
    OptionGroup("Goal", [Goal, GoalShrines, RequiredChampionPowers, GoalNeedsMasterSword, GoalNeedsDivineBeasts,
                         TriforceShardsRequired, TriforceShardsExtra]),
    OptionGroup("Checks", [Koroks, Chests, ShrineChests, DivineBeastChests, Towers, Memories, Quests, Hestu,
                           HestuMaxPrice, KorokSeedsPerItem, Minigames, Compendium, BossSanity, LocationSanity, DLC, MasterMode]),
    OptionGroup("Shops", [ShopSanity, ShopTypes]),
    OptionGroup("World and Logic", [RandomizeRunesParaglider, EarlyParaglider, RandomizeSmallKeys, RegionLock,
                                    StartingRegions, RuneLogic, MasterSwordHearts, StableRumors]),
    OptionGroup("Filler and Traps", [FillerWeights, TrapPercentage, TrapWeights]),
]

PRESETS = {
    # (536 checks: shrines and Divine Beasts with their chests, towers, memories, quests, Hestu)
    "Short": {"koroks": 0, "chests": 0, "korok_seeds_per_item": 10, "required_champion_powers": 2},
    # (about 1,050: a quarter of Hyrule's Koroks and overworld chests too)
    "Medium": {"koroks": 25, "chests": 25, "korok_seeds_per_item": 5},
    # (every check there is: 3,959)
    "Everything": {"minigames": True, "compendium": True, "boss_sanity": True, "location_sanity": True, "dlc": True,
                   "master_mode": True, "shop_sanity": True, "shop_types": SHOP_TYPES, "randomize_small_keys": True},
    "Region by Region": {"region_lock": True, "koroks": 50, "chests": 50, "korok_seeds_per_item": 5,
                         "randomize_small_keys": True},
    "Triforce Hunt": {"goal": "triforce_hunt", "required_champion_powers": 0, "koroks": 25, "chests": 50,
                      "korok_seeds_per_item": 10},
    "Shrine Rush": {"goal": "shrines", "goal_shrines": 40, "required_champion_powers": 0, "koroks": 0, "chests": 0,
                    "korok_seeds_per_item": 10},
}
