"""Breath of the Wild on the Savage Wind recomp, as an Archipelago world. What an item is: items.py; the checks and
Hyrule's regions: locations.py; what each check needs: logic.py (all three plain data, shared with tools/)."""
import logging
import zlib
from functools import cached_property
from itertools import accumulate
from typing import ClassVar

from BaseClasses import Item, ItemClassification, Location, Region, Tutorial
from Options import OptionError
from settings import Group, UserFolderPath
from worlds.AutoWorld import WebWorld, World
from worlds.LauncherComponents import Component, Type, components

from . import start
from .items import (CHAMPION_POWERS, DLC_COPIES, DLC_ONLY, FILLER, GAME, ITEM_IDS, ITEMS, MAPS, MASTER_SWORD, PARAGLIDER,
                    REGION_NAMES, RUNES, SEED_ITEMS, SHARD, SMALL_KEYS, TRAPS, group_of)
from .locations import (ADJACENT, CATEGORY_OPTION, CLEARED, HESTU_PRICES, LOC_IDS, LOCATIONS, MEMORIES, PLATEAU, SHRINES,
                        hestu_seeds, region_name)
from .logic import ALL_FREED, CAMERA, CAMERA_REGION, FREED_AT, SENSOR, Need, need, strict
from .options import GROUPS, OWN_OPTIONS, PRESETS, BotWOptions
from .rumors import plan

GOAL_FLAG = "GanonQuest_Finished"
SEED = SEED_ITEMS[1]
SEEDS_IN = {name: n for n, name in SEED_ITEMS.items()}  # how many Korok Seeds an item is
# randomize_runes_paraglider off: each where the base game gives it (the first copy of a progressive rune; its "+" stays
# in the pool)
VANILLA_RUNES = {"Ja Baij Shrine Terminal": "Progressive Remote Bomb", "Oman Au Shrine Terminal": "Magnesis",
                 "Owa Daim Shrine Terminal": "Progressive Stasis", "Keh Namut Shrine Terminal": "Cryonis",
                 "The Isolated Plateau": PARAGLIDER}


class BotWSettings(Group):
    class SavageWindFolder(UserFolderPath):
        """Savage Wind's folder, the one with savagewind.exe: Archipelago's Launcher starts the game from there"""
        description = "Savage Wind's folder (the one with savagewind.exe)"

        def exists(self) -> bool:  # (any other folder: asked for again)
            return bool(start.program(self.resolve()))

    savage_wind_folder: SavageWindFolder = SavageWindFolder("Savage Wind")


def start_game(*args: str) -> None:
    """Archipelago's Launcher: its button, or the link of a room's page (then in that room)"""
    from Utils import messagebox
    try:
        folder = BotWWorld.settings.savage_wind_folder
    except FileNotFoundError:
        return  # (asked for, and not chosen)
    try:
        start.play(folder, start.room(args[0]) if args else None)
    except (OSError, RuntimeError, ValueError) as e:
        messagebox("Breath of the Wild", str(e), error=True)


components.append(Component(GAME, func=start_game, component_type=Type.CLIENT, game_name=GAME, supports_uri=True,
                            description="Starts Savage Wind, which joins the room by itself."))


def group(pairs):
    """{group: names} from (group, name) pairs"""
    out = {}
    for g, name in pairs:
        if g:
            out.setdefault(g, set()).add(name)
    return out


class BotWItem(Item):
    game = GAME


class BotWLocation(Location):
    game = GAME


class BotWWeb(WebWorld):
    theme = "grass"
    option_groups = GROUPS
    options_presets = PRESETS
    tutorials = [Tutorial("Setup Guide", "Set up Savage Wind for Archipelago.", "English", "setup_en.md", "setup/en",
                          ["botw_ap"])]


