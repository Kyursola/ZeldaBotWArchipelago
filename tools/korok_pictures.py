"""The in-game map's Korok pictures: each Korok Seed's screenshot from Zelda Dungeon's wiki (their work: fetched on this
machine at Set up, never shipped), shrunk to a small JPEG named by the check's flag hash, into <Savage Wind>/ap_pictures
(outside the overlay, so a rebuild keeps them). runtime/ui/ap_map.mm shows the one under the cursor.
korok_pictures.json: which picture is which Korok (matched by place once, from Zelda Dungeon's map).
Usage: python tools/korok_pictures.py "<Savage Wind folder>\""""
import hashlib
import io
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

from world import locations

NAMES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "korok_pictures.json")
WIKI = "https://www.zeldadungeon.net/wiki/images"
WIDTH = 480  # (the stored picture: sharp at the hover panel's size; ~40 KB each)
ENOUGH = 12  # (that many not fetched: the wiki, or the network, isn't there)


def fetch(name):
    """a wiki's file: the full screenshot, shrunk here (their thumbnails are only 200 wide)"""
    h = hashlib.md5(name.encode()).hexdigest()  # (MediaWiki's folders: the file name's md5)
    ask = urllib.request.Request(f"{WIKI}/{h[0]}/{h[:2]}/{name}", headers={"User-Agent": "BotW-AP"})
    with urllib.request.urlopen(ask, timeout=15) as r:
        pic = Image.open(io.BytesIO(r.read())).convert("RGB")
    if pic.width > WIDTH:
        pic = pic.resize((WIDTH, round(WIDTH * pic.height / pic.width)), Image.LANCZOS)
    return pic


def here(path):
    """whether that picture was fetched before"""
    try:
        with Image.open(path):
            return True
    except OSError:
        return False


def main(sw, log=print):
    out = os.path.join(sw, "ap_pictures")
    os.makedirs(out, exist_ok=True)
    with open(NAMES, encoding="utf8") as f:
        pictures = {os.path.join(out, f"{locations.BY_NAME[korok]['hash']:08x}.jpg"): name
                    for korok, name in json.load(f).items() if korok in locations.BY_NAME}
    todo = [path for path in pictures if not here(path)]
    log(f"Korok pictures: {len(pictures) - len(todo)} already here, {len(todo)} to fetch")
    failed = []

    def save(path):
        if len(failed) >= ENOUGH:
            return False
        try:
            fetch(pictures[path]).save(path + ".part", "JPEG", quality=90)
            os.replace(path + ".part", path)
            return True
        except Exception as e:  # (one missing picture is no reason to stop Set up)
            failed.append(f"{pictures[path]}: {e}")
            return False
    with ThreadPoolExecutor(4) as pool:
        fetched = sum(pool.map(save, todo))
    if todo:
        log(f"Korok pictures: {fetched} fetched" + (f", {len(todo) - fetched} not: {failed[0]}" if failed else ""))


if __name__ == "__main__":
    main(sys.argv[1])
