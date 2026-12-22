"""Every shop slot in Hyrule, from your own game files (shop sanity: tools/shop_sanity.py gives each one a saved flag,
tools/extract.py makes each one a check).

A slot is (shopkeeper actor, item actor):
  - merchants: the shop data in the shopkeeper's actor pack (Actor/ShopData/*.bshop: tables of items; traveling
    merchants, Beedle, Kilton, Granté, the ancient tech labs...); a display shop's data lists what is on its counter
  - display shops: the wares laid out on a counter, map objects linked "ForSale" to the shopkeeper (the town stores)
  - mannequins: an armor shop's mannequin (ForSale too) sells the armor it wears (its EquipArmorName1)
Left out: what isn't a shop - the horse stables' styling, Symin's photos, the Great Fairies' upgrades, Hateno's dye shop.
"unsold": nobody can count on buying it, so it's never a check (it only keeps its id) - on a list its merchant never opens
(the counter shops' and Rhondson's dummies, the travelers saved from monsters), or most of Granté's armor (KEEP_LIST: his
list stays as the game has it), shown only to a Link who had it once: what gives it the first time holds something else.

A shopkeeper's talk is an event named after its actor (its own event flow), so Savage Wind can tell who sold what: the
first time Link comes out of one of those talks with more of an item that shopkeeper sells, it sets the slot's saved
flag AP_Shop_<crc32 of "shopkeeper/item", 8 hex digits> (runtime/ap_event.c) - the check. The shops still sell what
they sold.
"""
import os
import re
import sys
import zlib

import oead

import flows
import nin
from game import Game

NOT_SHOPS = re.compile(r"HorseAssociationCustum|^Self_HorseAssociationCustum$|^Npc_AncientAssistant001$|^Npc_DressFairy_"
                       r"|^Npc_HatenoVillage001$"  # (stable styling, Symin's photos, Great Fairies, the dye shop)
                       r"|^Npc_AncientDoctor(_Hateno)?$")  # (Purah's and Robbie's lists: only the Ancient Oven sells)


def flag_name(npc, item):
    return f"AP_Shop_{zlib.crc32(f'{npc}/{item}'.encode()):08x}"


# the game's filler for a list a shop never shows (its Cooking and Compound tables, a counter shop's list): no one sells it
PLACEHOLDER = "Item_Roast_03"
# merchants whose list keeps its goods (tools/shop_sanity.py puts Archipelago Items on the others', always shown): Granté,
# in Tarrey Town, dresses his mannequins from his, and an Archipelago Item there crashed the game as the shop came near
# (even one built from the armor's own actor). Buying the good itself is his checks (runtime/ap_event.c)
KEEP_LIST = {"Npc_AncientAssistant003"}
SERIES = ("Armor_014_", "Armor_046_", "Armor_048_")  # (in his list once Link has that set: his flow's HasSpecificArmorSeries)
TALKS_IN = {"Npc_FaronWoods009": "MiniGame_HorsebackArchery"}  # merchants another flow talks for


def bshop_items(data):
    """{item: whether the shop only ever sells it back} of a shop data file (AAMP), in its order. Sold back
    (ItemLookGetFlg wherever it is in the tables): it is in the list only once Link has had one"""
    io = oead.aamp.ParameterIO.from_binary(data)
    h = io.objects["Header"].params
    out = {}
    for t in range(h["TableNum"].v):
        if str(h[f"Table{t + 1:02d}"].v) in ("Cooking", "Compound"):
            continue  # (tables no shop shows)
        o = io.objects[str(h[f"Table{t + 1:02d}"].v)].params
        for i in range(o["ColumnNum"].v):
            n, back = str(o[f"ItemName{i + 1:03d}"].v), bool(o[f"ItemLookGetFlg{i + 1:03d}"].v)
            if n != PLACEHOLDER:
                out[n] = out.get(n, True) and back
    return out


