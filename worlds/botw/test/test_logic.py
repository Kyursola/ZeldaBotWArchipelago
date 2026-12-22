from . import BotWTestBase
from ..items import REGION_NAMES
from ..locations import ADJACENT, PLATEAU

RUNES = ["Progressive Remote Bomb", "Magnesis", "Progressive Stasis", "Cryonis"]


class DefaultTest(BotWTestBase):
    def test_the_plateau_first(self):
        self.assertTrue(self.can_reach_location("Follow the Sheikah Slate"))
        self.assertFalse(self.can_reach_location("Ja Baij Shrine"))
        self.collect_by_name("Progressive Remote Bomb")
        self.assertTrue(self.can_reach_location("Ja Baij Shrine"))
        self.assertFalse(self.can_reach_location("Hebra Tower Activated"))
        self.collect_by_name("Paraglider")
        self.assertTrue(self.can_reach_location("Hebra Tower Activated"))

    def test_the_old_man(self):  # (his paraglider: for the four shrines there, each needing its own rune)
        self.collect_by_name(RUNES[:3])
        self.assertFalse(self.can_reach_location("The Isolated Plateau"))
        self.collect_by_name(RUNES[3])
        self.assertTrue(self.can_reach_location("The Isolated Plateau"))

    def test_beasts(self):
        self.collect_by_name(["Paraglider", *RUNES])
        self.assertFalse(self.can_reach_location("Vah Naboris Cleared"))  # (the Thunder Helm)
        self.assertFalse(self.can_reach_location("Frog Catching") and not self.can_reach_location("Vah Ruta Cleared"))
        self.collect_by_name(["Thunder Helm", "Zora Armor", "Flamebreaker Set", "Gerudo Set"])
        self.assertTrue(self.can_reach_location("Vah Naboris Cleared"))
        self.assertTrue(self.can_reach_location("The Thunder Helm"))  # (after Vah Naboris)

    def test_hestus_seeds(self):
        self.collect_by_name(["Paraglider", "Hestu's Maracas"])
        trade = "Hestu - Weapon Slot 1"  # (234 seeds, whatever was bought before)
        seeds = self.get_items_by_name("Korok Seed")
        self.collect(seeds[:233])
        self.assertFalse(self.can_reach_location(trade))
        self.collect(seeds[233])
        self.assertTrue(self.can_reach_location(trade))
        self.remove(seeds[0])
        self.assertFalse(self.can_reach_location(trade))

    def test_hestus_own_prices(self):
        data = self.world.fill_slot_data()
        self.assertEqual((data["hestu_most"], len(data["hestu_seeds"])), (0, 36))

    def test_goal(self):
        self.collect_pool_but("Progressive Mipha's Grace")
        self.assertBeatable(False)
        self.collect_by_name("Progressive Mipha's Grace")
        self.assertBeatable(True)


class CheapHestuTest(BotWTestBase):
    options = {"hestu_max_price": 5}  # (1, 2, 3, then 5 each: weapons 46, bows 31, shields 70)

    def test_his_prices(self):
        self.collect_by_name(["Paraglider", "Hestu's Maracas"])
        seeds, had = self.get_items_by_name("Korok Seed"), 0
        for check, takes in (("Hestu - Shield Slot 4", 46 + 31 + 10), ("Hestu - Weapon Slot 1", 1 + 31 + 70),
                             ("Hestu - Bow Slot 8", 46 + 31 + 70)):
            self.collect(seeds[had:takes - 1])
            self.assertFalse(self.can_reach_location(check), check)
            self.collect(seeds[takes - 1])
            self.assertTrue(self.can_reach_location(check), check)
            had = takes
        self.assertTrue(self.can_reach_location("Hestu's Gift"))
        self.assertEqual(len(seeds), had)

    def test_the_game_is_told(self):
        data = self.world.fill_slot_data()
        self.assertEqual(data["hestu_most"], 5)
        self.assertEqual(data["hestu_seeds"][str(self.world.location_name_to_id["Hestu's Gift"])], 147)


class HandfulsTest(BotWTestBase):
    options = {"korok_seeds_per_item": 10}

    def test_a_handful_is_that_many(self):
        self.assertEqual(len(self.get_items_by_name("Korok Seed x10")), 44)
        self.assertEqual(len(self.get_items_by_name("Korok Seed")), 1)
        self.collect_by_name(["Paraglider", "Hestu's Maracas"])
        tens = self.get_items_by_name("Korok Seed x10")
        self.collect(tens[:23])
        self.assertFalse(self.can_reach_location("Hestu - Weapon Slot 1"))
        self.collect(tens[23])
        self.assertTrue(self.can_reach_location("Hestu - Weapon Slot 1"))
        self.remove(tens[23])
        self.assertFalse(self.can_reach_location("Hestu - Weapon Slot 1"))


