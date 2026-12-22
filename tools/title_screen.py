"""The title screen's "Archipelago <version>" line, over the game's in the bottom right corner, and "ARCHIPELAGO" in the
Breath of the Wild logo itself, under "BREATH OF THE WILD", there and on the loading screen.

The word is painted into the English logo's own textures, in the empty space under that line (the sword's tip only runs
down the left there), so it is part of the logo: its colour, its fades, and on the loading screen - whose logo is its
progress bar - it fills with the bar like the rest. Lettering in the logo's manner: heavy serif capitals, narrow and
tight, the first one larger, the edges weathered (Georgia Bold from Windows, shaped; a fixed seed: every build draws the
same). Every other byte of the layout archives stays where it was.
"""
import os
import random
import struct

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import nin
import textures
from game import BOOT
from world import version

WORD = "ARCHIPELAGO"
FONT = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "georgiab.ttf")
CREAM = (250, 247, 220)  # (the logo's lettering)
PICTURES = "timg/__Combined.bntx"
# texture: (its name, centre x, top y, capital height, widest) in its pixels - centred under "BREATH OF THE WILD", a little
# smaller than it, below its stacked "OF THE": 382 x 300 in the lettering's cream, 360 x 257 as a mask
TITLE = ("Logo_W_00^l", 258, 259, 21, 214)
LOADING = ("Logo2D_00^d", 228, 198, 18, 176)
LINE_UP = 21.0  # the layout's line spacing on that corner (Nintendo -324, DLC -303): one line above the top one


# ---- the version's line
def sections(d):
    """[(magic, name, start, end)] of a layout (BFLYT)"""
    o, out = struct.unpack_from("<H", d, 6)[0], []
    for _ in range(struct.unpack_from("<H", d, 0x10)[0]):
        size = struct.unpack_from("<I", d, o + 4)[0]
        out.append((d[o:o + 4], d[o + 0xC:o + 0x24].split(b"\0")[0].decode("ascii", "replace"), o, o + size))
        o += size
    return out


def add_line(layout, text):
    """the layout with a copy of its version pane, that text in it"""
    secs = sections(layout)
    _, _, start, end = next(s for s in secs if s[:2] == (b"txt1", "T_Version_00"))
    # after the last version pane's user data (usd1 tags the _TW panes for Taiwan only: a pane before it gets the tag)
    i = next(k for k, s in enumerate(secs) if s[:2] == (b"txt1", "T_AoCVersion_00_TW"))
    at = secs[i + 1 if secs[i + 1][0] == b"usd1" else i][3]
    words = text.encode("utf-16-le") + b"\0\0"
    pane = bytearray(layout[start:end])
    pane = pane[:struct.unpack_from("<I", pane, 0x64)[0]] + words
    pane += bytes(-len(pane) % 4)
    pane[0xC:0x24] = b"T_APVersion_00".ljust(0x18, b"\0")
    y, = struct.unpack_from("<f", pane, 0x30)
    struct.pack_into("<f", pane, 0x30, y + 2 * LINE_UP)  # (Savage Wind's line moves up one when the DLC is there)
    struct.pack_into("<HH", pane, 0x54, len(words), len(words))
    struct.pack_into("<I", pane, 0x80, 0)  # (no label, like the "Master Mode" pane: the layout's own text is shown)
    struct.pack_into("<I", pane, 4, len(pane))
    out = bytearray(layout[:at] + pane + layout[at:])
    struct.pack_into("<H", out, 0x10, len(secs) + 1)
    struct.pack_into("<I", out, 0x0C, len(out))
    return bytes(out)


# ---- the word
def word_mask(cap, widest):
    """the word as a mask whose capitals are `cap` pixels tall (cropped to its ink, a little margin)"""
    k = 4  # (drawn 4x, then scaled down: smooth edges)
    small = ImageFont.truetype(FONT, int(cap * k / 0.70))  # (Georgia's capitals: 0.70 of the size)
    big = ImageFont.truetype(FONT, int(cap * k * 1.22 / 0.70))
    parts = [(WORD[0], big)] + [(c, small) for c in WORD[1:]]
    wide = ImageDraw.Draw(Image.new("L", (1, 1))).textlength
    img = Image.new("L", (int(sum(wide(c, font=f) for c, f in parts) + 40 * k), int(cap * k * 2.2)), 0)
    draw, x, base = ImageDraw.Draw(img), 20 * k, int(cap * k * 1.7)
    for c, f in parts:
        draw.text((x, base), c, font=f, fill=255, anchor="ls")
        x += wide(c, font=f) - cap * k * 0.02
    img = img.crop(img.getbbox())
    img = img.resize((int(img.width * 0.86), img.height), Image.LANCZOS)  # (narrow, as the logo's)
    img = img.filter(ImageFilter.MaxFilter(3))  # (heavier)
    # weathered edges: a smooth random field, and the outline cut where it is low
    rnd = random.Random(7)
    noise = Image.new("L", (img.width // 6 + 1, img.height // 6 + 1))
    noise.putdata([rnd.randrange(256) for _ in range(noise.width * noise.height)])
    noise = noise.resize(img.size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
    edge = ImageChops.subtract(img, img.filter(ImageFilter.MinFilter(7)))
    img = ImageChops.subtract(img, ImageChops.multiply(edge, noise.point(lambda v: 255 if v < 92 else 0)))
    out = Image.new("L", (img.width + 8 * k, img.height + 8 * k))
    out.paste(img, (4 * k, 4 * k))
    out = out.resize((max(1, out.width // k), max(1, out.height // k)), Image.LANCZOS)
    return out.resize((widest, out.height), Image.LANCZOS) if out.width > widest else out  # (it has to fit under the line)


def paint(layouts, name, cx, top, cap, widest):
    """the word put into one of a layout archive's textures, in place"""
    data = layouts[PICTURES]
    t = textures.textures(data)[name]
    img, m = textures.decode(data, t), word_mask(cap, widest)
    x, y = cx - m.width // 2, top - (m.height - cap) // 2
    assert x >= 0 and x + m.width <= t.w and y + m.height <= t.h, "the word fits in the texture"
    if t.fmt >> 8 == 0x02:  # (a mask the layout tints)
        img = img.split()[0]
        img.paste(ImageChops.lighter(img.crop((x, y, x + m.width, y + m.height)), m), (x, y))
    else:
        word = Image.new("RGBA", m.size, CREAM + (0,))
        word.putalpha(m)
        img.alpha_composite(word, (x, y))
    layouts[PICTURES] = textures.encode(data, t, img)


def main(ov):
    # (neither layout archive is in the size table: the game sizes them from the file)
    raw, key, pane = ov.read("Pack/Title.pack"), "Layout/Title.sblarc", "blyt/Title_00.bflyt"
    files = nin.sarc(raw)
    layouts = nin.Sarc(files[key])
    paint(layouts, *TITLE)
    layouts[pane] = add_line(layouts[pane], f"Archipelago {version()}")
    files[key] = nin.yaz0_store(bytes(layouts), nin.yaz0_align(files[key]))
    ov.write("Pack/Title.pack", nin.sarc_write(files, raw))
    key = "Layout/Common.sblarc"
    layouts = nin.Sarc(ov.boot[key])
    paint(layouts, *LOADING)
    # (packed: Bootup.pack stays in memory, and one twice as big crashes the game as it starts)
    ov.boot[key] = nin.yaz0_pack(bytes(layouts), nin.yaz0_align(ov.boot[key]))
    ov.log(f'title screen: "Archipelago {version()}", "{WORD}" in the logo (in {BOOT} too: the loading screen)')
