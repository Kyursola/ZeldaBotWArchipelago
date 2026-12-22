"""Shop sanity: every shop slot of Hyrule (shops.py) sells its own Archipelago Item until it's bought, then the shop's own
good again.
  - its saved flag, AP_Shop_<hex>: the check. Buying the slot's Archipelago Item sets it (runtime/ap_event.c); buying one
    again (a list read before the flag went on) gives the good instead
  - an actor per slot, Item_AP_s<hex>: the Archipelago Item's model and picture, the good's price; in the messages the
    name "Archipelago Item" and a line on what the shop sells once it's bought, with room (ROOM) for Savage Wind to say
    what it really is, once it knows the seed (runtime/ui/ap_texts.mm)
  - counters: one ware of each slot's pile, in front, is the slot's Archipelago Item; a link tag on the slot's flag
    deletes it once it's bought and creates the good that stood there (Master Mode's own way to add enemies)
  - merchants' lists (Actor/ShopData/*.bshop in the shopkeeper's pack): the good's line names the slot's Archipelago Item,
    and has one in stock; Savage Wind reads them as the good's again once the slot's flag is on (runtime/ap_shop.c, from the
    overlay's ap_shops.txt: "<pack> <offset in the unpacked pack> <Archipelago Item> <good, or #how many>" a line, "- -
    <Archipelago Item> <good>" for every one)
  - mannequins keep their armor (they wear what they sell): buying it is the check
A slot nobody can count on buying ("unsold") keeps its good, and its flag.
"""
import copy
import math
import struct

import oead

import byml
import nin
from ap_item import NAME, named, write_actor
from overlay import crc
from shops import KEEP_LIST, shop_slots
from texts import tr

SIDECAR = "ap_shops.txt"
KILTON = "Npc_MamonoShop"  # (paid in mon)
WORDS = "Something for the multiworld. Once it's\nbought, this shop sells {good}\nhere again."
ROOM = {"Name": 64, "Desc": 320}  # (in characters: the text, then NULs)
MARK = 0x4150_0000  # (each stock's number while a list is written, to know where it is: equal ones may share a place)


def ware(slot, good=""):
    """the slot's Archipelago Item: its actor's name. (s: in a map unit it sorts after every look-alike, Item_AP_<two
    characters>, whatever a seed makes of those: byml.accepted.) On a merchant's list as long as the good's, at least"""
    return ("Item_AP_s" + slot["flag"].removeprefix("AP_Shop_")).ljust(len(good), "_")


def lists(ov, slots):
    """the merchants' lists: ({Archipelago Item: good}, ap_shops.txt's lines for them)"""
    wares, places, by_npc = {}, [], {}
    for s in slots:
        if s["kind"] == "shop" and s["npc"] not in KEEP_LIST:
            by_npc.setdefault(s["npc"], {})[s["item"]] = ware(s, s["item"])
    for npc, swap in sorted(by_npc.items()):
        rel = f"Actor/Pack/{npc}.sbactorpack"
        raw = ov.read(rel)
        files, stocks = nin.sarc(raw), []
        for k in [k for k in files if k.endswith(".bshop")]:
            io = oead.aamp.ParameterIO.from_binary(files[k])
            head, had = io.objects["Header"].params, []
            for t in range(head["TableNum"].v):
                table = io.objects[str(head[f"Table{t + 1:02d}"].v)].params
                for i in range(table["ColumnNum"].v):
                    good = str(table[f"ItemName{i + 1:03d}"].v)
                    if good in swap:
                        table[f"ItemName{i + 1:03d}"] = oead.FixedSafeString64(swap[good])
                        table[f"ItemLookGetFlg{i + 1:03d}"] = False  # (shown whether or not Link ever had one)
                        had.append((swap[good], table[f"ItemNum{i + 1:03d}"].v))
                        table[f"ItemNum{i + 1:03d}"] = oead.S32(MARK + len(had))
            shop = bytearray(io.to_binary())
            for n, (name, many) in enumerate(had, 1):
                mark = struct.pack("<i", MARK + n)
                assert shop.count(mark) == 1
                at = shop.index(mark)
                shop[at:at + 4] = struct.pack("<i", 1)
                stocks.append((k, at, name, many))
            ov.grew(k, len(shop) - len(files[k]))  # (the game makes its tables in there too: Kilton's five filled it)
            files[k] = bytes(shop)
        data = nin.sarc_write(files, nin.yaz0(raw))
        ov.write(rel, nin.yaz0_store(data, nin.yaz0_align(raw)), len(data))  # (stored: runtime/ap_shop.c reads it)
        for good, name in swap.items():
            at = data.find(name.encode() + b"\0")
            while at >= 0:
                places.append(f"{rel} {at} {name} {good}")
                wares[name] = good
                at = data.find(name.encode() + b"\0", at + 1)
        pack = nin.Sarc(data)
        places += [f"{rel} {pack.at(k) + at} {name} #{many}" for k, at, name, many in stocks]
    return wares, places


def in_front(ware, keeper):
    """how well a customer sees that ware of a pile: the farther from the shopkeeper, the better, then the higher"""
    (x, y, z), (kx, _, kz) = ware["Translate"], keeper["Translate"]
    return round(math.hypot(x - kx, z - kz), 1), round(float(y), 1), -ware["HashId"]


