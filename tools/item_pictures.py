"""Pictures of the items the game has none of, only something its menus draw out of layers, moving: the champions' powers,
the Spirit Orb, the Travel Medallion. Here are those layers, from your own game files, put together once and for all.
Places and sizes are the menus' (Layout/Common.sblarc in Bootup.pack: PaEiketuEf*, PaAkashiEf, PaWarpEfDLC), whose cell
of the pouch is 84 wide. And ours: the Full Recovery's, out of the hearts on the screen."""
from PIL import Image, ImageChops, ImageFilter

import textures

SIDE = 144  # (an item's picture)
K = 4 * SIDE / 84  # (drawn four times as big)
# each champion's: the symbol's number, then the colours of the flame (edge, inside), the ball (rim, inside), the symbol
CHAMPIONS = {"Goron": (0, (232, 72, 150), (214, 36, 52), (236, 84, 62), (150, 18, 14), (255, 226, 222)),
             "Zora": (1, (46, 200, 178), (24, 128, 200), (40, 156, 214), (14, 78, 92), (222, 255, 253)),
             "Rito": (2, (150, 236, 40), (92, 206, 106), (120, 220, 140), (34, 92, 50), (232, 255, 224)),
             "Gerudo": (3, (226, 216, 10), (204, 140, 6), (228, 178, 40), (104, 74, 10), (255, 240, 218))}
ORB = ((104, 92, 96), (40, 32, 36), (150, 128, 170), (52, 32, 92), (176, 166, 214))
MEDALLION = ((0, 84, 255), (40, 120, 236), (190, 226, 255))
HEARTS = ((92, 8, 14), (255, 74, 66), (206, 18, 30))  # (their edge, their top, their point)


class Canvas:
    def __init__(self, hud):
        self.hud, self.side = hud, 4 * SIDE
        self.im = Image.new("RGBA", (self.side,) * 2)

    def mask(self, name, size, x=0, y=0, turn=0, channel=None):
        """a texture's shape on the canvas: so wide, its middle so far from the canvas' (up is more)"""
        shape = textures.decode(*self.hud[name]).split()[channel if channel is not None else 1 if name.endswith("^t") else 3]
        w = round(size * K)
        shape = shape.resize((w, round(w * shape.height / shape.width)), Image.BICUBIC).rotate(turn, Image.BICUBIC, True)
        out = Image.new("L", self.im.size)
        out.paste(shape, (round(self.side / 2 + x * K - shape.width / 2), round(self.side / 2 - y * K - shape.height / 2)))
        return out

    def paint(self, colour, mask, strength=1.0):
        """a colour, or a picture, through that shape"""
        top = Image.new("RGBA", self.im.size, colour) if isinstance(colour, tuple) else colour.convert("RGBA")
        top.putalpha(mask.point(lambda v: round(v * strength)))
        self.im.alpha_composite(top)

    def done(self):
        return self.im.resize((SIDE, SIDE), Image.LANCZOS)


