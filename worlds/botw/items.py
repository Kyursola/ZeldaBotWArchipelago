"""Every item: its kind, what the game does as it arrives, how many a seed has. Plain data, no Archipelago import: the
world (__init__.py) and the tools (tools/world.py) read the same table.

What an item does is a list of actions, carried out in order by Savage Wind's client (runtime/ui/ap_play.mm); the room's slot
data holds them, so a new item needs no new game build:
    "<actor> <count>"               into the pouch
    "givekey <actor> <count>"       a key item, a champion power, the Master Sword
    "!demo <n>"                     the game's own item-get scene, which gives the item itself (SCENES below): what
                                    follows it is for a game without the overlay
    "!msg <n>"                      the game's own banner (BANNERS below), then what follows
    "!set|!add|!addf <flag> <v>"    live gamedata: a yes/no, a whole number, a decimal one
    "!trap <kind>"                  a trap
    "@<k> <action>"                 only for the k-th copy received (progressive items)
"""
from typing import NamedTuple

GAME = "Breath of the Wild Savage Wind"
ITEM_BASE = 7_377_000_000


class ItemData(NamedTuple):
    kind: str  # an ItemClassification's name
    gives: tuple  # its actions
    copies: "int | None"  # in every seed that has it (None: filler and traps, drawn by weight)
    weight: int = 1  # among the filler of its group


def _progression(*gives, copies=1, kind="progression"):
    return ItemData(kind, gives, copies)


def _minor(*gives, copies=None):
    """progression by the hundred, each one of little worth"""
    return ItemData("progression_deprioritized_skip_balancing", gives, copies)


def _useful(*gives, copies=1):
    return ItemData("useful", gives, copies)


def _filler(*gives, weight=1, copies=None):
    return ItemData("filler", gives, copies, weight)


def _trap(kind):
    return ItemData("trap", (f"!trap {kind}",), None)


def _all_filler(table):
    return {name: _filler(give) for name, give in table.items()}


REGION_NAMES = ["Hebra", "Tabantha", "Gerudo", "Wasteland", "Woodland", "Central", "Great Plateau", "Dueling Peaks",
                "Lake", "Eldin", "Akkala", "Lanayru", "Hateno", "Faron", "Ridgeland"]  # (data/regions.json's order)

# the 13 shrines whose locked door needs the small key in one of their chests (randomize_small_keys): the key Link
# holds there is a saved flag of that shrine's (data/locations.json "small_key")
SMALL_KEYS = {"Tah Muhl": "000", "Kay Noh": "010", "Voo Lota": "012", "Toto Sah": "015", "Rok Uwog": "018",
              "Shae Mo'sah": "026", "Rota Ooh": "027", "Kah Yah": "034", "Kah Okeo": "059", "Shoda Sah": "061",
              "Sha Gehma": "062", "Qua Raym": "067", "Ruvo Korbah": "135"}

