"""The in-game map tracker's icons, from your own game files: a 64 px picture for each kind of check, side by side in
ap_map_icons.png (Savage Wind runtime/ui/ap_map.mm; map_points.py's KINDS, in that order), each with a dark rim so it
reads over the map."""
import io

from PIL import Image, ImageFilter

import textures

SIZE = 64
# shrine, Korok, chest, shop, quest, tower, other: an item's icon, or a layout's glyph in a colour
ART = [("Nt_MapDungeonNewL_03^t", (130, 220, 255)), "Obj_KorokNuts", ("Nt_StampIconTBoxL_00^s", (240, 205, 120)), "PutRupee",
       "Obj_ProofBook", ("Nt_MapTowerNewL_00^t", (255, 170, 100)), "Obj_ProofGiantKiller"]


def main(ov):
    hud = textures.hud(ov.romfs)
    sheet = Image.new("RGBA", (SIZE * len(ART), SIZE))
    for i, what in enumerate(ART):
        pic = textures.icon(ov.read(f"UI/StockItem/{what}.sbitemico")) if isinstance(what, str) else textures.glyph(hud, *what)
        pic = textures.fitted(pic, SIZE - 12)
        at = (SIZE - pic.width) // 2, (SIZE - pic.height) // 2
        rim = Image.new("RGBA", (SIZE, SIZE))
        rim.paste((8, 12, 14, 230), at, pic.split()[3])
        cell = rim.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1))
        cell.alpha_composite(pic, at)
        sheet.paste(cell, (i * SIZE, 0))
    out = io.BytesIO()
    sheet.save(out, "PNG")
    ov.write("ap_map_icons.png", out.getvalue())
    ov.log(f"map tracker: {len(ART)} icons")
