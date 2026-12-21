from dataclasses import dataclass

from Options import Choice, DefaultOnToggle, OptionSet, PerGameCommonOptions, Range, Toggle


class Goal(Choice):
    """What wins: defeating Calamity Ganon, or freeing all four Divine Beasts (Ganon's fight then wins nothing more).
    The requirements below count for either."""
    display_name = "Goal"
    option_calamity_ganon = 0
    option_divine_beasts = 1
    default = 0


class GoalShrines(Range):
    """The goal also needs this many of the 120 shrines cleared."""
    display_name = "Goal Shrines"
    range_start = 0
    range_end = 120
    default = 0


class RequiredChampionPowers(Range):
    """How many champion powers (Mipha's Grace, Daruk's Protection, Revali's Gale, Urbosa's Fury) you need from the
    multiworld before defeating Calamity Ganon counts as your goal."""
    display_name = "Required Champion Powers"
    range_start = 0
    range_end = 4
    default = 4


class GoalNeedsMasterSword(Toggle):
    """The goal also needs the Master Sword item."""
    display_name = "Goal Needs Master Sword"


class GoalNeedsDivineBeasts(Toggle):
    """The goal also needs all four Divine Beasts freed. The sanctum stays sealed until the goal's requirements are met."""
    display_name = "Goal Needs Divine Beasts"


class MasterSwordHearts(Range):
    """Heart Containers from the multiworld the Master Sword check expects in logic (13 hearts in game = 10 more)."""
    display_name = "Master Sword Hearts"
    range_start = 10  # (the game's own minimum: fewer and logic would expect the sword before the game allows it)
    range_end = 12
    default = 10


class Koroks(DefaultOnToggle):
    """The 900 Korok Seeds are checks."""
    display_name = "Korok Seeds"


class Chests(DefaultOnToggle):
    """Overworld treasure chests are checks (about 1300)."""
    display_name = "Overworld Chests"


class ShrineChests(DefaultOnToggle):
    """Chests inside shrines are checks."""
    display_name = "Shrine Chests"


class DivineBeastChests(DefaultOnToggle):
    """Chests inside the four Divine Beasts are checks."""
    display_name = "Divine Beast Chests"


class Towers(DefaultOnToggle):
    """Activating each Sheikah Tower is a check."""
    display_name = "Towers"


class Memories(DefaultOnToggle):
    """Each memory remembered at its place is a check."""
    display_name = "Memories"


class Quests(DefaultOnToggle):
    """Main quests, shrine quests and side quests are checks."""
    display_name = "Quests"


class Compendium(Toggle):
    """Each Hyrule Compendium entry photographed is a check (388; 4 more with the Champions' Ballad). In logic they
    need the Camera, from Purah at Locked Mementos."""
    display_name = "Hyrule Compendium"


class BossSanity(Toggle):
    """Defeating each Hinox, Stalnox, Talus and Molduga of the overworld is a check (84; the Champions' Ballad's
    Molduking and Igneo Talus Titan too)."""
    display_name = "Boss Sanity"


class LocationSanity(Toggle):
    """Discovering each named place on the map (its name appearing on screen the first time) is a check (303; 16 more
    with the Champions' Ballad)."""
    display_name = "Location Sanity"


class Minigames(Toggle):
    """Minigames (races, archery, Snowling bowling...) are checks."""
    display_name = "Minigames"


class Hestu(DefaultOnToggle):
    """Hestu's 35 pouch upgrades and his gift are checks: trading him Korok Seeds sends a check instead of adding a
    slot. Weapon, Bow and Shield Slots come from the multiworld either way, and 441 Korok Seeds join the pool."""
    display_name = "Hestu"


class DLC(Toggle):
    """The Champions' Ballad shrines and quests are checks (needs DLC 2). In logic they need all four champion powers."""
    display_name = "Champions' Ballad"


class RegionLock(Toggle):
    """Hyrule opens region by region (the areas of its 15 Sheikah Towers), from the Great Plateau: each region's map
    comes from the multiworld (14 Map items) and opens it. A locked region is hidden in thick fog, and Link is sent
    back if he steps into it."""
    display_name = "Region Lock"


class ShopSanity(Toggle):
    """Every shop slot in Hyrule is a check (about 450): the first time you buy each thing a shopkeeper sells - town
    stores, armor shops, traveling merchants, Beedle at every stable, Kilton, the Akkala lab's Ancient Oven. You still get
    what you bought."""
    display_name = "Shop Sanity"


class ShopTypes(OptionSet):
    """With Shop Sanity on, which shops' slots are checks: "Town Shops" (the stores of the villages, Gerudo Town, Kara
    Kara Bazaar, Tarrey Town, Korok Forest), "Beedle" (at every stable), "Traveling Merchants" (the merchants on the
    roads and at ruins and bridges: they come and go, so their slots can be hard to find), "Kilton and Tech Labs"
    (Kilton and the Ancient Oven at the Akkala lab). A slot that isn't a check sells its own good from the start."""
    display_name = "Shop Types"
    valid_keys = {"Town Shops", "Beedle", "Traveling Merchants", "Kilton and Tech Labs"}
    default = frozenset({"Town Shops", "Beedle", "Kilton and Tech Labs"})


class RuneLogic(Choice):
    """How logic decides what overworld chests and Korok Seeds off the Great Plateau need. Precise: each one's own
    needs (map data, checked against IGN's Korok guide, and the game's own buried chests and bombable walls). Strict:
    all four runes (Remote Bombs, Magnesis, Stasis, Cryonis) for every one, in case one needs a rune logic doesn't
    expect."""
    display_name = "Rune Logic"
    option_strict = 0
    option_precise = 1
    default = 1


class MasterMode(Toggle):
    """You play Master Mode: its 117 chests that only exist there (on the overworld) are checks too."""
    display_name = "Master Mode"


class RandomizeSmallKeys(Toggle):
    """The small keys of the 13 shrines with a locked door are items in the multiworld, and the chests that held them
    are checks. Off: opening that chest gives the key, as in the base game."""
    display_name = "Randomize Small Keys"


class RandomizeRunesParaglider(DefaultOnToggle):
    """Remote Bombs, Magnesis, Stasis, Cryonis and the Paraglider are items in the multiworld. Off: each Great Plateau
    shrine's terminal gives its rune and the old man the Paraglider, as in the base game (the rune upgrades and the
    Sheikah Sensor stay in the multiworld)."""
    display_name = "Randomize Runes and Paraglider"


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


class DeathLinkRevivals(DefaultOnToggle):
    """With DeathLink (turned on in Savage Wind's Options > Archipelago): whether Mipha's Grace and fairies can save Link
    from a death another player sends, as from any other death. Off: they can't, as when the Yiga catch Link in their
    hideout."""
    display_name = "DeathLink Revivals"


@dataclass
class BotWOptions(PerGameCommonOptions):
    goal: Goal
    goal_shrines: GoalShrines
    required_champion_powers: RequiredChampionPowers
    goal_needs_master_sword: GoalNeedsMasterSword
    goal_needs_divine_beasts: GoalNeedsDivineBeasts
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
    dlc: DLC
    master_mode: MasterMode
    shop_sanity: ShopSanity
    shop_types: ShopTypes
    rune_logic: RuneLogic
    region_lock: RegionLock
    randomize_small_keys: RandomizeSmallKeys
    randomize_runes_paraglider: RandomizeRunesParaglider
    trap_percentage: TrapPercentage
    death_link_revivals: DeathLinkRevivals