class Flows:
    """the game's event flows by name (its own files' and the title pack's), read once each"""
    def __init__(self, game):
        self.game, self.known = game, {}
        self.packs = {rel.rsplit("/", 1)[1].removesuffix(".sbeventpack"): rel for rel in game.files("Event", ".sbeventpack")}
        self.title = {k[len("EventFlow/"):-len(flows.EXT)] for k in game.title if k.startswith("EventFlow/")}

    def __contains__(self, name):
        return name in self.packs or name in self.title

    def __getitem__(self, name):
        if name not in self.known:
            data, key = None, f"EventFlow/{name}{flows.EXT}"
            if name in self.packs:
                data = nin.sarc(self.game.read(self.packs[name])).get(key)
            if not data and name in self.title:
                data = self.game.title[key]
            self.known[name] = flows.read(data).flowchart if data else None
        return self.known[name]

    def opens_a_list(self, name):
        """whether some talk of that flow gets to a buying list (or the Ancient Oven's), not only to a counter's wares"""
        seen, todo = set(), [(name, ep.main_event.v) for ep in getattr(self[name], "entry_points", ())]
        while todo:
            flow, e = todo.pop()
            if e is None or (flow, e.name) in seen:
                continue
            seen.add((flow, e.name))
            act, _ = flows.action(e)
            if act == "Demo_ManufactItem" or act == "Demo_SellItem" and flow != "DisplayShop":
                return True
            todo += [(flow, x) for x in flows.after(e)]
            if hasattr(e.data, "entry_point_name"):
                other = e.data.res_flowchart_name or flow
                if other in self:
                    todo += [(other, ep.main_event.v) for ep in self[other].entry_points if ep.name == e.data.entry_point_name]
        return False


def shop_slots(game):
    """[{npc, item, flag, kind ('shop' / 'display' / 'mannequin'), pos (x, z) or None, unsold}], sorted"""
    talks = Flows(game)
    slots, pos, unsold = {}, {}, set()  # (pos: a shopkeeper's, or his ware's where it stands on a counter)
    for npc in sorted(e.name.removesuffix(".sbactorpack") for e in os.scandir(game.original("Actor/Pack"))):
        if NOT_SHOPS.search(npc):
            continue
        files = nin.sarc(Game.read(game, f"Actor/Pack/{npc}.sbactorpack"))
        if not any(k.startswith("Actor/AIProgram/") and b"BuyItem" in v for k, v in files.items()):
            continue  # (an actor whose AI can't sell: its list is never shown)
        if npc not in talks:
            continue  # (only shopkeepers whose talk is an event of their own: the runtime knows them by it)
        listed = talks.opens_a_list(TALKS_IN.get(npc, npc))
        for k, v in files.items():
            if k.endswith(".bshop"):
                for item, back in bshop_items(v).items():
                    slots.setdefault((npc, item), "shop")
                    if not listed or npc in KEEP_LIST and (back or item.startswith(SERIES)):
                        unsold.add((npc, item))
    for u in game.units:
        by = {o["HashId"]: o for o in u.objs}
        for o in u.objs:
            if o["UnitConfigName"] not in pos:  # (where a shopkeeper stands; traveling merchants have no place)
                pos[o["UnitConfigName"]] = (o["Translate"][0], o["Translate"][2])
            sale = [l for l in o.get("LinksToObj", []) if l["DefinitionName"] == "ForSale" and l["DestUnitHashId"] in by]
            if sale:  # (sold by the first shopkeeper it is linked to, if more than one)
                npc = by[sale[0]["DestUnitHashId"]]["UnitConfigName"]
                p = o.get("!Parameters") or {}
                if p.get("EquipArmorName1"):
                    ware, how = p["EquipArmorName1"], "mannequin"
                else:
                    ware, how = o["UnitConfigName"], "display"
                slots[(npc, ware)] = how
                pos.setdefault((npc, ware), (o["Translate"][0], o["Translate"][2]))
                unsold.discard((npc, ware))
    return [dict(npc=n, item=i, flag=flag_name(n, i), kind=k, pos=pos.get((n, i), pos.get(n)),
                 unsold=(n, i) in unsold)
            for (n, i), k in sorted(slots.items()) if n in talks]


if __name__ == "__main__":
    import collections
    s = shop_slots(Game(sys.argv[1]))
    print(len(s), collections.Counter(x["kind"] for x in s), sum(x["pos"] is None for x in s), "without a place,",
          sum(x["unsold"] for x in s), "unsold")
    assert len({x["flag"] for x in s}) == len(s), "names collide"
