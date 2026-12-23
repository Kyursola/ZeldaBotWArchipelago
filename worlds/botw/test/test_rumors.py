"""The stables' rumor books: what the slot data gives them to tell."""
from Fill import distribute_items_restrictive
from test.general import setup_multiworld
from worlds.AutoWorld import AutoWorldRegister, call_all

from . import BotWTestBase
from .. import VANILLA_RUNES
from ..items import GAME, ITEM_IDS, MAPS, PARAGLIDER, SHARD, group_of
from ..locations import BOOKS, BY_NAME, CATEGORY_OPTION, LOC_IDS
from ..rumors import EQUIPMENT, LONG_QUESTS, in_turn, matters, plan, spheres

SMALL = {"koroks": 10, "chests": 10, "korok_seeds_per_item": 10}


class RumorTest(BotWTestBase):
    options = SMALL

    def told(self):
        distribute_items_restrictive(self.multiworld)
        call_all(self.multiworld, "pre_output")
        return self.world.fill_slot_data()["rumors"]

    def test_long_quests(self):
        self.assertEqual(len(set(LONG_QUESTS)), len(LONG_QUESTS))
        self.assertEqual({CATEGORY_OPTION[BY_NAME[name]["category"]] for name in LONG_QUESTS}, {"quests"})
        self.assertFalse([name for name in LONG_QUESTS if not BY_NAME[name].get("spot")])
        self.assertEqual(BY_NAME["The Hero's Cache"]["giver"], "Kass")
        self.assertEqual({name for name in LONG_QUESTS if "giver" not in BY_NAME[name]}, {  # (a voice, or the sword's pedestal)
            "Trial of the Labyrinth", "The Desert Labyrinth", "Trial on the Cliff", "Stranded on Eventide", "Trial of Thunder",
            *(name for name in LONG_QUESTS if name.startswith("Trial of the Sword"))})

    def test_books(self):
        self.assertEqual(len({actor for actor, _ in BOOKS}), 11)
        self.assertEqual(sum(place.endswith(" Stable") for _, place in BOOKS), 9)

    def test_items(self):
        r = self.told()
        self.assertGreater(len(r["items"]), len(BOOKS))
        names = [self.world.item_id_to_name[i] for i, *_ in r["items"]]
        gear = [group_of(name) in EQUIPMENT for name in names]
        self.assertEqual(gear[:12], [False, True] * 6)  # (one of each kind in turn)
        names = set(names)
        self.assertLessEqual({"Climbing Gear Set", "Hylian Shield", "Thunder Helm"}, names)
        self.assertFalse(names & {"Heart Container", "Korok Seed", "Korok Seed x10", SHARD, PARAGLIDER})
        places = {l.address: l for l in self.multiworld.get_filled_locations()}
        for item, location, player, _ in r["items"]:
            self.assertEqual((places[location].item.code, player), (item, 1))
        for kind in False, True:  # (what is needed first, first)
            depth = [spheres(self.multiworld).get((1, l), 999) for (_, l, *_), g in zip(r["items"], gear) if g == kind]
            self.assertEqual(depth, sorted(depth))
            self.assertGreater(depth[-1], depth[0])

    def test_quests(self):
        """every long quest there is, the ones that hold something first"""
        r = self.told()
        here = {l.address: l for l in self.multiworld.get_filled_locations() if l.name in LONG_QUESTS}
        self.assertGreater(len(here), 3 * len(BOOKS))
        self.assertEqual({q for q, *_ in r["quests"]}, set(here))
        self.assertEqual(len(r["quests"]), len(here))
        held = [here[q].item for q, *_ in r["quests"]]
        ranks = [2 if matters(i) else 1 if i.useful or i.name == "Heart Container" else 0 for i in held]
        self.assertEqual(ranks, sorted(ranks, reverse=True))
        for q, giver, place, flag in r["quests"]:
            l = BY_NAME[here[q].name]
            self.assertEqual((giver, place), (l.get("giver", ""), l["spot"]))
            self.assertTrue(flag.endswith("_Activated") and l["flag"].startswith(flag.removesuffix("Activated")), flag)


class NoRumorTest(RumorTest):
    options = {**SMALL, "stable_rumors": []}

    def test_items(self):
        self.assertEqual(self.told(), {})
    test_quests = test_items