# APPEND ONLY: an item's id is its place in this table, a reorder breaks the seeds being played
ITEMS = {
    # ---- the champion powers; the second copy is the Champions' Ballad's "+" (with the DLC)
    "Progressive Mipha's Grace": _progression(
        "@1 !demo 1", "@1 givekey Obj_HeroSoul_Zora 1", "@2 !demo 21", "@2 givekey Obj_DLC_HeroSoul_Zora 1", copies=2),
    "Progressive Daruk's Protection": _progression(
        "@1 !demo 3", "@1 givekey Obj_HeroSoul_Goron 1", "@2 !demo 23", "@2 givekey Obj_DLC_HeroSoul_Goron 1", copies=2),
    "Progressive Revali's Gale": _progression(
        "@1 !demo 2", "@1 givekey Obj_HeroSoul_Rito 1", "@2 !demo 22", "@2 givekey Obj_DLC_HeroSoul_Rito 1", copies=2),
    "Progressive Urbosa's Fury": _progression(
        "@1 !demo 4", "@1 givekey Obj_HeroSoul_Gerudo 1", "@2 !demo 24", "@2 givekey Obj_DLC_HeroSoul_Gerudo 1", copies=2),
    # the sword, then what each Trial of the Sword adds (Beginning, Middle, Final: +10 power each, the last one awakens
    # it for good); 4 copies with the DLC, else 1
    "Progressive Master Sword": _progression(
        "@1 !demo 7", "@1 givekey Weapon_Sword_070 1",
        "@2 !add MasterSword_Add_Power 10", "@3 !add MasterSword_Add_Power 10",
        "@4 !add MasterSword_Add_Power 10", "@4 !set Open_MasterSword_FullPower 1", copies=4),
    # ---- the pool of every seed
    "Heart Container": _progression("!demo 5", "!add MaxHartValue 4", "!add CurrentHart 4", copies=12),
    "Stamina Vessel": _useful("!demo 6", "!addf StaminaMax 200", copies=10),
    "Spirit Orb": _useful("!demo 8", "givekey Obj_DungeonClearSeal 1", copies=20),
    "Hylian Shield": _useful("Weapon_Shield_030 1"),
    "Travel Medallion": _useful("!demo 10", "givekey Obj_WarpDLC 1"),  # (DLC_ONLY)
    "Climbing Gear Set": _useful("Armor_014_Head 1", "Armor_014_Upper 1", "Armor_014_Lower 1"),
    "Rubber Armor Set": _useful("Armor_046_Head 1", "Armor_046_Upper 1", "Armor_046_Lower 1"),
    "Barbarian Armor Set": _useful("Armor_048_Head 1", "Armor_048_Upper 1", "Armor_048_Lower 1"),
    "Zora Armor": _progression("Armor_006_Upper 1"),  # (waterfalls: Dagah Keek, Mah Eliya...)
    "Snowquill Set": _useful("Armor_009_Head 1", "Armor_009_Upper 1", "Armor_009_Lower 1"),
    "Flamebreaker Set": _progression("Armor_011_Head 1", "Armor_011_Upper 1", "Armor_011_Lower 1"),
    "Royal Claymore": _useful("Weapon_Lsword_024 1"),
    "Savage Lynel Sword": _useful("Weapon_Sword_018 1"),
    "Savage Lynel Bow": _useful("Weapon_Bow_032 1"),
    "Great Eagle Bow": _useful("Weapon_Bow_028 1"),
    "Ancient Bladesaw": _useful("Weapon_Lsword_023 1"),
    "Guardian Sword++": _useful("Weapon_Sword_015 1"),
    "Lightscale Trident": _useful("Weapon_Spear_050 1"),
    "Scimitar of the Seven": _useful("Weapon_Sword_052 1"),
    "Boulder Breaker": _useful("Weapon_Lsword_054 1"),
    "Daybreaker": _useful("Weapon_Shield_037 1"),
    "Ancient Arrows x5": _useful("AncientArrow 5", copies=3),
    # ---- filler
    "Arrows x10": _filler("NormalArrow 10", weight=3),
    "Korok Seed": _minor("!demo 9", "givekey Obj_KorokNuts 1"),
    **_all_filler({
        "Fire Arrows x5": "FireArrow 5", "Ice Arrows x5": "IceArrow 5", "Shock Arrows x5": "ElectricArrow 5",
        "Bomb Arrows x5": "BombArrow_A 5", "Diamond": "Item_Ore_A 1", "Ruby": "Item_Ore_B 1", "Sapphire": "Item_Ore_C 1",
        "Topaz": "Item_Ore_D 1", "Opal x3": "Item_Ore_E 3", "Amber x5": "Item_Ore_F 5", "Star Fragment": "Item_Ore_J 1",
        "Lynel Guts": "Item_Enemy_14 1", "Ancient Core": "Item_Enemy_30 1", "Hearty Durian x3": "Item_Fruit_D 3",
        "Big Hearty Truffle x2": "Item_Mushroom_N 2", "Endura Carrot x2": "Item_PlantGet_Q 2",
        "Mighty Bananas x5": "Item_Fruit_H 5", "Silent Princess x3": "Item_PlantGet_J 3", "Wood": "Obj_FireWoodBundle 1",
        "Royal Guard's Sword": "Weapon_Sword_047 1", "Ancient Screw x3": "Item_Enemy_27 3"}),
    "Thunderstorm Trap": _trap("thunderstorm"),
    "Midnight Trap": _trap("midnight"),
    # ---- what quests and minigames used to give (tools/quest_rewards.py: they give the Archipelago Item)
    "Thunder Helm": _progression("!demo 11", "Armor_115_Head 1"),  # (boarding Vah Naboris)
    "500 Rupees": _filler("!add CurrentRupee 500", copies=1),  # The Jewel Trade
    "Blizzard Rod": _useful("!demo 12", "Weapon_Sword_049 1"),  # Snowling bowling
    # (horse gear isn't a pouch item: only the item-get scene can give it)
    "Extravagant Bridle": _useful("!demo 13"),  # the horse race
    "Extravagant Saddle": _useful("!demo 14"),
    "Knight's Bridle": _useful("!demo 15"),  # horseback archery
    "Knight's Saddle": _useful("!demo 16"),
    "Royal Shield": _useful("!demo 17", "Weapon_Shield_022 1"),  # shield surfing
    # a camp chest held them: The Priceless Maracas, and with it Hestu's pouch upgrades, needs them
    "Hestu's Maracas": _progression("!demo 18", "givekey Obj_Maracas 1"),
    # what Hestu's trades used to add (his trades send checks instead)
    "Weapon Slot": _useful("!add WeaponPorchStockNum 1", copies=11),
    "Bow Slot": _useful("!add BowPorchStockNum 1", copies=8),
    "Shield Slot": _useful("!add ShieldPorchStockNum 1", copies=16),
    "Hestu's Gift": _filler("!demo 19", "givekey Obj_ProofKorok 1", copies=1),
    # the old man's gift on the Great Plateau: without it Link can't leave the plateau
    "Paraglider": _progression("!demo 20", "givekey PlayerStole2 1"),
    # ---- the runes (the Great Plateau's terminals and Purah no longer give them); the second copy is the rune's "+"
    "Progressive Remote Bomb": _progression(
        "@1 !demo 25", "@1 !set IsGet_Obj_RemoteBomb 1", "@2 !demo 26", "@2 !set IsGet_Obj_RemoteBombLv2 1", copies=2),
    "Progressive Stasis": _progression(
        "@1 !demo 27", "@1 !set IsGet_Obj_StopTimer 1", "@2 !demo 28", "@2 !set IsGet_Obj_StopTimerLv2 1", copies=2),
    "Progressive Sheikah Sensor": _progression(
        "@1 !set IsStart_Obj_SheikSensor 1", "@1 !demo 29", "@1 !set IsGet_Obj_SheikSensor 1",
        "@2 !demo 30", "@2 !set IsGet_Obj_SheikSensorLv2 1", copies=2),
    "Magnesis": _progression("!demo 31", "!set IsGet_Obj_Magnetglove 1"),
    "Cryonis": _progression("!demo 32", "!set IsGet_Obj_IceMaker 1"),
    # ---- region lock: each region's map opens it (AP_Region_<n>, saved; runtime/ap_region.c keeps Link out of the others)
    **{f"{r} Map": _progression(f"!set AP_Region_{i:02d} 1") for i, r in enumerate(REGION_NAMES) if r != "Great Plateau"},
    # ---- more traps, as Waikuteru's randomizer has them: weather, the game's own prohibitions (90 seconds), a hit, a
    # thief, a warp to a random stable; and filler: rupees, a full heal
    "Blizzard Trap": _trap("blizzard"),
    "Downpour Trap": _trap("downpour"),
    "No Warping Trap": _trap("no_warp"),
    "No Saving Trap": _trap("no_save"),
    "Hunger Trap": _trap("no_eat"),
    "Ouch Trap": _trap("ouch"),
    "Rupee Drain Trap": _trap("drain"),
    "Warp Trap": _trap("warp"),
    "Red Rupee": _filler("!add CurrentRupee 20", weight=3),
    "Purple Rupee": _filler("!add CurrentRupee 50", weight=2),
    "Silver Rupee": _filler("!add CurrentRupee 100"),
    "Full Recovery": _filler(weight=2),  # (its banner's event heals: Demo_RecoverPlayerLife)
    # the environment for a while (the game's own weather tags, switched by a flag: tools/give_trigger.py)
    "Heat Trap": _trap("heat"),
    "Cold Trap": _trap("cold"),
    "Fire Trap": _trap("fire"),
    "Fog Trap": _trap("fog"),
    "Darkness Trap": _trap("dark"),
    "Bokoblin Trap": _trap("bokoblins"),  # (ENEMY_TRAPS)
    "Moblin Trap": _trap("moblins"),
    "Lynel Trap": _trap("lynels"),
    "Thief Trap": _trap("thief"),
    "Blood Moon Trap": _trap("bloodmoon"),  # (the game's own: its scene at midnight, every monster slain comes back)
    # (a rune, as the Final Trial gives it: its banner's event downloads it into the Slate - DLC_ONLY)
    "Master Cycle Zero": _useful("!set IsGet_Obj_Motorcycle 1"),
    # Gerudo Town's way in (its guards turn a man away: the town's checks need it)
    "Gerudo Set": _progression("Armor_053_Head 1", "Armor_053_Upper 1", "Armor_053_Lower 1"),
    # ---- the game's raw materials and its ordinary weapons, bows and shields (none unique, from the DLC or a quest)
    **_all_filler({
        "Swift Carrot x3": "Item_PlantGet_M 3", "Hinox Tooth": "Item_Enemy_33 1",
        "Blue Nightshade x3": "Item_PlantGet_I 3", "Tabantha Wheat": "Item_Material_07 1",
        "Hyrule Herb x3": "Item_PlantGet_A 3", "Cool Safflina x3": "Item_PlantGet_E 3",
        "Hylian Rice": "Item_Material_03 1", "Hearty Blueshell Snail x3": "Item_FishGet_K 3",
        "Acorn x3": "Item_Fruit_K 3", "Voltfruit x3": "Item_Fruit_C 3", "Chillfin Trout x3": "Item_FishGet_C 3",
        "Armored Porgy x3": "Item_FishGet_G 3", "Palm Fruit x3": "Item_Fruit_G 3",
        "Shard of Naydra's Horn": "Item_Enemy_52 1", "Luminous Stone x2": "Item_Ore_G 2",
        "Shard of Farosh's Horn": "Item_Enemy_56 1", "Lizalfos Horn x2": "Item_Enemy_03 2",
        "Moblin Fang x2": "Item_Enemy_07 2", "Sunshroom x3": "Item_Mushroom_C 3", "Lynel Hoof x2": "Item_Enemy_13 2",
        "White Chuchu Jelly x2": "Item_Enemy_17 2", "Endura Shroom x3": "Item_Mushroom_O 3",
        "Icy Lizalfos Tail": "Item_Enemy_42 1", "Ice Keese Wing": "Item_Enemy_46 1",
        "Yellow Chuchu Jelly x2": "Item_Enemy_16 2", "Hearty Truffle x3": "Item_Mushroom_F 3",
        "Raw Gourmet Meat x3": "Item_Meat_11 3", "Chillshroom x3": "Item_Mushroom_B 3",
        "Lynel Horn x2": "Item_Enemy_12 2", "Silent Shroom x3": "Item_Mushroom_J 3",
        "Shard of Dinraal's Fang": "Item_Enemy_47 1", "Yellow Lizalfos Tail": "Item_Enemy_43 1",
        "Octo Balloon": "Item_Enemy_57 1", "Farosh's Scale": "Item_Enemy_53 1", "Moblin Horn x2": "Item_Enemy_06 2",
        "Raw Meat x3": "Item_Meat_01 3", "Bokoblin Guts x2": "Item_Enemy_02 2",
        "Fortified Pumpkin x3": "Item_Fruit_J 3", "Sizzlefin Trout x3": "Item_FishGet_J 3",
        "Hydromelon x3": "Item_Fruit_F 3", "Ancient Gear": "Item_Enemy_26 1", "Mighty Porgy x3": "Item_FishGet_F 3",
        "Hearty Bass x3": "Item_FishGet_B 3", "Wildberry x3": "Item_Fruit_B 3", "Armoranth x3": "Item_PlantGet_H 3",
        "Hinox Toenail": "Item_Enemy_32 1", "Electric Safflina x3": "Item_PlantGet_L 3",
        "Goron Spice": "Item_Material_02 1", "Goat Butter": "Item_Material_06 1", "Sanke Carp x3": "Item_FishGet_Z 3",
        "Octorok Tentacle x2": "Item_Enemy_20 2", "Molduga Fin x2": "Item_Enemy_24 2",
        "Voltfin Trout x3": "Item_FishGet_D 3", "Bright-Eyed Crab x3": "Item_InsectGet_Z 3",
        "Chickaloo Tree Nut x3": "Item_Fruit_L 3", "Staminoka Bass x3": "Item_FishGet_L 3",
        "Armored Carp x3": "Item_FishGet_H 3", "Ancient Spring": "Item_Enemy_28 1",
        "Stealthfin Trout x3": "Item_FishGet_X 3", "Bird Egg": "Item_Material_04 1",
        "Hearty Radish x3": "Item_PlantGet_B 3", "Dinraal's Scale": "Item_Enemy_38 1",
        "Warm Safflina x3": "Item_PlantGet_F 3", "Monster Extract": "Item_Material_08 1",
        "Hinox Guts": "Item_Enemy_34 1", "Razorshroom x3": "Item_Mushroom_L 3", "Red Lizalfos Tail": "Item_Enemy_41 1",
        "Electric Keese Wing": "Item_Enemy_45 1", "Keese Wing x2": "Item_Enemy_18 2",
        "Zapshroom x3": "Item_Mushroom_H 3", "Naydra's Scale": "Item_Enemy_49 1", "Bokoblin Horn x2": "Item_Enemy_00 2",
        "Rock Salt x2": "Item_Ore_H 2", "Raw Bird Thigh x3": "Item_Meat_07 3", "Lizalfos Talon x2": "Item_Enemy_04 2",
        "Rushroom x3": "Item_MushroomGet_D 3", "Shard of Naydra's Fang": "Item_Enemy_51 1",
        "Shard of Farosh's Fang": "Item_Enemy_55 1", "Moblin Guts x2": "Item_Enemy_08 2",
        "Lizalfos Tail x2": "Item_Enemy_05 2", "Raw Prime Meat x3": "Item_Meat_02 3", "Flint x2": "Item_Ore_I 2",
        "Raw Bird Drumstick x3": "Item_Meat_06 3", "Bokoblin Fang x2": "Item_Enemy_01 2",
        "Farosh's Claw": "Item_Enemy_54 1", "Naydra's Claw": "Item_Enemy_50 1", "Keese Eyeball x2": "Item_Enemy_19 2",
        "Fire Keese Wing": "Item_Enemy_44 1", "Chuchu Jelly": "Item_Enemy_40 1", "Ironshroom x3": "Item_Mushroom_M 3",
        "Red Chuchu Jelly x2": "Item_Enemy_15 2", "Hylian Shroom x3": "Item_Mushroom_E 3",
        "Raw Whole Bird x3": "Item_Meat_12 3", "Shard of Dinraal's Horn": "Item_Enemy_48 1",
        "Stamella Shroom x3": "Item_Mushroom_A 3", "Mighty Thistle x3": "Item_PlantGet_G 3",
        "Cane Sugar": "Item_Material_01 1", "Dinraal's Claw": "Item_Enemy_39 1", "Fresh Milk": "Item_Material_05 1",
        "Big Hearty Radish x3": "Item_PlantGet_C 3", "Ironshell Crab x3": "Item_InsectGet_O 3",
        "Swift Violet x3": "Item_PlantGet_O 3", "Razorclaw Crab x3": "Item_InsectGet_K 3",
        "Giant Ancient Core": "Item_Enemy_31 1", "Fleet-Lotus Seeds x3": "Item_Fruit_E 3",
        "Mighty Carp x3": "Item_FishGet_E 3", "Molduga Guts x2": "Item_Enemy_25 2",
        "Octorok Eyeball x2": "Item_Enemy_21 2", "Hyrule Bass x3": "Item_FishGet_A 3", "Apple x3": "Item_Fruit_A 3",
        "Spicy Pepper x3": "Item_Fruit_I 3", "Ancient Shaft": "Item_Enemy_29 1", "Hearty Salmon x3": "Item_FishGet_I 3",
        "Sneaky River Snail x3": "Item_FishGet_M 3",
    }),
    **_all_filler({
        "Vicious Sickle": "Weapon_Sword_053 1", "Goddess Sword": "Weapon_Sword_057 1",
        "Soldier's Broadsword": "Weapon_Sword_002 1", "Dragonbone Boko Club": "Weapon_Sword_006 1",
        "Lynel Sword": "Weapon_Sword_016 1", "Demon Carver": "Weapon_Sword_073 1", "Zora Sword": "Weapon_Sword_027 1",
        "Flameblade": "Weapon_Sword_033 1", "Lightning Rod": "Weapon_Sword_062 1",
        "Mighty Lynel Sword": "Weapon_Sword_017 1", "Lizal Boomerang": "Weapon_Sword_007 1",
        "Knight's Broadsword": "Weapon_Sword_003 1", "Spring-Loaded Hammer": "Weapon_Sword_040 1",
        "Bokoblin Arm": "Weapon_Sword_019 1", "Meteor Rod": "Weapon_Sword_048 1",
        "Traveler's Sword": "Weapon_Sword_001 1", "Sword": "Weapon_Sword_058 1",
        "Spiked Boko Club": "Weapon_Sword_005 1", "Thunderstorm Rod": "Weapon_Sword_050 1",
        "Lizal Tri-Boomerang": "Weapon_Sword_009 1", "Forest Dweller's Sword": "Weapon_Sword_025 1",
        "Gerudo Scimitar": "Weapon_Sword_029 1", "Fire Rod": "Weapon_Sword_060 1",
        "Feathered Edge": "Weapon_Sword_031 1", "Thunderblade": "Weapon_Sword_035 1", "Ice Rod": "Weapon_Sword_061 1",
        "Frostblade": "Weapon_Sword_034 1", "Moonlight Scimitar": "Weapon_Sword_030 1",
        "Royal Broadsword": "Weapon_Sword_024 1", "Lizalfos Arm": "Weapon_Sword_020 1",
        "Boko Club": "Weapon_Sword_004 1", "Lizal Forked Boomerang": "Weapon_Sword_008 1",
        "Boomerang": "Weapon_Sword_051 1", "Eightfold Blade": "Weapon_Sword_041 1",
    }),
    **_all_filler({
        "Boko Bat": "Weapon_Lsword_004 1", "Giant Boomerang": "Weapon_Lsword_051 1",
        "Edge of Duality": "Weapon_Lsword_055 1", "Eightfold Longblade": "Weapon_Lsword_041 1",
        "Moblin Club": "Weapon_Lsword_010 1", "Boat Oar": "Weapon_Lsword_038 1", "Double Axe": "Weapon_Lsword_030 1",
        "Great Frostblade": "Weapon_Lsword_034 1", "Windcleaver": "Weapon_Lsword_074 1",
        "Golden Claymore": "Weapon_Lsword_029 1", "Great Thunderblade": "Weapon_Lsword_035 1",
        "Iron Sledgehammer": "Weapon_Lsword_031 1", "Moblin Arm": "Weapon_Lsword_019 1",
        "Spiked Moblin Club": "Weapon_Lsword_011 1", "Spiked Boko Bat": "Weapon_Lsword_005 1",
        "Traveler's Claymore": "Weapon_Lsword_001 1", "Mighty Lynel Crusher": "Weapon_Lsword_017 1",
        "Knight's Claymore": "Weapon_Lsword_003 1", "Silver Longsword": "Weapon_Lsword_027 1",
        "Great Flameblade": "Weapon_Lsword_033 1", "Stone Smasher": "Weapon_Lsword_037 1",
        "Cobble Crusher": "Weapon_Lsword_036 1", "Dragonbone Boko Bat": "Weapon_Lsword_006 1",
        "Soldier's Claymore": "Weapon_Lsword_002 1", "Lynel Crusher": "Weapon_Lsword_016 1",
        "Dragonbone Moblin Club": "Weapon_Lsword_012 1",
    }),
    **_all_filler({
        "Fishing Harpoon": "Weapon_Spear_038 1", "Throwing Spear": "Weapon_Spear_030 1",
        "Frostspear": "Weapon_Spear_034 1", "Royal Halberd": "Weapon_Spear_024 1",
        "Silverscale Spear": "Weapon_Spear_028 1", "Boko Spear": "Weapon_Spear_004 1",
        "Enhanced Lizal Spear": "Weapon_Spear_008 1", "Moblin Spear": "Weapon_Spear_010 1",
        "Spiked Moblin Spear": "Weapon_Spear_011 1", "Spiked Boko Spear": "Weapon_Spear_005 1",
        "Traveler's Spear": "Weapon_Spear_001 1", "Forked Lizal Spear": "Weapon_Spear_009 1",
        "Forest Dweller's Spear": "Weapon_Spear_025 1", "Gerudo Spear": "Weapon_Spear_029 1",
        "Thunderspear": "Weapon_Spear_035 1", "Drillshaft": "Weapon_Spear_031 1", "Zora Spear": "Weapon_Spear_027 1",
        "Flamespear": "Weapon_Spear_033 1", "Serpentine Spear": "Weapon_Spear_037 1",
        "Mighty Lynel Spear": "Weapon_Spear_017 1", "Knight's Halberd": "Weapon_Spear_003 1",
        "Lizal Spear": "Weapon_Spear_007 1", "Dragonbone Boko Spear": "Weapon_Spear_006 1",
        "Soldier's Spear": "Weapon_Spear_002 1", "Lynel Spear": "Weapon_Spear_016 1",
        "Dragonbone Moblin Spear": "Weapon_Spear_012 1", "Feathered Spear": "Weapon_Spear_032 1",
    }),
    **_all_filler({
        "Mighty Lynel Bow": "Weapon_Bow_026 1", "Royal Bow": "Weapon_Bow_036 1", "Swallow Bow": "Weapon_Bow_016 1",
        "Lizal Bow": "Weapon_Bow_006 1", "Soldier's Bow": "Weapon_Bow_002 1", "Spiked Boko Bow": "Weapon_Bow_003 1",
        "Forest Dweller's Bow": "Weapon_Bow_013 1", "Falcon Bow": "Weapon_Bow_017 1",
        "Dragon Bone Boko Bow": "Weapon_Bow_027 1", "Knight's Bow": "Weapon_Bow_035 1", "Lynel Bow": "Weapon_Bow_009 1",
        "Traveler's Bow": "Weapon_Bow_001 1", "Golden Bow": "Weapon_Bow_015 1",
        "Strengthened Lizal Bow": "Weapon_Bow_011 1", "Duplex Bow": "Weapon_Bow_040 1",
        "Silver Bow": "Weapon_Bow_014 1", "Boko Bow": "Weapon_Bow_004 1", "Steel Lizal Bow": "Weapon_Bow_030 1",
        "Wooden Bow": "Weapon_Bow_038 1",
    }),
    **_all_filler({
        "Reinforced Lizal Shield": "Weapon_Shield_008 1", "Boko Shield": "Weapon_Shield_004 1",
        "Emblazoned Shield": "Weapon_Shield_034 1", "Silver Shield": "Weapon_Shield_025 1",
        "Hunter's Shield": "Weapon_Shield_031 1", "Traveler's Shield": "Weapon_Shield_035 1",
        "Steel Lizal Shield": "Weapon_Shield_009 1", "Wooden Shield": "Weapon_Shield_001 1",
        "Spiked Boko Shield": "Weapon_Shield_005 1", "Kite Shield": "Weapon_Shield_042 1",
        "Mighty Lynel Shield": "Weapon_Shield_017 1", "Lizal Shield": "Weapon_Shield_007 1",
        "Knight's Shield": "Weapon_Shield_003 1", "Forest Dweller's Shield": "Weapon_Shield_023 1",
        "Fisherman's Shield": "Weapon_Shield_032 1", "Radiant Shield": "Weapon_Shield_036 1",
        "Gerudo Shield": "Weapon_Shield_026 1", "Soldier's Shield": "Weapon_Shield_002 1",
        "Dragonbone Boko Shield": "Weapon_Shield_006 1", "Lynel Shield": "Weapon_Shield_016 1",
    }),
    **{f"Small Key ({shrine} Shrine)": _progression(f"!set Dungeon{n}_SmallKey00 1") for shrine, n in SMALL_KEYS.items()},
    # ---- the Triforce Hunt's (the game does nothing with them: the client counts them)
    "Triforce Shard": _minor(copies=0),
    # Korok Seeds by the handful (korok_seeds_per_item): fewer items for as many seeds
    "Korok Seed x3": _minor("givekey Obj_KorokNuts 3", copies=0),
    "Korok Seed x5": _minor("givekey Obj_KorokNuts 5", copies=0),
    "Korok Seed x10": _minor("givekey Obj_KorokNuts 10", copies=0),
    "Gold Rupee": _filler("!add CurrentRupee 300"),
    "Fairy": _filler("Animal_Insect_F 1"),
}

