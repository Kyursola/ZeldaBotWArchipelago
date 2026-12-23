"""The whole RomFS overlay for Archipelago, from your own game files: every step below puts its part in one folder, which
Savage Wind reads over the game's own files (launch option SAVAGEWIND_ROMFS_OVERLAY=ap_overlay). It holds changed game
files: for your machine only. It is made next to the one in use, which it takes the place of once it's whole. Needs oead,
evfl and Pillow (tools/requirements.txt).

    python tools/build_overlay.py "<Savage Wind folder>"
"""
import os
import shutil
import sys
import time

import ap_item
import give_trigger
import korok_pictures
import map_icons
import own_items
import quest_log
import quest_rewards
import real_rewards
import rumor_books
import rune_items
import shop_sanity
import strip_rewards
import title_screen
from overlay import Overlay
from world import version

FOLDER, STAMP = "ap_overlay", ".version"  # (the version it was made by)
STEPS = [  # (each has a main(ov); in this order: one changes what those before it made)
    (title_screen, "the title and loading screens"),
    (ap_item, "the Archipelago Item"),
    (strip_rewards, "the chests, the Koroks, the shrines, the Divine Beasts"),
    (shop_sanity, "the shops"),
    (rune_items, "the runes"),
    (quest_rewards, "the quests and minigames"),
    (give_trigger, "the items' arrival, the traps"),
    (quest_log, "the quest log"),
    (rumor_books, "the stables' rumor books"),
    (map_icons, "the map tracker's icons"),
    (own_items, "your own items' look-alikes"),
]
ROOM = 6 << 30  # (what two overlays take, and some)


def remove(folder):
    if os.path.isdir(folder):
        shutil.rmtree(folder)


def main(sw, log=print):
    out, start = os.path.join(sw, FOLDER), time.time()
    new, old = out + ".new", out + ".old"
    for left in (new, old):  # (of a build that was stopped)
        remove(left)
    if os.path.isdir(out) and shutil.disk_usage(sw).free < ROOM:
        log("little room on this disk: the overlay in use goes first")
        remove(out)
    ov, count = Overlay(os.path.join(sw, "extracted"), new, log), len(STEPS) + 2
    for k, (step, what) in enumerate(STEPS):
        log(f"[{k + 1}/{count}] {what}")
        step.main(ov)
    log(f"[{count - 1}/{count}] the maps, and what each check shows")
    ov.save()
    real_rewards.main(ov)
    ov.save_sizes()
    ov.write_text(STAMP, [version()])
    try:
        if os.path.isdir(out):
            os.rename(out, old)
        os.rename(new, out)
    except PermissionError:
        if not os.path.isdir(out):
            os.rename(old, out)
        remove(new)
        raise SystemExit("The overlay in use can't be replaced: close Savage Wind (and any window on its folder), then try "
                         "again.")
    remove(old)
    log(f"[{count}/{count}] the Koroks' pictures")
    korok_pictures.main(sw, log)
    log(f"overlay ready in {time.time() - start:.0f} s: {out}")


if __name__ == "__main__":
    main(sys.argv[1])
