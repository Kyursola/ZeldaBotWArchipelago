"""The runes as items: what their item-get scene shows. The game never hands out a rune with that scene (its terminals and
Purah have their own), so some of them have no picture and a Japanese placeholder for words there:
  - the Remote Bomb (+): the game's own icons, under the rune's name
  - the Sheikah Sensor (+): drawn in the manner of the other rune icons (a flat glyph; the "+" taken from Stasis +)
  - the descriptions: the game's own where it has one, else ours (texts.py)
"""
from PIL import Image, ImageDraw, ImageFilter

import textures
from texts import tr

COPIES = {"Obj_RemoteBomb": "Obj_RemoteBombBall", "Obj_RemoteBombLv2": "Obj_RemoteBombBall2"}
SENSOR = (255, 152, 48)  # (its own colour among the runes' magenta, ice blue, yellow, cyan)
# descriptions: the game's own text (@: another label of ActorType/PlayerItem) or ours
DESC = {
    "Obj_RemoteBomb": "@Obj_RemoteBombBall_MenuDesc",
    "Obj_RemoteBombLv2": "Ancient Sheikah explosive technology,\nimproved. Its bombs are more powerful\nand can be used again sooner.",
    "Obj_StopTimer": "@Obj_StopTimer_MenuDesc",
    "Obj_StopTimerLv2": "Ancient Sheikah technology that can stop\nan object's motion for a short time.\nImproved: it can now stop enemies too.",
    "Obj_Magnetglove": "Ancient Sheikah technology that lets you\nlift and move metallic objects, even\nones hidden under water.",
    "Obj_IceMaker": "@Obj_IceMaker_MenuDesc",
    "Obj_SheikSensor": "Ancient Sheikah technology that senses\nnearby shrines. Its signal grows stronger\nthe closer you are.",
    "Obj_SheikSensorLv2": "Ancient Sheikah technology, improved. It\ncan now seek out anything you've added\nto your Hyrule Compendium.",
}


def sensor_glyph(w, h):
    """a dot sending its signal out both ways (how the sensor reads, its waves either side), flat, drawn at 4x"""
    k = 4
    im = Image.new("RGBA", (w * k, h * k), SENSOR + (0,))
    draw, colour, cx, cy = ImageDraw.Draw(im), SENSOR + (255,), 0.5 * w * k, 0.5 * h * k
    r = 0.11 * w * k
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=colour)
    for r in (0.24 * w * k, 0.40 * w * k):
        for a in (-40, 140):  # (right, left)
            draw.arc((cx - r, cy - r, cx + r, cy + r), start=a, end=a + 80, fill=colour, width=int(0.075 * w * k))
    return im.resize((w, h), Image.LANCZOS)


def plus_mark(base, plus):
    """the "+" a rune's upgrade has on its icon: where the two icons differ, as its own layer"""
    out = Image.new("RGBA", base.size)
    a, b, o = base.load(), plus.load(), out.load()
    for y in range(base.height // 2 + 1, base.height):
        for x in range(base.width // 2 + 1, base.width):
            if a[x, y] != b[x, y] and min(b[x, y][:3]) > 180:
                o[x, y] = b[x, y]
    assert out.getbbox(), "the + of Stasis +"
    return out


def main(ov):
    rel = "UI/StockItem/{}.sbitemico".format
    for name, like in COPIES.items():
        ov.write(rel(name), ov.read(rel(like)))
    like = ov.read(rel("Obj_Magnetglove"))
    sensor = sensor_glyph(*textures.icon(like).size)
    ov.write(rel("Obj_SheikSensor"), textures.icon_like(like, sensor))
    # (the plus sits over the glyph's corner with a gap cut around it, as Stasis + has)
    plus = plus_mark(*(textures.icon(ov.read(rel(n))) for n in ("Obj_StopTimer", "Obj_StopTimerLv2")))
    gap = plus.split()[3].point(lambda v: 255 if v else 0).filter(ImageFilter.MaxFilter(9))
    sensor.putalpha(Image.composite(Image.new("L", sensor.size, 0), sensor.split()[3], gap))
    sensor.alpha_composite(plus)
    ov.write(rel("Obj_SheikSensorLv2"), textures.icon_like(like, sensor))
    for lang, msg in ov.messages.items():
        words = msg["ActorType/PlayerItem"]
        words.add({f"{actor}_Desc": words[t[1:]] if t[0] == "@" else tr(lang, t) for actor, t in DESC.items()})
    ov.log(f"runes: {len(COPIES) + 2} icons, {len(DESC)} descriptions")
