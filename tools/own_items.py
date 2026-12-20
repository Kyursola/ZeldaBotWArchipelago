"""What a check shows when its item is for you: the item itself, not the Archipelago Item. For every item of the world
(worlds/botw/items.py) but the traps, a look-alike: an actor Item_AP_<two characters> with the item's own name, words
and picture, in every language. It stands for the item as the Archipelago Item does (Savage Wind takes both out of the
pouch, and the item itself comes from the room): what a check shows changes, not how items arrive. Which check shows
which: tools/real_rewards.py and Savage Wind's runtime/ap_rewards.c.
  - a raw material: its own pack, so its own model too; anything else: the Archipelago Item's pack (a real weapon or
    armor would need room in its own page of the pouch)
  - an item with several copies that differ (Progressive ...): a look-alike for each

Reads the overlay folder's copies first (after shop_sanity.py and rune_items.py):
    botw_ap/.venv/Scripts/python -I tools/own_items.py "<Savage Wind>/extracted" <overlay folder>
"""
import copy
import os
import re
import struct
import sys
import types
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import byml  # noqa: E402
import nin  # noqa: E402
from ap_item import NAME, msbt_add, put, rstb_grow  # noqa: E402
from give_trigger import ITEMS as DEMO_ITEMS  # noqa: E402
from texts import langs, tr  # noqa: E402

CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"  # (one case: these are file names too, on Windows)
RUPEES = {20: "PutRupee_Red", 50: "PutRupee_Purple", 100: "PutRupee_Silver"}
SLOTS = {"WeaponPorchStockNum": ("Weapon Slot", "Room for one more weapon in your pouch.", "Weapon_Sword_001"),
         "BowPorchStockNum": ("Bow Slot", "Room for one more bow in your pouch.", "Weapon_Bow_001"),
         "ShieldPorchStockNum": ("Shield Slot", "Room for one more shield in your pouch.", "Weapon_Shield_001")}


def world_items():
    """worlds/botw/items.py's tables, without Archipelago: (ITEMS, ITEM_IDS)"""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "worlds", "botw", "items.py")

    class Kind:
        def __getattr__(self, name):
            return name
    had = sys.modules.get("BaseClasses")
    sys.modules["BaseClasses"] = types.SimpleNamespace(Item=object, ItemClassification=Kind())
    try:
        ns = {"__name__": "items"}
        exec(compile(open(path, encoding="utf8").read(), path, "exec"), ns)
    finally:
        sys.modules.pop("BaseClasses")
        if had:
            sys.modules["BaseClasses"] = had
    return ns["ITEMS"], ns["ITEM_IDS"]