# The game's item-get scenes, by the actor given: "!demo <n>" is the n-th (tools/give_trigger.py makes an event entry for
# each of them, AP_Q<n>, then for each banner)
SCENES = [
    "Obj_HeroSoul_Zora", "Obj_HeroSoul_Rito", "Obj_HeroSoul_Goron", "Obj_HeroSoul_Gerudo", "Obj_HeartUtuwa_A_01",
    "Obj_StaminaUtuwa_A_01", "Weapon_Sword_070", "Obj_DungeonClearSeal", "Obj_KorokNuts", "Obj_WarpDLC",
    # what quests and minigames used to give: the Thunder Helm, the Blizzard Rod, horse gear, the Royal Shield
    "Armor_115_Head", "Weapon_Sword_049", "GameRomHorseReins_05", "GameRomHorseSaddle_05", "GameRomHorseReins_03",
    "GameRomHorseSaddle_03", "Weapon_Shield_022", "Obj_Maracas", "Obj_ProofKorok", "PlayerStole2",
    # the champion powers' "+" (it replaces the power, as the Champions' Ballad does), the runes and theirs
    "Obj_DLC_HeroSoul_Zora", "Obj_DLC_HeroSoul_Rito", "Obj_DLC_HeroSoul_Goron", "Obj_DLC_HeroSoul_Gerudo",
    "Obj_RemoteBomb", "Obj_RemoteBombLv2", "Obj_StopTimer", "Obj_StopTimerLv2", "Obj_SheikSensor", "Obj_SheikSensorLv2",
    "Obj_Magnetglove", "Obj_IceMaker"]