class KindsTest(RumorTest):
    options = {**SMALL, "stable_rumors": ["Equipment"], "region_lock": True}

    def test_items(self):
        names = [self.world.item_id_to_name[i] for i, *_ in self.told()["items"]]
        self.assertGreater(len(names), len(BOOKS))
        self.assertFalse([name for name in names if group_of(name) not in EQUIPMENT])

    def test_quests(self):
        self.assertEqual(self.told()["quests"], [])

    def test_in_turn(self):
        self.assertEqual(in_turn([1, 2, 3], [], [4]), [1, 4, 2, 3])
        self.assertEqual(in_turn([], []), [])
        self.assertEqual(in_turn(), [])


class NoQuestsTest(RumorTest):
    """without the quests, the long ones have nothing to tell; nor the minigames on their own"""
    options = {**SMALL, "quests": False, "minigames": True}

    def test_quests(self):
        self.assertEqual(self.told()["quests"], [])
        self.assertEqual(self.world.options.stable_rumors.value, {"Key Items", "Equipment"})


class RegionMapsTest(RumorTest):
    options = {**SMALL, "region_lock": True, "starting_regions": 3}

    def test_items(self):
        names = [self.world.item_id_to_name[i] for i, *_ in self.told()["items"]]
        kinds = [group_of(name) if group_of(name) == "Maps" else group_of(name) in EQUIPMENT for name in names]
        self.assertEqual(kinds[:12], [False, "Maps", True] * 4)
        self.assertEqual({name for name in names if name in MAPS}, set(MAPS) - set(self.world.start_maps))


class RegionMapsAloneTest(RumorTest):
    """without region lock, there are no maps to tell of: the books are the game's own"""
    options = {**SMALL, "stable_rumors": ["Region Maps"]}

    def test_items(self):
        r = self.told()
        self.assertFalse(r)
        self.assertEqual(self.world.options.stable_rumors.value, set())
    test_quests = test_items


class FewerThanBooksTest(RumorTest):
    """more books than there is to tell: the client says so once it's all told"""
    options = {**SMALL, "stable_rumors": ["Region Maps"], "region_lock": True, "starting_regions": 9}

    def test_items(self):
        r = self.told()
        self.assertEqual(len(r["items"]), 5)
        self.assertEqual({self.world.item_id_to_name[i] for i, *_ in r["items"]}, set(MAPS) - set(self.world.start_maps))
        self.assertEqual({enough for *_, enough in r["items"]}, {1})  # (a map got some other way will do)
        self.assertEqual(plan(self.world, BY_NAME), {"items": [], "quests": []})  # (nothing at all: the books are still on)

    def test_quests(self):
        self.assertEqual(self.told()["quests"], [])


class HuntRumorTest(BotWTestBase):
    options = {**SMALL, "goal": "triforce_hunt", "randomize_runes_paraglider": False}

    def test_shards_last_and_nothing_known(self):
        distribute_items_restrictive(self.multiworld)
        call_all(self.multiworld, "pre_output")
        r = self.world.fill_slot_data()["rumors"]
        shard = [item == ITEM_IDS[SHARD] for item, *_ in r["items"]]
        self.assertTrue(any(shard))
        self.assertEqual(shard, sorted(shard))
        self.assertEqual(r["items"][-1][3], self.world.options.triforce_shards_required.value)
        self.assertFalse({l for _, l, *_ in r["items"]} & {LOC_IDS[name] for name in VANILLA_RUNES})


class TwoWorldsTest(BotWTestBase):
    auto_construct = False

    def test_items_in_other_worlds(self):
        world = AutoWorldRegister.world_types[GAME]
        mw = setup_multiworld([world, world], seed=7, options=[SMALL, SMALL])
        distribute_items_restrictive(mw)
        call_all(mw, "pre_output")
        at = {(l.player, l.address): l for l in mw.get_filled_locations()}
        for me in (1, 2):
            r = mw.worlds[me].fill_slot_data()["rumors"]
            self.assertEqual({player for _, _, player, _ in r["items"]}, {1, 2})
            for item, location, player, _ in r["items"]:
                l = at[player, location]
                self.assertEqual((l.item.code, l.item.player), (item, me))
            self.assertEqual({at[me, location].name for location, *_ in r["quests"]} - set(LONG_QUESTS), set())
