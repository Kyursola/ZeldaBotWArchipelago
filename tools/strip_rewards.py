"""Checks give the Archipelago Item (ap_item.py) instead of their own reward: the chests, here the overworld's (a shrine's
and a Divine Beast's: real_rewards.py, one pack at a time), and what events give outside of quests: a Korok's seed, a
shrine's Spirit Orb, a Divine Beast's champion power. What isn't a check in the seed gets its own reward back as the game
reads it: real_rewards.py."""
import struct

import nin
from ap_item import NAME
from game import TITLE

HEART = "Obj_HeartUtuwa_A_01"
KOROK_FLOW = "EventFlow/Demo017_0.bfevfl"  # (in TITLE)
HEROES = {"RemainsWater": "Zora", "RemainsWind": "Rito", "RemainsFire": "Goron", "RemainsElectric": "Gerudo"}
GIFTS = {  # event pack (its flow has its name): the names in it that become the Archipelago Item's
    "Npc_DungeonPriest001": ["Obj_DungeonClearSeal"], "Demo033_0": ["Obj_DungeonClearSeal"],  # (a shrine's monk, its end)
    "ClearRemains": [f"Obj_HeroSoul_{hero}" for hero in HEROES.values()]}


def strip(objs, hearts=False):
    """every chest among a map unit's objects gives the Archipelago Item (hearts: the Heart Containers placed there become
    one too): ({HashId: what it gave}, how many objects changed)"""
    held, others = {}, 0
    for o in objs:
        name, p = o.get("UnitConfigName", ""), o.get("!Parameters")
        # (a shrine's small key too: an item of its own, or given back by the client - worlds/botw randomize_small_keys)
        if name.startswith("TBox") and isinstance(p, dict):
            held[o["HashId"]] = p.get("DropActor")
            p["DropActor"] = NAME
        elif hearts and name == HEART:
            o["UnitConfigName"] = NAME
            others += 1
        elif name == "LinkTagNAnd" and isinstance(p, dict) and p.get("SaveFlag") == "Get_Vagrant_BOKANGI":
            # (the Old Man's cabin chest, Chest - Temple of Time #4: the Warm Doublet's, made only while he hasn't given
            # it - cook his recipe first and the check was gone. A check now: always made. AP_Never: give_trigger.py)
            p["SaveFlag"] = "AP_Never"
            others += 1
    return held, len(held) + others


def rename(flow, names):
    """an event flow with some names in its string pool become the Archipelago Item's, in place: each is a length, the
    characters and a 0, so a shorter one fits where it was; (the flow, how many)"""
    d, n = bytearray(flow), 0
    for old in map(str.encode, names):
        o = 0
        while (o := d.find(struct.pack("<H", len(old)) + old + b"\0", o)) >= 0:
            d[o:o + len(old) + 3] = struct.pack("<H", len(NAME)) + NAME.encode().ljust(len(old) + 1, b"\0")
            o += len(old)
            n += 1
    assert n, names
    return bytes(d), n


def main(ov):
    chests = 0
    for u in ov.units:
        if u.rel:
            u.held, n = strip(u.objs)
            u.changed |= n > 0
            chests += len(u.held)
    title = ov.pack(TITLE)
    title[KOROK_FLOW], gifts = rename(title[KOROK_FLOW], ["Obj_KorokNuts"])
    for name, items in GIFTS.items():
        rel, flow = f"Event/{name}.sbeventpack", f"EventFlow/{name}.bfevfl"
        raw = ov.read(rel)
        pack = nin.Sarc(raw)
        pack[flow], n = rename(pack[flow], items)
        ov.write(rel, nin.yaz0_store(bytes(pack), nin.yaz0_align(raw)))
        gifts += n
    ov.log(f"rewards: {chests} chests of the overworld, {gifts} gifts of the Koroks, the shrines and the Divine Beasts")