# The game's own banner (its centred message) for items without a scene: "!msg <the scenes + 1 + its place here>" goes
# first. SCENES IS FULL (a new one would move the banners); BANNERS IS APPEND ONLY, as ITEMS: 95 at most
BANNERS = [
    "Hylian Shield", "Climbing Gear Set", "Rubber Armor Set", "Barbarian Armor Set", "Zora Armor", "Snowquill Set",
    "Flamebreaker Set", "Royal Claymore", "Savage Lynel Sword", "Savage Lynel Bow", "Great Eagle Bow",
    "Ancient Bladesaw", "Guardian Sword++", "Lightscale Trident", "Scimitar of the Seven", "Boulder Breaker",
    "Daybreaker", "Ancient Arrows x5", "Arrows x10", "Fire Arrows x5", "Ice Arrows x5", "Shock Arrows x5",
    "Bomb Arrows x5", "Diamond", "Ruby", "Sapphire", "Topaz", "Opal x3", "Amber x5", "Star Fragment", "Lynel Guts",
    "Ancient Core", "Hearty Durian x3", "Big Hearty Truffle x2", "Endura Carrot x2", "Mighty Bananas x5",
    "Silent Princess x3", "Wood", "Royal Guard's Sword", "Ancient Screw x3", "Thunderstorm Trap", "Midnight Trap",
    "500 Rupees", "Weapon Slot", "Bow Slot", "Shield Slot",
    "Hebra Map", "Tabantha Map", "Gerudo Map", "Wasteland Map", "Woodland Map", "Central Map", "Dueling Peaks Map",
    "Lake Map", "Eldin Map", "Akkala Map", "Lanayru Map", "Hateno Map", "Faron Map", "Ridgeland Map",
    "Blizzard Trap", "Downpour Trap", "No Warping Trap", "No Saving Trap", "Hunger Trap", "Ouch Trap",
    "Rupee Drain Trap", "Warp Trap", "Red Rupee", "Purple Rupee", "Silver Rupee", "Full Recovery",
    "Heat Trap", "Cold Trap", "Fire Trap", "Fog Trap", "Darkness Trap", "Bokoblin Trap", "Moblin Trap", "Lynel Trap",
    "Thief Trap", "Blood Moon Trap", "Master Cycle Zero",
    "Gerudo Set", "Triforce Shard", "Korok Seed x3", "Korok Seed x5", "Korok Seed x10", "Gold Rupee", "Fairy",
]
for _i, _name in enumerate(BANNERS):
    ITEMS[_name] = ITEMS[_name]._replace(gives=(f"!msg {len(SCENES) + 1 + _i}", *ITEMS[_name].gives))

