"""Universal Tracker makes the world again from the slot data alone: the same checks at the least, the same logic."""
import json
from argparse import Namespace

from BaseClasses import CollectionState, MultiWorld
from worlds.AutoWorld import call_all

from . import BotWTestBase
from ..items import GAME

STEPS = ("generate_early", "create_regions", "create_items", "set_rules", "connect_entrances", "generate_basic")


def tracked(slot_data):
    from .. import BotWWorld
    mw = MultiWorld(1)
    mw.game, mw.player_name = {1: GAME}, {1: "Link"}
    mw.generation_is_fake = True
    mw.re_gen_passthrough = {GAME: BotWWorld.interpret_slot_data(slot_data)}
    mw.set_seed(99)
    mw.set_options(Namespace(**{n: {1: o.from_any(o.default)} for n, o in BotWWorld.options_dataclass.type_hints.items()}))
    mw.state = CollectionState(mw)
    for step in STEPS:
        call_all(mw, step)
    return mw


class TrackerTest(BotWTestBase):
    options = {"koroks": 30, "chests": 10, "region_lock": True, "rune_logic": "strict", "randomize_small_keys": True,
               "shop_sanity": True, "shop_types": ["Beedle"], "master_sword_hearts": 11, "goal": "memories",
               "korok_seeds_per_item": 5, "hestu_max_price": 12}

    def test_the_same_world(self):
        slot_data = json.loads(json.dumps(self.world.fill_slot_data()))
        mw = tracked(slot_data)
        mine = {l.name for l in self.multiworld.get_locations(1)}
        theirs = {l.name for l in mw.get_locations(1)}
        self.assertFalse(mine - theirs)
        self.assertEqual(len([n for n in theirs if n.startswith("Korok Seed - ")]), 900)
        mw.precollected_items[1] = []
        for names in (["Paraglider"], ["Paraglider", "Magnesis", "Cryonis", "Progressive Stasis", "Progressive Remote Bomb"]):
            states = []
            for w in (self.multiworld, mw):
                state = CollectionState(w)
                for name in names + self.world.start_maps:
                    state.collect(w.worlds[1].create_item(name), True)
                state.sweep_for_advancements([l for l in w.get_locations(1) if l.address is None])
                states.append({n for n in mine if w.get_location(n, 1).can_reach(state)})
            self.assertEqual(*states)

    def test_a_seed_of_before(self):
        old = {"options": {"koroks": 1, "chests": 0, "hestu": 1, "region_lock": 0}, "master_sword_hearts": 10,
               "rune_logic": 1, "goal": 0, "required_champion_powers": 4}
        names = {l.name for l in tracked(old).get_locations(1)}
        self.assertEqual(len([n for n in names if n.startswith("Korok Seed - ")]), 900)
        self.assertFalse([n for n in names if n.startswith("Chest - ")])
