"""What a check shows when its item is for you: the item itself, not the Archipelago Item. For every item of the world
(worlds/botw/items.py) but the traps, a look-alike: an actor Item_AP_<two characters> with the item's own name, words
and picture, in every language. It stands for the item as the Archipelago Item does (Savage Wind takes both out of the
pouch, and the item itself comes from the room): what a check shows changes, not how items arrive. Which check shows
which: real_rewards.py and Savage Wind's runtime/ap_rewards.c.
  - a raw material: its own pack, so its own model too; anything else: the Archipelago Item's pack (a real weapon or
    armor would need room in its own page of the pouch)
  - an item with several copies that differ (Progressive ...): a look-alike for each
  - one the game has no picture of (the champions' powers, the Spirit Orb...): item_pictures.py draws it
"""
from typing import NamedTuple

import item_pictures
import textures
from ap_item import NAME, named, write_actor
from game import TITLE
from texts import tr
from world import items

CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"  # (one case: these are file names too, on Windows)
CODE = len(NAME) - 2  # (where the code is in the actor's name)
RUPEES = {20: "PutRupee_Red", 50: "PutRupee_Purple", 100: "PutRupee_Silver", 300: "PutRupee_Gold"}
SLOTS = {"WeaponPorchStockNum": ("Weapon Slot", "Room for one more weapon in your pouch.", "Weapon_Sword_001"),
         "BowPorchStockNum": ("Bow Slot", "Room for one more bow in your pouch.", "Weapon_Bow_001"),
         "ShieldPorchStockNum": ("Shield Slot", "Room for one more shield in your pouch.", "Weapon_Shield_001")}


class Look(NamedTuple):
    item: str
    copy: int  # (from 1)
    code: str
    actor: str = ""  # what the item is in the game, whose name, words and picture it takes
    count: int = 1
    name: str = ""  # ours, {item}: the game's name for it
    words: str = ""  # ours
    icon: str = ""  # whose picture, if not the actor's
    item_is: str = ""  # {item}, if not the actor's name ("@": a place's label)

    def said(self, msg):
        """(its name, its words, what the game calls it) in that language's messages"""
        base = msg["StaticMsg/LocationMarker"][self.item_is[1:]] if self.item_is[:1] == "@" else \
            self.item_is or self.actor and msg.actor(self.actor) or ""
        shrine = self.item.partition("(")[2].removesuffix(" Shrine)")
        name = tr(msg.lang, self.name, item=base, shrine=shrine) if self.name else base
        words = tr(msg.lang, self.words) if self.words else msg.actor(self.actor, "Desc")
        assert name and words, (msg.lang, self.item)
        return f"{name} x{self.count}" if self.count > 1 else name, words, base


def _look(name, gives):
    """what an item that does this looks like: Look's values"""
    pouch = [g[1:] if g[0] == "givekey" else g for g in gives if g[0][0] != "!"]
    does = {g[0]: g[1:] for g in reversed(gives)}  # (the first of each)
    add, on, scene = does.get("!add", [""]), does.get("!set", [""])[0], does.get("!demo")
    if len(pouch) > 1:  # (a set of armor: its middle piece speaks for it)
        return dict(actor=next(actor for actor, _ in pouch if actor.endswith("_Upper")), name="{item} (full set)")
    if pouch:
        return dict(actor=pouch[0][0], count=int(pouch[0][1]))
    if scene:
        return dict(actor=items.SCENES[int(scene[0]) - 1])
    if add[0] in SLOTS:
        return dict(zip(("name", "words", "icon"), SLOTS[add[0]]))
    if add[0] == "CurrentRupee":
        return dict(actor=RUPEES[int(add[1])]) if int(add[1]) in RUPEES else \
            dict(name="{item} rupees", words="Straight into your wallet.", icon="PutRupee_Gold", item_is=add[1])
    if add[0] == "MasterSword_Add_Power":
        return dict(actor="Weapon_Sword_070", name="{item} +", words="The sword that seals the darkness\ngrows stronger.")
    if on == "IsGet_Obj_Motorcycle":
        return dict(actor="Obj_Motorcycle",
                    words="A Divine Beast all your own. It comes\nwhen you call it from the Sheikah Slate.")
    if on.startswith("AP_Region_"):  # (a region: its tower's name, which the game has in every language)
        return dict(name="Map: {item}", words="This region is now open to you.", icon="Obj_DRStone_Get",
                    item_is=f"@Tower{int(on[-2:]) + 1:02d}")
    if "_SmallKey" in on:
        return dict(actor="KeySmall", name="{item} ({shrine})")
    if name == "Full Recovery":
        return dict(name=name, words="Fills your hearts, at once or the next\ntime you're hurt.", icon=name)
    if name == items.SHARD:
        return dict(name=name, words="A piece of the Triforce. Gather enough of\nthem to win.", icon="Item_Ore_J")
    raise SystemExit(f"{name}: what does it look like?")


def code36(n):
    return CHARS[n // 36] + CHARS[n % 36]


def looks():
    """a look-alike for each item and each copy that differs. Its code is its place in the list (append only, as the
    items)"""
    out = []
    for name, item in items.ITEMS.items():
        if item.kind == "trap":
            continue
        acts = [(int(a[1:a.index(" ")]), a.split()[1:]) if a[0] == "@" else (0, a.split()) for a in item.gives]
        for copy in range(1, max([k for k, _ in acts] + [1]) + 1):
            n = len(out) + 1
            out.append(Look(name, copy, code36(n),
                            **_look(name, [a for k, a in acts if k in (0, copy)])))
    return out


def names(ov):
    """{language: {item: what it's called there}}, a region's Map: its tower"""
    return {lang: {x.item: x.said(msg)[2 if x.item in items.MAPS else 0] for x in looks()}
            for lang, msg in ov.messages.items()}


def main(ov):
    own, drawn, todo = 0, [], looks()
    picture = "UI/StockItem/{}.sbitemico".format
    for x in todo:
        name, like = f"Item_AP_{x.code}", NAME
        if x.actor.startswith("Item_") and ov.actors[x.actor]["profile"] == "Item":
            like, own = x.actor, own + 1
        rel = f"Actor/Pack/{like}.sbactorpack"
        raw = ov.read(rel) if ov.has(rel) else ov.pack(TITLE)[rel]  # (a few are only there)
        write_actor(ov, name, named(ov, raw, like, name), raw)
        icon = x.icon or x.actor
        shown = str(ov.actors[icon].get("itemUseIconActorName") or icon) if icon in ov.actors else icon
        if ov.has(picture(shown)):
            image = ov.read(picture(shown))
        else:
            image, shown = textures.icon_like(ov.read(picture(NAME)), item_pictures.draw(ov.hud, icon)), name
            drawn.append(icon)
        ov.write(picture(name), image)
        ov.actors.add(name, like, itemSellingPrice=0, itemBuyingPrice=0, systemSameGroupActorName="",
                      itemUseIconActorName=shown)
    for msg in ov.messages.values():
        labels = {}
        for x in todo:
            labels[f"Item_AP_{x.code}_Name"], labels[f"Item_AP_{x.code}_Desc"], _ = x.said(msg)
        msg["ActorType/Item"].add(labels)
    ov.log(f"your items: {len(todo)} look-alikes, {own} with their own model; {len(drawn)} pictures drawn")
