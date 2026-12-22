"""The "Archipelago Item" (actor Item_AP_00), a new item of the pouch made from the Star Fragment (its model, its sparkle)
and Archipelago's logo. Every check gives it in place of its own reward (strip_rewards.py, quest_rewards.py), or a
look-alike of the item it holds (own_items.py), and Savage Wind takes it out of the pouch at once."""
import os

from PIL import Image

import nin
import textures
from texts import tr

NAME, LIKE = "Item_AP_00", "Item_Ore_J"
TEXT = {"Name": "Archipelago Item",
        "Desc": "Something found for the multiworld. Whoever it\nbelongs to - you or another player - Archipelago\nis sending it on its way."}
_HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = next(p for p in (os.path.join(_HERE, "..", *d, "archipelago.png") for d in (("launcher", "payload"), ("payload",)))
            if os.path.exists(p))  # (from source, in the launcher)


def named(ov, raw, like, name):
    """an actor's pack for another name: {file: bytes} (the game finds an actor's parts through its ActorLink)"""
    files = nin.sarc(raw)
    files[f"Actor/ActorLink/{name}.bxml"] = files.pop(f"Actor/ActorLink/{like}.bxml")
    return files


def write_actor(ov, name, files, like):
    ov.write(f"Actor/Pack/{name}.sbactorpack", nin.yaz0_store(nin.sarc_write(files, nin.yaz0(like)), nin.yaz0_align(like)))


def icon(raw):
    """the Star Fragment's icon faded under the logo, so that it still reads as an item of the game"""
    pic = textures.icon(raw)
    pic.putalpha(pic.split()[3].point(lambda a: a // 4))
    side = int(pic.width * 0.86)
    with Image.open(LOGO) as logo:
        pic.alpha_composite(logo.convert("RGBA").resize((side, side), Image.LANCZOS), ((pic.width - side) // 2,) * 2)
    return textures.icon_like(raw, pic)


def main(ov):
    raw = ov.read(f"Actor/Pack/{LIKE}.sbactorpack")
    write_actor(ov, NAME, named(ov, raw, LIKE, NAME), raw)
    ov.write(f"UI/StockItem/{NAME}.sbitemico", icon(ov.read(f"UI/StockItem/{LIKE}.sbitemico")))
    ov.actors.add(NAME, LIKE, itemSellingPrice=0, itemBuyingPrice=0)
    for lang, msg in ov.messages.items():
        msg["ActorType/Item"].add({f"{NAME}_{k}": tr(lang, v) for k, v in TEXT.items()})
    ov.log(f"Archipelago Item: {NAME}, in {len(ov.messages)} languages")
