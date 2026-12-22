"""What running seeds, saves and the game's overlay count on: ids and event numbers never change."""
import unittest
import zlib

from ..items import BANNERS, FILLER, ITEM_BASE, ITEM_IDS, ITEMS, SCENES, TRAPS
from ..locations import LOC_BASE, LOC_IDS, LOCATIONS, PLATEAU
from ..logic import NEEDS, need
from ..options import PRESETS, BotWOptions


class DataTest(unittest.TestCase):
    def test_item_ids_are_append_only(self):
        # (the 362 items of 0.8.4, in order: a new one goes last)
        self.assertEqual(zlib.crc32("\n".join(list(ITEMS)[:362]).encode()), 0x4D987D93)
        self.assertEqual(list(ITEM_IDS.values()), list(range(ITEM_BASE, ITEM_BASE + len(ITEMS))))

    def test_banners_are_append_only(self):
        self.assertEqual(zlib.crc32("\n".join(BANNERS[:83]).encode()), 0x193A8117)
        self.assertEqual(len(SCENES), 32, "a new scene would move every banner")
        self.assertLessEqual(len(SCENES) + len(BANNERS), 127, "AP_Q128 is the sync entry")
        for i, name in enumerate(BANNERS):
            self.assertEqual(ITEMS[name].gives[0], f"!msg {len(SCENES) + 1 + i}")

    def test_every_item_does_something(self):
        for name, item in ITEMS.items():
            self.assertTrue(item.gives, name)

    def test_location_ids_are_flag_hashes(self):
        self.assertEqual(len(LOC_IDS), len(LOCATIONS))
        self.assertEqual(len({l["hash"] for l in LOCATIONS}), len(LOCATIONS))
        for l in LOCATIONS:
            if "min" not in l:  # (a count's checks share one flag: their hash is another's)
                self.assertEqual(l["hash"], zlib.crc32(l["flag"].encode()), l["name"])
            self.assertEqual(LOC_IDS[l["name"]], LOC_BASE + l["hash"])

    def test_every_check_is_somewhere(self):
        for l in LOCATIONS:
            self.assertEqual(l["name"], " ".join(l["name"].split()))
            nowhere = l["category"] == "Compendium" or "(traveling)" in l["name"]
            self.assertEqual(l["pos"] is None, nowhere, l["name"])
            if l["pos"] is None:
                self.assertEqual(l["region"], -1, l["name"])
            self.assertFalse(l["plateau"] and l["region"] != PLATEAU, l["name"])

    def test_logic_names_exist(self):
        names = {l["name"] for l in LOCATIONS}
        for l in LOCATIONS:
            n = need(l)
            for item in n.all | n.any:
                self.assertTrue(item in ITEMS or item == "Camera" or item.endswith(" Freed"), (l["name"], item))
        for start in NEEDS:
            self.assertTrue(any(name == start or name.startswith(start + " ") for name in names), start)

    def test_filler_and_traps(self):
        self.assertFalse({n for items in FILLER.values() for n in items} & set(TRAPS))
        options = BotWOptions.type_hints
        self.assertEqual(set(options["filler_weights"].default), set(FILLER))
        self.assertEqual(set(options["trap_weights"].default), set(TRAPS))

    def test_presets_are_valid(self):
        for preset, values in PRESETS.items():
            for name, value in values.items():
                with self.subTest(preset=preset, option=name):
                    BotWOptions.type_hints[name].from_any(value)