ITEM_IDS = {name: ITEM_BASE + i for i, name in enumerate(ITEMS)}

PARAGLIDER = "Paraglider"
MASTER_SWORD = "Progressive Master Sword"
CHAMPION_POWERS = ["Progressive Mipha's Grace", "Progressive Daruk's Protection", "Progressive Revali's Gale",
                   "Progressive Urbosa's Fury"]
RUNES = ["Progressive Remote Bomb", "Magnesis", "Progressive Stasis", "Cryonis"]
MAPS = [f"{r} Map" for r in REGION_NAMES if r != "Great Plateau"]  # (region lock only)
SHARD = "Triforce Shard"
SEED_ITEMS = {1: "Korok Seed", 3: "Korok Seed x3", 5: "Korok Seed x5", 10: "Korok Seed x10"}  # how many seeds: the item
DLC_ONLY = {"Travel Medallion", "Master Cycle Zero"}
DLC_COPIES = {*CHAMPION_POWERS, MASTER_SWORD}  # (their later copies are DLC content)
# The enemy traps are left out of seeds and TrapLink - the overworld's spawns rarely pick them (tested 2026-11-16); the
# Blood Moon Trap took their place. Still defined: item ids and older seeds keep working
ENEMY_TRAPS = {"Bokoblin Trap", "Moblin Trap", "Lynel Trap"}
TRAPS = [n for n, i in ITEMS.items() if i.kind == "trap" and n not in ENEMY_TRAPS]