def counters(ov, slots):
    """the display shops': {Archipelago Item: good}"""
    todo, wares = {(s["npc"], s["item"]): s for s in slots if s["kind"] == "display"}, {}
    for u in ov.units:
        by, piles = {o["HashId"]: o for o in u.objs}, {}
        for o in by.values() if u.rel else ():
            sale = next((l for l in o.get("LinksToObj", ()) if l["DefinitionName"] == "ForSale" and l["DestUnitHashId"] in by),
                        None)
            if sale and not (o.get("!Parameters") or {}).get("EquipArmorName1"):
                keeper = by[sale["DestUnitHashId"]]
                piles.setdefault((keeper["UnitConfigName"], o["UnitConfigName"]), []).append((in_front(o, keeper), o, sale))
        for (npc, good), pile in sorted(piles.items()):
            s = todo.pop((npc, good), None)
            if not s:
                continue
            _, o, sale = max(pile, key=lambda w: w[0])
            item = copy.deepcopy(o) | {"UnitConfigName": ware(s), "HashId": ov.new_hash(f"{s['flag']}/ware"),
                                       "LinksToObj": [copy.deepcopy(sale)]}
            tag = {"!Parameters": {"IncrementSave": False, "MakeSaveFlag": 0, "NoChangeSignal": False,
                                   "SaveFlag": s["flag"], "SaveFlagOnOffType": 0},
                   "HashId": ov.new_hash(f"{s['flag']}/tag"), "SRTHash": 0, "Translate": copy.deepcopy(o["Translate"]),
                   "UnitConfigName": "LinkTagAnd",
                   "LinksToObj": [{"!Parameters": {"AppearFade": False}, "DefinitionName": "Create",
                                   "DestUnitHashId": o["HashId"]},
                                  {"DefinitionName": "Delete", "DestUnitHashId": item["HashId"]}]}
            u.objs.extend((item, tag))
            u.changed = True
            wares[ware(s)] = s["item"]
            ov.flags([f"MainField_{ware(s)}_{int(item['HashId'])}"], "saved")  # (bought once, never back)
    return wares


def main(ov):
    slots = shop_slots(ov)
    ov.flags([s["flag"] for s in slots], "saved")
    sold = [s for s in slots if not s["unsold"]]
    wares, places = lists(ov, sold)
    on_counters = counters(ov, sold)
    wares |= on_counters
    # the actors: the Archipelago Item's pack with a parameter list of its own (the good's price)
    raw = ov.read(f"Actor/Pack/{NAME}.sbactorpack")
    files = nin.sarc(raw)
    params = oead.aamp.ParameterIO.from_binary(files[f"Actor/ActorLink/{NAME}.bxml"]).objects["LinkTarget"].params
    params = files[f"Actor/GeneralParamList/{params['GParamUser'].v}.bgparamlist"]
    in_mon = {ware(s, s["item"]) for s in sold if s["npc"] == KILTON}
    for name, good in sorted(wares.items()):
        mon = int(ov.actors[good]["monsterShopBuyMamo"]) if name in in_mon else 0
        price = int(ov.actors[good].get("itemBuyingPrice", 0)) if good in ov.actors else 0
        if price <= 0 and not mon:
            ov.log(f"  {good} has no price: 10 rupees")
            price = 10
        mine = named(ov, raw, NAME, name)
        link = oead.aamp.ParameterIO.from_binary(mine[f"Actor/ActorLink/{name}.bxml"])
        link.objects["LinkTarget"].params["GParamUser"] = oead.FixedSafeString64(name)
        mine[f"Actor/ActorLink/{name}.bxml"] = bytes(link.to_binary())
        own = oead.aamp.ParameterIO.from_binary(params)
        own.objects["Item"].params["BuyingPrice"] = oead.S32(price)  # (a plain int is stored as a decimal number)
        own.objects["Item"].params["SellingPrice"] = oead.S32(0)
        if mon:
            own.objects["MonsterShop"] = oead.aamp.ParameterObject()
            own.objects["MonsterShop"].params["BuyMamo"] = oead.S32(mon)
            own.objects["MonsterShop"].params["SellMamo"] = oead.S32(0)
        mine[f"Actor/GeneralParamList/{name}.bgparamlist"] = bytes(own.to_binary())
        write_actor(ov, name, mine, raw)
        line = ov.actors.add(name, NAME, itemBuyingPrice=price, itemUseIconActorName=NAME)
        if mon:
            line |= {"monsterShopBuyMamo": byml.S32(mon), "monsterShopSellMamo": byml.S32(0)}
    # (an arrow, a plant or a fish laid out on a counter goes by the name of what it is in the pouch)
    called = {good: ov.actors[good].get("systemSameGroupActorName") or good for good in wares.values() if good in ov.actors}
    for lang, msg in ov.messages.items():
        labels = {}
        for name, good in wares.items():
            word = msg.actor(good) or msg.actor(called.get(good, good)) or tr(lang, "its own goods")
            said = {"Name": tr(lang, "Archipelago Item"), "Desc": tr(lang, WORDS, good=word)}
            labels |= {f"{name}_{what}": text.ljust(ROOM[what] - 1, "\0") for what, text in said.items()}
        msg["ActorType/Item"].add(labels)
    ov.write_text(SIDECAR, places + [f"- - {name} {good}" for name, good in sorted(wares.items())])
    ov.log(f"shops: {len(slots)} slots, {len(wares)} Archipelago Items ({len(on_counters)} on counters, "
           f"{sum('#' in p for p in places)} lines of the merchants' lists)")
