"""Pictures in the game's files, as Pillow images: Tegra's block linear pixels, BNTX textures, item icons, the layouts'
HUD textures, the map's tiles."""
import io
import os
import struct
from typing import NamedTuple

from PIL import Image

import nin

# texture formats: (bytes a pixel or a 4 x 4 block, that block's side, how it is read)
FORMATS = {0x02: (1, 1, "L"), 0x09: (2, 1, "LA"), 0x0b: (4, 1, "RGBA"), 0x1a: (8, 4, "DXT1"), 0x1c: (16, 4, "DXT5"),
           0x1d: (8, 4, "ATI1"), 0x1e: (16, 4, "ATI2")}


# ---- block linear: GOBs of 64 bytes x 8 rows, `bh` of them a block, 16 bytes at a time
def _places(row, h, bh):
    """where each line and each 16 bytes of a line are (added up: that piece's place)"""
    wide = (row + 63) // 64
    lines = [(y // (8 * bh) * wide * bh + y % (8 * bh) // 8) * 512 + y % 8 // 2 * 64 + y % 2 * 16 for y in range(h)]
    pieces = [(x, x // 64 * bh * 512 + x % 64 // 32 * 256 + x % 32 // 16 * 32, min(16, row - x)) for x in range(0, row, 16)]
    return lines, pieces


def deswizzle(data, w, h, bh, bpp):
    """rows of `bpp`-byte pixels from the texture's bytes"""
    row = w * bpp
    out = bytearray(row * h)
    lines, pieces = _places(row, h, bh)
    for y, line in enumerate(lines):
        for x, piece, n in pieces:
            out[y * row + x:y * row + x + n] = data[line + piece:line + piece + n]
    return bytes(out)


def swizzle(px, w, h, bh, bpp, size):
    """a texture's `size` bytes from its rows of pixels"""
    row, out = w * bpp, bytearray(size)
    lines, pieces = _places(row, h, bh)
    for y, line in enumerate(lines):
        for x, piece, n in pieces:
            out[line + piece:line + piece + n] = px[y * row + x:y * row + x + n]
    assert len(out) == size
    return bytes(out)


# ---- BNTX
class Texture(NamedTuple):
    fmt: int  # (a FORMATS key, then its kind: 1 unorm, 6 srgb...)
    w: int
    h: int
    bh: int  # GOBs a block
    at: int  # where its bytes are in the file
    size: int
    mips: int


def textures(data):
    """{name: Texture} of the BNTX in some unpacked file (its own, an item icon's, a layout's)"""
    out, base = {}, data.find(b"BNTX")
    o = base
    while base >= 0 and (o := data.find(b"BRTI", o + 1)) >= 0:
        ptr = lambda at: base + struct.unpack_from("<Q", data, at)[0]
        name = ptr(o + 0x60)
        name = data[name + 2:name + 2 + struct.unpack_from("<H", data, name)[0]].decode(errors="replace")
        fmt, w, h, bh, size = (struct.unpack_from("<I", data, o + k)[0] for k in (0x1c, 0x24, 0x28, 0x34, 0x50))
        out[name] = Texture(fmt, w, h, 1 << bh, ptr(ptr(o + 0x70)), size, struct.unpack_from("<H", data, o + 0x16)[0])
    return out


def _dds(four, w, h, blocks):
    """compressed blocks as a picture"""
    head = struct.pack("<4s7I44x2I4s20x5I", b"DDS ", 124, 0x81007, h, w, len(blocks), 0, 0, 32, 4, four, 0x1000, 0, 0, 0, 0)
    im = Image.open(io.BytesIO(head + blocks))
    im.load()
    return im


def decode(data, t):
    """a texture's picture, RGBA (one channel: in all four; two: red, then green in the others)"""
    bpp, side, kind = FORMATS[t.fmt >> 8]
    bw, rows = (t.w + side - 1) // side, (t.h + side - 1) // side
    px = deswizzle(data[t.at:t.at + t.size], bw, rows, t.bh, bpp)
    if side == 4:
        im = _dds(kind.encode(), bw * 4, rows * 4, px).crop((0, 0, t.w, t.h))
    else:
        im = Image.frombytes(kind, (t.w, t.h), px[:t.w * t.h * bpp])
    if kind in ("ATI2", "LA"):
        r, g = im.split()[:2]
        return Image.merge("RGBA", (r, g, Image.new("L", im.size, 0), r))
    if kind in ("ATI1", "L"):
        im = im.convert("L")
        return Image.merge("RGBA", (im,) * 4)
    return im.convert("RGBA")


def encode(data, t, img):
    """the file with another picture in a texture's place (formats without blocks: L, RGBA)"""
    bpp, side, kind = FORMATS[t.fmt >> 8]
    assert side == t.mips == 1 and img.mode == kind and img.size == (t.w, t.h)
    return data[:t.at] + swizzle(img.tobytes(), t.w, t.h, t.bh, bpp, t.size) + data[t.at + t.size:]


# ---- item icons (UI/StockItem/<actor>.sbitemico: a BNTX in a BFRES, one texture)
def icon(raw):
    """its picture (the map's tiles are files of that kind too)"""
    data = nin.yaz0(raw)
    return decode(data, *textures(data).values())


def icon_like(raw, img):
    """the icon's file with that picture"""
    data = nin.yaz0(raw)
    return nin.yaz0_store(encode(data, *textures(data).values(), img), nin.yaz0_align(raw))


# ---- the layouts' textures, the map
def hud(romfs):
    """{name: (its file's bytes, Texture)} of the game's layouts (Bootup.pack's and Layout/*): its map and HUD icons"""
    out = {}

    def look(data, depth=0):
        data = nin.yaz0(data)
        if data[:4] == b"SARC" and depth < 4:
            for v in nin.sarc(data).values():
                if v[:4] in (b"Yaz0", b"SARC", b"BNTX"):
                    look(v, depth + 1)
        elif data[:4] == b"BNTX":
            for name, t in textures(data).items():
                out.setdefault(name, (data, t))
    for p in (os.path.join(romfs, "Pack", "Bootup.pack"),
              *sorted(e.path for e in os.scandir(os.path.join(romfs, "Layout")))):
        with open(p, "rb") as f:
            look(f.read())
    return out


def glyph(found, name, colour):
    """a layout's icon as a shape in `colour`: two-channel ones (^t) keep theirs in green, the rest in alpha"""
    im = decode(*found[name])
    mask = im.split()[1] if name.endswith("^t") else im.split()[3]
    out = Image.new("RGBA", im.size, colour + (255,))
    out.putalpha(mask)
    return out.crop(mask.getbbox())


def map_tile(romfs, name):
    """one of the game's map tiles (UI/MapTex/MainField), 840 x 840"""
    with open(os.path.join(romfs, "UI", "MapTex", "MainField", name + ".sbmaptex"), "rb") as f:
        return icon(f.read()).convert("RGB")


def fitted(pic, side):
    """the picture without the room around it, as big as goes in a square of that side"""
    pic = pic.convert("RGBA")
    pic = pic.crop(pic.split()[3].getbbox())
    k = side / max(pic.size)
    return pic.resize((max(1, round(pic.width * k)), max(1, round(pic.height * k))), Image.LANCZOS)