class BotWWorld(World):
    """Breath of the Wild on the Savage Wind recomp. Shrines, Korok Seeds, chests, towers, memories, quests and the
    Divine Beasts are checks. Champion powers, runes, the Paraglider, the Master Sword and Heart Containers come from the
    multiworld."""
    game = GAME
    web = BotWWeb()
    settings: ClassVar[BotWSettings]
    options_dataclass = BotWOptions
    options: BotWOptions
    item_name_to_id = ITEM_IDS
    location_name_to_id = LOC_IDS
    item_name_groups = group((group_of(name), name) for name in ITEMS)
    location_name_groups = group(pair for l in LOCATIONS for pair in (
        (l["category"], l["name"]), (l.get("shop_type"), l["name"]),
        (region_name(l) and f"{region_name(l)} Region", l["name"]),
        ("Before the Paraglider" if l["plateau"] else None, l["name"])))
    ut_can_gen_without_yaml = True  # (Universal Tracker: the slot data says it all)

    checks: list  # this seed's, as locations.py has them
    start_maps: list  # region lock: the maps Link starts with
    rumors: dict = {}  # what the stables' books tell (rumors.py); {}: nothing

    @staticmethod
    def interpret_slot_data(slot_data):
        return slot_data

    # ---- what this seed has
    def generate_early(self):
        o = self.options
        tracked = getattr(self.multiworld, "re_gen_passthrough", {}).get(GAME)
        if tracked:
            self._options_from(tracked)
        if o.goal == o.goal.option_shrines and not o.goal_shrines:
            o.goal_shrines.value = len(SHRINES)
        if o.trap_percentage and not any(o.trap_weights.value.values()):
            o.trap_percentage.value = 0
        # (a tracker's own seed isn't this one: which Koroks and chests are checks, only the server says)
        whole = getattr(self.multiworld, "generation_is_fake", False)
        self.checks = [l for l in LOCATIONS if self._is_on(l)]
        for category, percent in (("Korok", o.koroks.value), ("Chest", o.chests.value)):
            if percent < 100 and not whole:
                places = [l for l in self.checks if l["category"] == category]
                left_out = {l["name"] for l in places} - {l["name"] for l in self._share(places, percent)}
                self.checks = [l for l in self.checks if l["name"] not in left_out]
        self.start_maps = self._starting_maps() if o.region_lock else []
        for kind, there in (("Region Maps", o.region_lock), ("Long Quests", o.quests)):
            if not there:  # (none in this seed: the books have nothing to tell of them)
                o.stable_rumors.value.discard(kind)
        for name in self.start_maps:
            self.push_precollected(self.create_item(name))

    def _is_on(self, l):
        o = self.options
        return (not l.get("unsold") and (o.dlc or not l["dlc"]) and (o.master_mode or not l.get("master_mode"))
                and bool(getattr(o, CATEGORY_OPTION.get(l["category"], ""), True))
                and (o.randomize_small_keys or "small_key" not in l)
                and (l["category"] != "Shop" or l["shop_type"] in o.shop_types.value))

    def _share(self, places, percent):
        """that many percent of the places, spread evenly over the regions"""
        n = round(len(places) * percent / 100)
        places = sorted(self.random.sample(places, len(places)), key=lambda l: l["region"])
        step = len(places) / max(n, 1)
        first = self.random.random() * step
        return [places[min(int(first + k * step), len(places) - 1)] for k in range(n)]

    def _starting_maps(self):
        """the regions open from the start: each one Link can go into from the Great Plateau or from one already open, so
        none is cut off by a locked one"""
        is_open = [PLATEAU]
        for _ in range(self.options.starting_regions.value):
            near = sorted({j for i in is_open for j in ADJACENT[i]} - set(is_open))
            is_open.append(self.random.choice(near))
        return [f"{REGION_NAMES[i]} Map" for i in is_open[1:]]

    def _options_from(self, slot_data):
        """a tracker's: the options the real seed was made with, from its slot data"""
        values = {**slot_data, **slot_data.get("options", {})}
        if "version" not in slot_data:  # (before 0.9.0: Koroks and chests all or none, no list of the shops' kinds)
            values.update({k: 100 if values.get(k) else 0 for k in ("koroks", "chests")})
            self.options.shop_types.value = set(self.options.shop_types.valid_keys)
        for name in OWN_OPTIONS:
            if name in values:
                setattr(self.options, name, type(getattr(self.options, name)).from_any(values[name]))

    # ---- items
    def create_item(self, name: str) -> BotWItem:
        kind = ITEMS[name].kind
        if name in SEEDS_IN and not self.options.hestu:
            kind = "filler"  # (his trades aren't checks: no logic asks for seeds)
        return BotWItem(name, ItemClassification[kind], ITEM_IDS[name], self.player)

    def collect(self, state, item):
        if item.advancement and item.name in SEEDS_IN:  # (a handful of seeds is that many)
            state.add_item(SEED, self.player, SEEDS_IN[item.name])
            return True
        return super().collect(state, item)

    def remove(self, state, item):
        if item.advancement and item.name in SEEDS_IN:
            state.remove_item(SEED, self.player, SEEDS_IN[item.name])
            return True
        return super().remove(state, item)

    def _copies(self, name):
        """how many of an item the pool has, seeds and filler aside"""
        o = self.options
        if name == SHARD:
            return self.shards[1] if o.goal == o.goal.option_triforce_hunt else 0
        if name in DLC_ONLY and not o.dlc or name in MAPS and (not o.region_lock or name in self.start_maps):
            return 0
        if name.startswith("Small Key (") and (not o.randomize_small_keys or not o.dlc and "Ruvo Korbah" in name):
            return 0
        return 1 if name in DLC_COPIES and not o.dlc else ITEMS[name].copies or 0

    @cached_property
    def shards(self):
        """the Triforce Hunt's: (how many win, how many there are)"""
        required = self.options.triforce_shards_required.value
        return required, required + required * self.options.triforce_shards_extra.value // 100

    def create_items(self):
        o = self.options
        slots = len(self.checks)
        counts = {name: self._copies(name) for name in ITEMS}
        if not o.randomize_runes_paraglider:  # (where the base game gives them)
            on = {l["name"] for l in self.checks}
            for check, name in VANILLA_RUNES.items():
                counts[name] -= 1
                if check in on:
                    self.get_location(check).place_locked_item(self.create_item(name))
                    slots -= 1
                else:  # (that check is off: Link starts with it)
                    self.push_precollected(self.create_item(name))
        elif o.early_paraglider:
            own = o.early_paraglider == o.early_paraglider.option_early_own_world
            early = self.multiworld.local_early_items if own else self.multiworld.early_items
            early[self.player][PARAGLIDER] = 1
        names = [name for name, n in counts.items() for _ in range(n)]
        needed = [n for n in names if ITEMS[n].kind.startswith("progression")]
        others = [n for n in names if not ITEMS[n].kind.startswith("progression")]
        needed += self._seeds(slots - len(needed), len(others)) if o.hestu else []
        if len(needed) > slots:
            raise OptionError(f"{self.player_name} (Breath of the Wild): {slots} checks are too few for the {len(needed)} "
                              f"items the goal and logic need. Turn more kinds of checks on, or Hestu, Region Lock or the "
                              f"Triforce Hunt off.")
        room = slots - len(needed)
        if len(others) > room:  # (what helps without being needed: some of it, the once-only filler first to go)
            others = [n for n in others if ITEMS[n].kind == "useful"]
            if len(others) > room:
                others = self.random.sample(others, room)
        pool = needed + others
        traps, weights = list(o.trap_weights.value), list(o.trap_weights.value.values())
        for _ in range(slots - len(pool)):
            if traps and self.random.randrange(100) < o.trap_percentage.value:
                pool.append(self.random.choices(traps, weights)[0])
            else:
                pool.append(self.get_filler_item_name())
        self.multiworld.itempool += [self.create_item(name) for name in pool]

    def _seeds(self, room, others):
        """the Korok Seeds Hestu's trades take, as items: by the handful asked for, or a bigger one when the checks have
        no room for so many and the rest of the pool"""
        asked, seeds = self.options.korok_seeds_per_item.value, max(self._trades.values())
        sizes = [n for n in SEED_ITEMS if n >= asked]
        size = next((n for n in sizes if seeds // n + seeds % n + others <= room), sizes[-1])
        if size != asked:
            logging.warning(f"{self.player_name} (Breath of the Wild): too few checks for Hestu's {seeds} Korok Seeds "
                            f"{'one by one' if asked == 1 else f'by {asked}'}: they come by {size}.")
        return [SEED_ITEMS[size]] * (seeds // size) + [SEED] * (seeds % size)

    @cached_property
    def _trades(self):
        """Hestu's checks: how many Korok Seeds each may take, at this seed's prices"""
        return hestu_seeds(self.options.hestu_max_price.value)

    @cached_property
    def _filler(self):
        """([filler item], [the weights added up]): each group by its option's weight, then its items by their own"""
        weights = self.options.filler_weights.value
        table = {}
        for g, items in FILLER.items():
            share = 0 if g == "Korok Seeds" and self.options.hestu else weights.get(g, 0)
            table.update({name: share * w / sum(items.values()) for name, w in items.items() if share})
        table = table or dict(FILLER["Rupees"])
        return list(table), list(accumulate(table.values()))

    def get_filler_item_name(self) -> str:
        names, cumulative = self._filler
        return self.random.choices(names, cum_weights=cumulative)[0]

    # ---- the world and its rules
    def create_regions(self):
        p, o, mw = self.player, self.options, self.multiworld
        self._rules = {}
        menu = Region("Menu", p, mw)
        mw.regions.append(menu)
        plateau = self._add_region(REGION_NAMES[PLATEAU])
        menu.connect(plateau)
        if o.region_lock:  # one region per tower's area; into one from a neighbour, with its map
            areas = [plateau if i == PLATEAU else self._add_region(name) for i, name in enumerate(REGION_NAMES)]
            for i, near in enumerate(ADJACENT):
                for j in near:
                    items = [] if j == PLATEAU else [f"{REGION_NAMES[j]} Map"]
                    if i == PLATEAU:  # (off the plateau: the paraglider)
                        items.append(PARAGLIDER)
                    areas[i].connect(areas[j], f"{REGION_NAMES[i]} -> {REGION_NAMES[j]}", self._rule(Need(frozenset(items))))
            self._home = lambda l: plateau if l["region"] < 0 else areas[l["region"]]
        else:
            hyrule = self._add_region("Hyrule")
            plateau.connect(hyrule, "Off the Great Plateau", self._rule(Need(frozenset([PARAGLIDER]))))
            self._home = lambda l: plateau if l["plateau"] else hyrule
        for l in self.checks:
            loc = self._add_location(l["name"], LOC_IDS[l["name"]], self._home(l), self._rule_of(l))
            if l["name"] in FREED_AT:  # (the beast freed: an event where its check is, as hard to reach)
                freed = FREED_AT[l["name"]]
                self._add_event(f"{freed} (event)", freed, loc.parent_region, loc.access_rule)
        self._add_event(f"{CAMERA} (event)", CAMERA, self._home({"region": CAMERA_REGION, "plateau": False}),
                        self._rule(Need(frozenset([PARAGLIDER]))))
        self._add_goal(menu)

    def _add_region(self, name):
        region = Region(name, self.player, self.multiworld)
        self.multiworld.regions.append(region)
        return region

    def _add_location(self, name, address, region, rule):
        loc = BotWLocation(self.player, name, address, region)
        if rule:
            loc.access_rule = rule
        region.locations.append(loc)
        return loc

    def _add_event(self, name, item, region, rule):
        self._add_location(name, None, region, rule).place_locked_item(
            BotWItem(item, ItemClassification.progression, None, self.player))

    def _rule_of(self, l):
        """a check's rule, where _home puts it"""
        o, n = self.options, need(l)
        if o.rune_logic == o.rune_logic.option_strict:
            n = strict(l, n)
        if n.seeds:
            n = n._replace(seeds=self._trades[l["name"]])
        items = n.all
        if not o.randomize_small_keys:
            items = {i for i in items if not i.startswith("Small Key (")}
        regions = n.regions if o.region_lock else frozenset()
        if o.region_lock and l["region"] < 0:  # (no one place: every map)
            items, regions = {*items, *MAPS}, frozenset()
        elif self._home(l).name != REGION_NAMES[PLATEAU]:  # (nothing off the plateau's reached without it)
            items = items - {PARAGLIDER}
        return self._rule(n._replace(all=frozenset(items), regions=regions))

    def _rule(self, n):
        """a Need as a rule, one for all the checks that share it; None: nothing needed"""
        if n in self._rules:
            return self._rules[n]
        p, every, some = self.player, tuple(sorted(n.all)), tuple(sorted(n.any))
        counts = {k: v for k, v in ((SEED, n.seeds), (SENSOR, n.sensors),
                                    ("Heart Container", self.options.master_sword_hearts.value * n.hearts)) if v}
        tests = []
        if counts:
            tests.append(lambda s: s.has_all_counts(counts, p))
        if some:
            tests.append(lambda s: s.has_any(some, p))
        if n.regions:
            others = [REGION_NAMES[i] for i in sorted(n.regions)]
            tests.append(lambda s: all(s.can_reach_region(name, p) for name in others))
        rule = (lambda s: s.has_all(every, p)) if every else None
        for test in tests:
            rule = test if rule is None else (lambda s, a=rule, b=test: a(s) and b(s))
        self._rules[n] = rule
        return rule

    def _goals(self):
        """what the goal needs, a line each: {name, count, and what counts: "flags" (gamedata hashes on) or "items" (ids
        received; "each": every one once)}; the client and the in-game tracker read them from the slot data"""
        o, flags = self.options, lambda places: [l["hash"] for l in places]
        lines = []
        if o.goal == o.goal.option_triforce_hunt:
            lines.append({"name": "Triforce Shards", "count": self.shards[0], "items": [ITEM_IDS[SHARD]]})
        if o.goal == o.goal.option_memories:
            lines.append({"name": "Memories", "count": len(MEMORIES), "flags": flags(MEMORIES)})
        if o.goal_shrines:
            lines.append({"name": "Shrines", "count": o.goal_shrines.value, "flags": flags(SHRINES)})
        if o.goal == o.goal.option_divine_beasts or o.goal_needs_divine_beasts:
            lines.append({"name": "Divine Beasts", "count": len(CLEARED), "flags": flags(CLEARED.values())})
        if o.required_champion_powers:
            lines.append({"name": "Champion Powers", "count": o.required_champion_powers.value, "each": True,
                          "items": [ITEM_IDS[n] for n in CHAMPION_POWERS]})
        if o.goal_needs_master_sword:
            lines.append({"name": "Master Sword", "count": 1, "items": [ITEM_IDS[MASTER_SWORD]]})
        if o.goal == o.goal.option_calamity_ganon:  # (last: his sanctum opens once the others are done)
            lines.append({"name": "Calamity Ganon", "count": 1, "flags": [zlib.crc32(GOAL_FLAG.encode())], "last": True})
        return lines

    def _add_goal(self, menu):
        o, p = self.options, self.player
        powers, shrines = o.required_champion_powers.value, o.goal_shrines.value
        items, counts, region = set(), {}, menu
        if o.goal == o.goal.option_calamity_ganon:
            items |= {PARAGLIDER, *RUNES}
            region = self._home({"region": REGION_NAMES.index("Central"), "plateau": False})
        if o.goal == o.goal.option_divine_beasts or o.goal_needs_divine_beasts:
            items |= {*ALL_FREED}
        if o.goal_needs_master_sword:
            items.add(MASTER_SWORD)
        if o.goal == o.goal.option_triforce_hunt:
            counts[SHARD] = self.shards[0]
        if o.goal == o.goal.option_memories:  # (each one a photo of the Camera's, all over Hyrule)
            items |= {PARAGLIDER, CAMERA, *(MAPS if o.region_lock else ())}
        items = tuple(items)
        places = [self.get_location(l["name"]) for l in SHRINES] if shrines else []

        def won(s):
            if not s.has_all(items, p) or not s.has_all_counts(counts, p):
                return False
            if powers and sum(s.has(c, p) for c in CHAMPION_POWERS) < powers:
                return False
            left = shrines
            for shrine in places:
                if not left:
                    break
                left -= shrine.can_reach(s)
            return not left
        self._add_event({0: "Defeat Calamity Ganon", 1: "Free the Four Divine Beasts", 2: "Find the Triforce Shards",
                         3: "Clear the Shrines", 4: "Recover the Memories"}[o.goal.value], "Victory", region, won)
        self.multiworld.completion_condition[p] = lambda s: s.has("Victory", p)

    # ---- what the room, the spoiler and the trackers are told
    def pre_output(self):
        if self.options.stable_rumors.value:
            self.rumors = plan(self, () if self.options.randomize_runes_paraglider else VANILLA_RUNES)

    def fill_slot_data(self):
        o, on = self.options, {l["name"] for l in self.checks}
        return {
            "version": ".".join(map(str, self.world_version)),
            # the options, for trackers (Universal Tracker) and the game's own (runtime/ui/ap_*.mm)
            "options": {k: dict(v) if isinstance(v, dict) else v for k, v in o.as_dict(*OWN_OPTIONS).items()},
            "goal": o.goal.value, "goals": self._goals(), "goal_flag": GOAL_FLAG,
            "region_lock": bool(o.region_lock), "rune_logic": o.rune_logic.value,
            "master_sword_hearts": o.master_sword_hearts.value,
            # what the game does for each of its items (items.py), and how many seeds one is
            "actions": {str(ITEM_IDS[name]): i.gives for name, i in ITEMS.items()},
            "seeds": {str(ITEM_IDS[name]): n for name, n in SEEDS_IN.items()},
            # Hestu: the most one of his trades costs (0: his own prices), the seeds logic expects for each of his checks
            "hestu_most": o.hestu_max_price.value if o.hestu_max_price < HESTU_PRICES[-1] else 0,
            "hestu_seeds": {str(LOC_IDS[name]): n for name, n in self._trades.items()} if o.hestu else {},
            "rumors": self.rumors,
            "traps": {name: next(a for a in ITEMS[name].gives if a.startswith("!trap")).split()[1] for name in TRAPS},
            "trap_weights": dict(o.trap_weights.value),
            "champion_powers": [ITEM_IDS[n] for n in CHAMPION_POWERS], "master_sword": ITEM_IDS[MASTER_SWORD],
            # checks that are a count the game keeps reaching a number, not a flag going on: id -> [name, number]
            "counters": {str(LOC_IDS[l["name"]]): [l["flag"], l["min"]] for l in LOCATIONS if "min" in l},
            # (small keys not randomized: the client gives the key once its chest is open, until the door used it)
            "key_chests": [] if o.randomize_small_keys else
            [[l["flag"], l["small_key"]["key"], l["small_key"]["door"]] for l in LOCATIONS if "small_key" in l],
            # what isn't a check in this seed: a chest gives what it held, a shop's slot sells its own good
            "vanilla": {str(LOC_IDS[l["name"]]): l["vanilla"] for l in LOCATIONS if "vanilla" in l and l["name"] not in on},
            "shops_off": [l["flag"] for l in LOCATIONS if l["category"] == "Shop" and l["name"] not in on],
            # (the goal as Savage Wind builds from before 0.9.0 read it)
            "required_champion_powers": o.required_champion_powers.value, "goal_shrines": o.goal_shrines.value,
            "goal_needs_master_sword": bool(o.goal_needs_master_sword),
            "goal_needs_divine_beasts": bool(o.goal_needs_divine_beasts)}

    def extend_hint_information(self, hint_data):
        """where a hinted check is, when its name doesn't say it"""
        out = {}
        for l in self.checks:
            spot, region = l.get("spot"), region_name(l)
            where = ", ".join(w for w in (spot if spot and spot not in l["name"] else None,
                                          f"{region} region" if region else None) if w)
            if where:
                out[LOC_IDS[l["name"]]] = where
        hint_data[self.player] = out

    def write_spoiler_header(self, spoiler_handle):
        kinds = {}
        for l in self.checks:
            kinds[l["category"]] = kinds.get(l["category"], 0) + 1
        lines = {"Checks": f"{len(self.checks)} ({', '.join(f'{k} {n}' for k, n in kinds.items())})"}
        if self.start_maps:
            lines["Open from the start"] = ", ".join(m.removesuffix(" Map") for m in self.start_maps)
        if self.options.goal == self.options.goal.option_triforce_hunt:
            lines["Triforce Shards"] = f"{self.shards[0]} of {self.shards[1]}"
        spoiler_handle.writelines(f"{k + ':':33}{v}\n" for k, v in lines.items())
