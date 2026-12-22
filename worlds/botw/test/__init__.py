"""Run from an Archipelago source checkout with this folder as worlds/botwsw: python -m pytest worlds/botwsw"""
from test.bases import WorldTestBase

from ..items import GAME


class BotWTestBase(WorldTestBase):
    game = GAME

    def collect_pool_but(self, *names):
        """every item of the pool but those (the events - a beast freed, the goal - only as they're reached)"""
        self.collect([i for i in self.multiworld.itempool if i.name not in names])
