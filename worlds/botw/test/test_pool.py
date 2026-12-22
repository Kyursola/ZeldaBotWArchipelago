from collections import Counter

from Options import OptionError

from . import BotWTestBase
from ..items import CHAMPION_POWERS, MAPS, RUNES, SEED_ITEMS

SIZE = {name: n for n, name in SEED_ITEMS.items()}
NOTHING = {"koroks": 0, "chests": 0, "shrine_chests": False, "divine_beast_chests": False, "towers": False,
           "memories": False, "quests": False}


class PoolTest(BotWTestBase):
    """the pool fits the checks, and nothing the logic asks for is left out of it"""
    seeds = 441  # (what Hestu's trades take)

    def pool(self):
        return Counter(i.name for i in self.multiworld.itempool)

    def test_pool(self):
        pool = self.pool()
        self.assertEqual(sum(pool.values()), len(self.multiworld.get_unfilled_locations(self.player)))
        for name in (*CHAMPION_POWERS, "Thunder Helm", "Gerudo Set", "Hestu's Maracas"):
            self.assertEqual(pool[name], 1, name)
        self.assertEqual(pool["Heart Container"], 12)
        if self.seeds:
            self.assertEqual(sum(pool[name] * n for name, n in SIZE.items()), self.seeds)


class FewChecksTest(PoolTest):  # (0.8.4 dropped progression here: "No more spots to place 365 items")
    options = {**NOTHING, "quests": True, "towers": True, "memories": True}


class FewestChecksTest(PoolTest):
    options = NOTHING


class NoHestuTest(PoolTest):
    options = {"hestu": False}
    seeds = 0

    def test_seeds_are_filler(self):
        self.assertFalse([i for i in self.multiworld.itempool if i.name == "Korok Seed" and i.advancement])


class CheapHestuTest(PoolTest):
    options = {"hestu_max_price": 10, "korok_seeds_per_item": 10}
    seeds = 253

    def test_items(self):
        self.assertEqual((self.pool()["Korok Seed x10"], self.pool()["Korok Seed"]), (25, 3))


class CheapestHestuTest(PoolTest):
    options = {**NOTHING, "hestu_max_price": 1}
    seeds = 35


class TooFewTest(BotWTestBase):
    auto_construct = False
    options = {**NOTHING, "hestu": False, "goal": "triforce_hunt", "triforce_shards_required": 100,
               "triforce_shards_extra": 200}

    def test_says_so(self):
        with self.assertRaises(OptionError):
            self.world_setup()


class ShareTest(PoolTest):
    options = {"koroks": 25, "chests": 50}

    def test_an_even_share(self):
        kinds = Counter(l["category"] for l in self.world.checks)
        self.assertEqual(kinds["Korok"], 225)
        self.assertAlmostEqual(kinds["Chest"], 1166 / 2, delta=8)
        regions = Counter(l["region"] for l in self.world.checks if l["category"] == "Korok")
        self.assertEqual(len(regions), 15)

    def test_the_rest_keeps_its_own(self):
        vanilla = self.world.fill_slot_data()["vanilla"]
        on = {str(l.address) for l in self.multiworld.get_locations(1) if l.address}
        self.assertFalse(on & set(vanilla))


class OldYamlTest(PoolTest):
    options = {"koroks": "true", "chests": "false"}  # (they were toggles)

    def test_true_is_all(self):
        kinds = Counter(l["category"] for l in self.world.checks)
        self.assertEqual((kinds["Korok"], kinds["Chest"]), (900, 0))


class VanillaRunesTest(BotWTestBase):
    options = {"randomize_runes_paraglider": False}

    def test_each_at_home(self):
        self.assertEqual(self.world.get_location("The Isolated Plateau").item.name, "Paraglider")
        self.assertEqual(self.world.get_location("Oman Au Shrine Terminal").item.name, "Magnesis")
        pool = Counter(i.name for i in self.multiworld.itempool)
        self.assertEqual([pool[r] for r in RUNES], [1, 0, 1, 0])  # (the "+" of the two that have one)


class RegionPoolTest(PoolTest):
    options = {"region_lock": True, "starting_regions": 13}

    def test_maps(self):
        self.assertEqual(sum(self.pool()[m] for m in MAPS), 1)


class TriforceTest(PoolTest):
    options = {"goal": "triforce_hunt", "triforce_shards_required": 30, "triforce_shards_extra": 50,
               "required_champion_powers": 0}

    def test_hunt(self):
        shards = self.get_items_by_name("Triforce Shard")
        self.assertEqual(len(shards), 45)
        self.collect(shards[:29])
        self.assertBeatable(False)
        self.collect(shards[29])
        self.assertBeatable(True)
        goals = self.world.fill_slot_data()["goals"]
        self.assertEqual([(g["name"], g["count"]) for g in goals], [("Triforce Shards", 30)])


class ShrinesTest(BotWTestBase):
    options = {"goal": "shrines", "required_champion_powers": 0}

    def test_none_said_is_all(self):
        self.assertEqual(self.world.fill_slot_data()["goals"][0]["count"], 120)
        self.collect_pool_but("Thunder Helm")  # (Raqa Zunzo Shrine rises after Vah Naboris)
        self.assertBeatable(False)
        self.collect_by_name("Thunder Helm")
        self.assertBeatable(True)


class MemoriesTest(BotWTestBase):
    options = {"goal": "memories", "memories": False, "region_lock": True, "required_champion_powers": 0}

    def test_everywhere(self):
        self.collect_pool_but("Akkala Map")
        self.assertBeatable("Akkala Map" in self.world.start_maps)
        self.collect_by_name("Akkala Map")
        self.assertBeatable(True)


class TrapsTest(PoolTest):
    options = {"trap_percentage": 50, "trap_weights": {"Fog Trap": 1}, "filler_weights": {"Rupees": 1}}

    def test_only_those_asked_for(self):
        pool = self.pool()
        self.assertGreater(pool["Fog Trap"], 500)
        self.assertEqual([n for n in pool if n.endswith(" Trap")], ["Fog Trap"])
        self.assertFalse(pool["Arrows x10"] or pool["Apple x3"])


class EverythingTest(PoolTest):
    options = {k: True for k in ("minigames", "compendium", "boss_sanity", "location_sanity", "master_mode", "shop_sanity",
                                 "randomize_small_keys")} | {"shop_types": ["Town Shops", "Beedle", "Traveling Merchants",
                                                                           "Kilton and Tech Labs"]}