def looks():
    """[(item's id, copy from 1, code, actor it looks like or None, how many, (our name, its {item}), our words, the
    picture's actor)], a code per item and copy: its place in the list (append only, as the items)"""
    items, ids = world_items()
    out, n = [], 0
    for name, (_, actions, *_rest) in items.items():
        if any(a.startswith("!trap") for a in actions):
            continue
        copies = max([int(a[1:a.index(" ")]) for a in actions if a[0] == "@"] or [1])
        for k in range(1, copies + 1):
            mine = [a.split(" ", 1)[1] if a[0] == "@" else a for a in actions if a[0] != "@" or a.startswith(f"@{k} ")]
            actor, count, ours, words, icon = None, 1, None, None, None
            gives = [a.split() for a in mine]
            plain = [g for g in gives if g[0][0] != "!"]
            demo = next((g for g in gives if g[0] == "!demo"), None)
            add = next((g for g in gives if g[0] == "!add"), None)
            sets = next((g for g in gives if g[0] == "!set"), None)
            if len(plain) > 1:  # (a set of armor: its middle piece speaks for it)
                actor, ours = next(g[0] for g in plain if g[0].endswith("_Upper")), "{item} (full set)"
            elif plain:
                g = plain[0][1:] if plain[0][0] == "givekey" else plain[0]
                actor, count = g[0], int(g[1])
            elif demo:
                actor = DEMO_ITEMS[int(demo[1]) - 1]
            elif add and add[1] in SLOTS:
                ours, words, icon = SLOTS[add[1]]
            elif add and add[1] == "CurrentRupee" and int(add[2]) in RUPEES:
                actor = RUPEES[int(add[2])]
            elif add and add[1] == "CurrentRupee":
                ours, words, icon = "{item} rupees", "Straight into your wallet.", "PutRupee_Gold"
                actor = None
                name_ = add[2]
            elif add and add[1] == "MasterSword_Add_Power":
                actor, ours, words = "Weapon_Sword_070", "{item} +", "The sword that seals the darkness\ngrows stronger."
            elif sets and sets[1] == "IsGet_Obj_Motorcycle":
                actor, words = "Obj_Motorcycle", "A Divine Beast all your own. It comes\nwhen you call it from the Sheikah Slate."
            elif sets and sets[1].startswith("AP_Region_"):
                ours, words, icon = "Map: {item}", "This region is now open to you.", "Obj_DRStone_Get"
                name_ = name[:-len(" Map")]
            elif sets and "_SmallKey" in sets[1]:
                actor, ours = "KeySmall", "{item} (" + re.search(r"\((.+) Shrine\)", name)[1].replace("{", "") + ")"
            elif name == "Full Recovery":
                ours, words, icon = "Full Recovery", "Your hearts are fully restored", "Obj_HeartUtuwa_A_01"
            else:
                raise SystemExit(f"{name}, copy {k}: what does it look like?")
            n += 1
            own = (ours, name_ if ours and "{item}" in ours and not actor else None)
            out.append((ids[name], k, CHARS[n // 36] + CHARS[n % 36], actor, count, own, words, icon or actor))
    return out


def main(ex, out):
    romfs = os.path.join(ex, "romfs")

    def src(rel):
        p = os.path.join(out, rel)
        return open(p if os.path.exists(p) else os.path.join(romfs, rel), "rb").read()

    def there(rel):
        return os.path.exists(os.path.join(out, rel)) or os.path.exists(os.path.join(romfs, rel))

    todo = looks()
    ai_raw = src("Actor/ActorInfo.product.sbyml")
    ai_d = nin.yaz0(ai_raw)
    ai = byml.read(ai_d)
    hashes, actors = ai["Hashes"], ai["Actors"]
    info = {a["name"]: a for a in actors}
    signed = type(hashes[0]).__name__ != "U32"
    template, title = src(f"Actor/Pack/{NAME}.sbactorpack"), nin.sarc(src("Pack/TitleBG.pack"))
    own_model, new, plain = set(), [], []
    for _, _, code, actor, _, _, _, icon in todo:
        n = f"Item_AP_{code}"
        assert n not in info, n
        like = actor if actor and actor.startswith("Item_") and info[actor]["profile"] == "Item" else NAME
        rel = f"Actor/Pack/{like}.sbactorpack"  # (a few of the game's are in TitleBG.pack only)
        tp = template if like == NAME else src(rel) if there(rel) else title[rel]
        pk = nin.sarc(tp)
        # (its ActorLink under the new name too, as ap_item.py does)
        pk[f"Actor/ActorLink/{n}.bxml"] = (pk.pop if like == NAME else pk.__getitem__)(f"Actor/ActorLink/{like}.bxml")
        put(out, f"Actor/Pack/{n}.sbactorpack", nin.yaz0_store(nin.sarc_write(pk, nin.sarc_aligns(nin.yaz0(tp))),
                                                               struct.unpack_from(">I", tp, 8)[0]))
        if like != NAME:
            own_model.add(n)
        e = copy.deepcopy(info[like])
        e["name"] = n
        for k in ("itemSellingPrice", "itemBuyingPrice"):
            if k in e:
                e[k] = type(e[k])(0)
        if "systemSameGroupActorName" in e:
            e["systemSameGroupActorName"] = ""
        pic = str(info.get(icon, {}).get("itemUseIconActorName") or "") or icon
        if not there(f"UI/StockItem/{pic}.sbitemico"):  # (the champions' powers, the Spirit Orb, the Travel Medallion)
            pic = NAME
            plain.append(icon)
        e["itemUseIconActorName"] = pic
        put(out, f"UI/StockItem/{n}.sbitemico", src(f"UI/StockItem/{pic}.sbitemico"))  # (as the Archipelago Item has)
        new.append((zlib.crc32(n.encode()), e))
    new.sort(key=lambda x: x[0])
    ha, aa, j = type(hashes)(), type(actors)(), 0
    for h, a in list(zip(hashes, actors)) + [(None, None)]:
        while j < len(new) and (h is None or new[j][0] < (h & 0xFFFFFFFF)):
            c = new[j][0]
            ha.append(type(hashes[0])(struct.unpack("<i", struct.pack("<I", c))[0] if signed else c))
            aa.append(new[j][1])
            j += 1
        if h is not None:
            ha.append(h)
            aa.append(a)
    ai["Hashes"], ai["Actors"] = ha, aa
    assert len(ha) == len(aa) == len(info) + len(todo)
    ai_new = byml.write(ai, struct.unpack_from("<H", ai_d, 2)[0])
    put(out, "Actor/ActorInfo.product.sbyml", nin.yaz0_store(ai_new, struct.unpack_from(">I", ai_raw, 8)[0]))
    sizes = {"Actor/ActorInfo.product.byml": len(ai_new) + 0x1000}
    # ---- the words
    def places(lang):
        pack = nin.sarc(src(f"Pack/Bootup_{lang}.pack"))
        return nin.msbt(nin.sarc(pack[f"Message/Msg_{lang}.product.ssarc"])["StaticMsg/LocationMarker.msbt"])
    towers = {v: k for k, v in places("USen").items() if k.startswith("Tower")}  # (a region: its tower's, in every language)
    for lang in langs(romfs):
        rel = f"Pack/Bootup_{lang}.pack"
        pack_raw = src(rel)
        pack = nin.sarc(pack_raw)
        mkey = f"Message/Msg_{lang}.product.ssarc"
        msg = nin.sarc(pack[mkey])
        have = {}
        for k, v in msg.items():
            if k.startswith("ActorType/") and k.endswith(".msbt"):
                for label, text in nin.msbt(v).items():
                    if label.endswith(("_Name", "_Desc")):
                        have.setdefault(label, text)
        labels, where = {}, places(lang)
        for _, _, code, actor, count, (ours, inner), words, _ in todo:
            base = have.get(f"{actor}_Name") or "" if actor else inner or ""
            if inner and f"{inner} Tower" in towers:
                base = where[towers[f"{inner} Tower"]]
            # ("{item} (Tah Muhl)": a shrine's name in it, the same in every language)
            name = ((base + ours[len("{item}"):]) if ours and re.fullmatch(r"\{item\} \([A-Z].*\)", ours) else
                    tr(lang, ours, item=base)) if ours else base
            desc = tr(lang, words) if words else have.get(f"{actor}_Desc") or ""
            assert name and desc, (lang, code, actor)
            labels[f"Item_AP_{code}_Name"] = f"{name} x{count}" if count > 1 else name
            labels[f"Item_AP_{code}_Desc"] = desc
        msg["ActorType/Item.msbt"] = msbt_add(msg["ActorType/Item.msbt"], labels)
        msg_new = nin.sarc_write(msg, nin.sarc_aligns(pack[mkey]))
        pack[mkey] = nin.yaz0_store(msg_new, struct.unpack_from(">I", pack[mkey], 8)[0])
        put(out, rel, nin.sarc_write(pack, nin.sarc_aligns(pack_raw)))
        sizes[f"Message/Msg_{lang}.product.sarc"] = len(msg_new) + 0x1000
    rel = "System/Resource/ResourceSizeTable.product.srsizetable"
    put(out, rel, rstb_grow(src(rel), sizes))
    print(f"own items: {len(todo)} look-alikes, {len(own_model)} with their own model; with the Archipelago Item's "
          f"picture, the game has none: {', '.join(plain)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