def group_of(name):
    """the item's group: what filler_weights weighs, and an item group for YAML files and hints"""
    if name in CHAMPION_POWERS:
        return "Champion Powers"
    if name == MASTER_SWORD:
        return "Key Items"
    if name.endswith(" Trap"):
        return "Traps"
    if name.endswith((" Slot", " Bridle", " Saddle")):
        return "Pouch Slots" if name.endswith(" Slot") else "Horse Gear"
    acts = " ".join(ITEMS[name].gives)
    for mark, group in (("KorokNuts", "Korok Seeds"), ("_SmallKey", "Small Keys"), ("AP_Region_", "Maps"),
                        ("CurrentRupee", "Rupees"), ("IsGet_Obj_", "Runes"), ("Weapon_Bow", "Bows"),
                        ("Weapon_Shield", "Shields"), ("Weapon_", "Weapons"), ("Armor_", "Armor"), ("Arrow", "Arrows"),
                        ("Item_Ore", "Gems"), ("Item_Enemy", "Monster Parts"), ("Item_", "Ingredients"),
                        ("FireWood", "Ingredients"), ("Animal_Insect_F", "Recovery")):
        if mark in acts:
            return group
    return "Recovery" if name == "Full Recovery" else "Key Items"


# the filler drawn by weight, by group (options.py FillerWeights): {group: {item: its weight in the group}}
FILLER = {}
for _name, _item in ITEMS.items():
    if _item.copies is None and _item.kind != "trap":
        FILLER.setdefault(group_of(_name), {})[_name] = _item.weight