class StrictTest(BotWTestBase):
    options = {"rune_logic": "strict"}

    def test_all_four_runes(self):
        korok = next(l.name for l in self.multiworld.get_locations(1) if l.name.startswith("Korok Seed")
                     and l.parent_region.name == "Hyrule")
        self.collect_by_name(["Paraglider", *RUNES[:3]])
        self.assertFalse(self.can_reach_location(korok))
        self.collect_by_name("Cryonis")
        self.assertTrue(self.can_reach_location(korok))


class RegionLockTest(BotWTestBase):
    options = {"region_lock": True, "starting_regions": 3}

    def test_regions_open_with_their_map(self):
        self.assertEqual(len(self.world.start_maps), 3)
        first = self.world.start_maps[0].removesuffix(" Map")
        self.assertFalse(self.can_reach_region(first))
        self.collect_by_name("Paraglider")
        self.assertTrue(self.can_reach_region(first))
        for m in self.world.start_maps:
            self.assertTrue(self.can_reach_region(m.removesuffix(" Map")))
        closed = [r for r in ("Hebra", "Akkala", "Eldin") if f"{r} Map" not in self.world.start_maps]
        for r in closed:
            self.assertFalse(self.can_reach_region(r))

    def test_no_starting_region_is_cut_off(self):
        for n in range(1, 14):
            self.world.options.starting_regions.value = n
            for _ in range(200):
                left = {REGION_NAMES.index(m.removesuffix(" Map")) for m in self.world._starting_maps()}
                self.assertEqual(len(left), n)
                reached = [PLATEAU]
                for i in reached:  # (it grows)
                    reached += left & set(ADJACENT[i])
                    left -= set(reached)
                self.assertFalse(left)

    def test_ways_that_only_look_open(self):
        for a, b in (("Woodland", "Akkala"), ("Central", "Wasteland"), ("Central", "Gerudo"), ("Tabantha", "Gerudo")):
            i, j = REGION_NAMES.index(a), REGION_NAMES.index(b)
            self.assertNotIn(j, ADJACENT[i])
            self.assertNotIn(i, ADJACENT[j])

    def test_the_other_regions_a_quest_sends_link_to(self):
        self.collect_all_but(["Eldin Map", "Akkala Map"])
        for m in ("Eldin Map", "Akkala Map"):
            if m in self.world.start_maps:
                return
        self.assertTrue(self.can_reach_location("Locked Mementos"))
        self.assertFalse(self.can_reach_location("Robbie's Research"))
        self.assertFalse(self.can_reach_location("From the Ground Up"))
        self.assertFalse(self.can_reach_location("Captured Memories"))
        self.collect_by_name("Akkala Map")
        self.assertTrue(self.can_reach_location("Robbie's Research"))
        self.assertFalse(self.can_reach_location("From the Ground Up"))
        self.collect_by_name("Eldin Map")
        self.assertTrue(self.can_reach_location("From the Ground Up"))
        self.assertTrue(self.can_reach_location("Captured Memories"))


class QuestsTest(BotWTestBase):
    options = {"shop_sanity": True, "minigames": True}

    def test_quests_after_others(self):
        self.collect_by_name(["Paraglider", *RUNES])
        for name in ("Divine Beast Vah Naboris", "The Undefeated Champ", "Sand-Seal Rally", "Ice Delivery"):
            self.assertFalse(self.can_reach_location(name), name)
        self.assertTrue(self.can_reach_location("Divine Beast Vah Medoh"))
        self.collect_by_name("Gerudo Set")
        self.assertTrue(self.can_reach_location("Ice Delivery"))
        self.assertFalse(self.can_reach_location("Sand-Seal Rally"))
        self.collect_by_name("Thunder Helm")
        self.assertTrue(self.can_reach_location("Sand-Seal Rally"))

    def test_death_mountain(self):
        self.collect_by_name(["Paraglider", *RUNES])
        shop = next(l.name for l in self.multiworld.get_locations(1) if l.name.startswith("Shop - Rhondson"))
        for name in ("Vah Rudania Cleared", "Divine Beast Vah Rudania", "From the Ground Up", shop):
            self.assertFalse(self.can_reach_location(name), name)
        self.collect_by_name("Flamebreaker Set")
        for name in ("Vah Rudania Cleared", "Divine Beast Vah Rudania", "From the Ground Up", shop):
            self.assertTrue(self.can_reach_location(name), name)


class NoDLCTest(BotWTestBase):
    options = {"dlc": False, "shop_sanity": True}

    def test_only_what_the_base_game_has(self):
        on = {l.name for l in self.multiworld.get_locations(1)}
        self.assertIn("Locked Mementos", on)
        for name in ("EX Treasure: Dark Armor", "EX Strange Mask Rumors", "Chest - Lomei Labyrinth Island #7",
                     "EX The Champions' Ballad"):
            self.assertNotIn(name, on)
        # (Granté only sells most of his armor back)
        self.assertEqual(len([n for n in on if n.startswith("Shop - Granté")]), 2)