def shade(value, low, high):
    """a colour for each value (0: low, 255: high)"""
    return Image.merge("RGB", [value.point([a + (b - a) * v // 255 for v in range(256)]) for a, b in zip(low, high)])


def ball(c, rim, inside, y):
    """a ball of glass, 48 wide: darker inside, a thin rim, a light on its upper left"""
    round_, middle = c.mask("Circle64_00^s", 48, y=y), c.mask("Nt_EnvGlowBall_00^s", 50, y=y)
    middle = middle.filter(ImageFilter.GaussianBlur(4 * K))
    c.paint(shade(middle, rim, inside), round_)
    c.paint(tuple((v + 255) // 2 for v in rim), c.mask("Nt_EnvGlow_00^d", 58, y=y), 0.55)


def flame(c, edge, inside, y, turn):
    """what burns around the ball, higher above it, its outline torn by the menu's smoke; and its glow, below"""
    heat = ImageChops.lighter(c.mask("Circle64_00^s", 60, y=y + 3), c.mask("Circle64_00^s", 32, 3, y + 26))
    heat = heat.filter(ImageFilter.GaussianBlur(6 * K))
    smoke = ImageChops.multiply(c.mask("FireAlbedo_05+r", 190, 20, -20, turn), heat.point([min(255, v * 3) for v in range(256)]))
    heat = ImageChops.add(heat, smoke.point([v * 5 // 4 for v in range(205)] + [255] * 51), 1, -100)
    heat = heat.filter(ImageFilter.GaussianBlur(K / 3))
    c.paint(shade(heat.point([max(0, min(255, (v - 30) * 3)) for v in range(256)]), edge, inside),
            heat.point([max(0, min(255, (v - 30) * 24)) for v in range(256)]))
    glow, up = c.mask("Nt_EnvOutGlow_00^t", 66, y=y), Image.linear_gradient("L").resize(c.im.size)
    c.paint(edge, ImageChops.multiply(glow, up), 0.8)


def power(c, who, more):
    n, edge, inside, rim, dark, symbol = CHAMPIONS[who]
    flame(c, edge, inside, -6, 90 * n)
    ball(c, rim, dark, -6)
    kind = "DLC" if more else ""
    if more:
        for size in (47, 40, 30):
            ring = c.mask("Test_G_Beam^t", size, y=-6, turn=size * 3)
            c.paint((255, 238, 40), ring.point([max(0, min(255, (v - 110) * 3)) for v in range(256)]))
    c.paint(rim, c.mask(f"Nt_IconSinJuNew{kind}Sh_0{n}^d", 60, y=-7), 1.0)
    c.paint(symbol, c.mask(f"Nt_IconSinJuNew{kind}_0{n}^d", 60, y=-7))
    c.paint((255, 255, 255), c.mask("Nt_EnvCirclelight_00^t", 30, -12, 6, 45), 0.4)


def spirit_orb(c):
    halo, dark, rim, inside, mark = ORB
    c.paint(halo, c.mask("Nt_EnvGlowBall_00^s", 68), 0.35)
    ball(c, rim, inside, 0)
    half = c.mask("HyruleMark^d", 29 * 0.68, -29 * 0.34, -2)
    c.paint(mark, ImageChops.lighter(half, half.transpose(Image.FLIP_LEFT_RIGHT)), 0.85)
    c.paint((255, 255, 255), c.mask("Nt_EnvCirclelight_00^t", 30, -12, 12, 45), 0.4)


def medallion(c):
    glow, dark, light = MEDALLION
    c.paint(glow, c.mask("Sd_MapWarpDLC_02^t", 84).point([min(255, 2 * v) for v in range(256)]), 0.8)
    for part in ("Core", "Text", "Out", "Frame"):
        name = f"DLC_WarpMarker_003_5_{part}^t"
        c.paint(shade(c.mask(name, 78, channel=0), dark, light), c.mask(name, 78))


def hearts(c):
    edge, top, point = HEARTS
    light = Image.linear_gradient("L").resize(c.im.size)
    for size, x, y in ((58, -21, 9), (58, 21, 9), (86, 0, -7)):  # (the shape is the middle half of its texture)
        heart = lambda grown=0, up=0: c.mask("Nt_HeartNewMasterS_00^t", size + grown, x, y + up)
        c.paint(edge, heart(9))
        c.paint(shade(light.point([max(0, min(255, (v - 70) * 2)) for v in range(256)]), top, point), heart())
        shine = ImageChops.subtract(heart(-14), heart(-14, -3.5))
        c.paint((255, 236, 230), shine.filter(ImageFilter.GaussianBlur(K / 2)), 0.75)


def draw(hud, actor):
    """that item's picture, 144 x 144"""
    c = Canvas(hud)
    if "HeroSoul" in actor:
        power(c, actor.rpartition("_")[2], "DLC" in actor)
    else:
        {"Obj_DungeonClearSeal": spirit_orb, "Obj_WarpDLC": medallion, "Full Recovery": hearts}[actor](c)
    return c.done()
