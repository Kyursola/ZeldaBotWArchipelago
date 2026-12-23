"""Stable Rumors: what the Rumor Mill books of the stables tell (tools/rumor_books.py puts the rumors in them, the client
writes them: Savage Wind runtime/ui/ap_rumors.mm).

A book tells one thing: where one of the player's items is, in any world, or, every third book he reads, how to get a long
quest: who gives it, and where. Of the kinds the option has. Which one is only settled as Link reads it: the first of these
lists, best first, that he hasn't got, been hinted or read elsewhere. With none left, it says so."""
from BaseClasses import CollectionState

from .items import ITEMS, PARAGLIDER, SHARD, group_of
from .locations import BY_NAME

# The quests that take long
LONG_QUESTS = [
    # shrine quests: the labyrinths, the islands, the fights
    "Trial of the Labyrinth", "The Desert Labyrinth", "Trial on the Cliff", "Stranded on Eventide", "Trial of Thunder",
    "The Gut Check Challenge", "The Lost Pilgrimage", "The Undefeated Champ", "Guardian Slideshow", "The Test of Wood",
    "The Three Giant Brothers", "Trial of Second Sight", "The Spring of Wisdom", "Under a Red Moon",
    # side quests: many things to bring, far to go, or a hard fight
    "From the Ground Up", "A Parent's Love", "Hylian Homeowner", "Robbie's Research", "Slated for Upgrades",
    "The Weapon Connoisseur", "Arrows of Burning Heat", "The Thunder Helm", "Medicinal Molduga", "Leviathan Bones",
    "The Korok Trials", "Riddles of Hyrule", "Legendary Rabbit Trial", "Lynel Safari", "Hunt for the Giant Horse",
    "The Royal White Stallion", "The Royal Guard's Gear", "A Royal Recipe", "Zora Stone Monuments", "Frog Catching",
    "Luminous Stone Gathering", "Fireproof Lizard Roundup", "Rushroom Rush!", "Sunshroom Sensing", "The Road to Respect",
    "Misko, the Great Bandit", "The Hero's Cache", "Stalhorse: Pictured!", "The Search for Barta", "A Shady Customer",
    "Death Mountain's Secret", "A Gift for the Great Fairy", "EX Treasure: Dark Armor", "EX Treasure: Usurper King",
    "Trial of the Sword - Beginning Trials", "Trial of the Sword - Middle Trials", "Trial of the Sword - Final Trials",
    # a main one
    "Captured Memories"]

EQUIPMENT = {"Armor", "Weapons", "Bows", "Shields", "Horse Gear"}  # (the item groups; the filler of these isn't told of)


def matters(item):
    """opens the way (not one of dozens, as Korok Seeds or other games' coins: only the Triforce Shards, which are the goal)"""
    return item.advancement and (item.name == SHARD or not item.skip_in_prog_balancing) and item.name != "Heart Container"


def worth(item):
    """how much a quest that holds it is: 2, 1 (a useful item, a Heart Container) or 0"""
    return matters(item) + (item.useful or item.advancement and not item.skip_in_prog_balancing)


def taken(quest):
    """the game's flag that is on once Link has that quest"""
    name = "100enemy" if quest["flag"].startswith("100enemy_") else quest["flag"].removesuffix("_Finish")
    return name + "_Activated"


def in_turn(*kinds):
    """one of each list in turn, while there are any"""
    return [kind[n] for n in range(max(map(len, kinds), default=0)) for kind in kinds if n < len(kind)]


def spheres(multiworld):
    """{(player, location's id): its sphere} of every item logic counts on, worked out once for all of the seed's worlds"""
    found = getattr(multiworld, "_botwsw_spheres", None)
    if found is None:
        found = multiworld._botwsw_spheres = {}
        state = CollectionState(multiworld)
        left = {l for l in multiworld.get_filled_locations() if l.item.advancement}
        depth = 0
        while now := {l for l in left if l.can_reach(state)}:
            for l in now:
                found[l.player, l.address] = depth
                state.collect(l.item, True, l)
            left -= now
            depth += 1
    return found


def plan(world, known=()):
    """the slot data's "rumors". known: the checks whose item everyone knows"""
    mw, told, me = world.multiworld, world.options.stable_rumors.value, world.player
    where = [l for l in mw.get_filled_locations() if l.address is not None and l.item.code is not None]
    depth = spheres(mw)
    world.random.shuffle(where)
    where.sort(key=lambda l: depth.get((l.player, l.address), 999))  # (the first to be needed first)
    kinds = {"Key Items": [], "Equipment": [], "Region Maps": []}
    shards = []
    for l in where:
        name, group = l.item.name, group_of(l.item.name) if l.item.player == me else None
        # (the Paraglider: Link has it by the time he's at a stable)
        if group is None or name == PARAGLIDER or l.player == me and l.name in known:
            continue
        if group in EQUIPMENT:
            if ITEMS[name].copies:
                kinds["Equipment"].append(l)
        elif matters(l.item):
            (shards if name == SHARD else kinds["Region Maps" if group == "Maps" else "Key Items"]).append(l)
    items = in_turn(*(kinds[kind] for kind in ("Key Items", "Region Maps", "Equipment") if kind in told))
    if "Key Items" in told:
        items += shards
    quests = [l for l in where if l.player == me and l.name in LONG_QUESTS and "Long Quests" in told]
    quests.sort(key=lambda l: worth(l.item), reverse=True)
    enough = {name: i.copies for name, i in ITEMS.items()} | {SHARD: world.options.triforce_shards_required.value}
    return {# the player's items: [item, location, whose world it is in, how many of it there is any use for]
            "items": [[l.item.code, l.address, l.player, enough[l.item.name]] for l in items],
            # this world's long quests: [location, who gives it ("": it starts as Link gets there), where, the flag of taken()]
            "quests": [[l.address, q.get("giver", ""), q["spot"], taken(q)] for l in quests for q in [BY_NAME[l.name]]]}
