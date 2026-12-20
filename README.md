<div align="center">

# Breath of the Wild &times; Archipelago

**A multiworld randomizer for _The Legend of Zelda: Breath of the Wild_, running natively on the
[Savage Wind](https://github.com/Revivedx/SavageWindRecomp) PC recompilation.**

<img src="docs/images/title.jpg" alt="The title screen, with ARCHIPELAGO under the logo" width="720">

![Archipelago 0.6.8+](https://img.shields.io/badge/Archipelago-0.6.8%2B-6d8be8)
![Savage Wind 0.7.0-beta.1](https://img.shields.io/badge/Savage%20Wind-0.7.0--beta.1%2B-c9a227)
![Game version 1.9.0](https://img.shields.io/badge/BotW-1.9.0-3f8f5f)
![Checks](https://img.shields.io/badge/checks-up%20to%204%2C136-b5523b)
![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)

</div>

Shrines, Korok Seeds, chests, towers, memories, quests, Divine Beasts and shops all become checks, and optionally the
Hyrule Compendium, bosses and every named place too; nothing you find is the game's own reward (what you turn off
stays as in the base game). What other players send you arrives **at once, with the game's own item-get scene**,
wherever Link is. The whole Archipelago client is built into the game: no extra client window, and a launcher
sets everything up for you.

---

## Contents
- [Features](#features)
- [What you need](#what-you-need)
- [Install with the launcher](#install-with-the-launcher)
- [Install by hand](#install-by-hand)
- [Play](#play)
- [Options](#options)
- [Building from source](#building-from-source)
- [Notes](#notes)

---

## Features

### Native item delivery
Progression items play the game's own item-get scene the moment they arrive: in the field, in shrines, in Divine
Beasts. Heart Containers play their gauge scene. Filler and useful items arrive quietly, in the game's pickup feed and the chat box. A check that holds one of
your own items shows that item, with its own name, words and picture; one that holds another player's (or a trap) shows the
**Archipelago Item**, which leaves the pouch on its own right after. A chest or a Korok that isn't a check in your seed gives
what it does in the base game, with its own name and picture (Savage Wind learns which ones when you first connect). The mod's own words (popups, banners, shops, quests) are in
French with the game in French, in English with every other language.

<img src="docs/images/item-scenes.jpg" alt="Link in the field, then the Paraglider arriving with its item-get scene" width="100%">

### Chat
What the room says shows at the bottom left, in the game's own font: your items, your friends' checks, chat, hints.
Press **Enter** out in the world to open the chat: scroll the log with the mouse wheel or PgUp / PgDn, type to
talk to everyone, or ask for a hint with `!hint <item>`. **Esc** closes it.

### Map tracker
Open the map while connected and every check you still have to get has an icon on it: shrines, Korok seeds, chests,
shops, quests, towers, minigames, bosses and named places. The ones in logic, that you can get now, are bright; the rest are dimmed under
them and light up as the items they need come (the paraglider, the runes, a region's map with the region lock...).
A check's icon goes away as soon as it is sent. Point at an icon, with the mouse or the controller's map cursor, to
see the check and what it still needs ("Needs: Magnesis", "the Camera", "441 Korok Seeds (120 so far)"); click it to
keep that up, click elsewhere to let it go. Korok Seeds show a **picture of where the seed is**, too. The map reads
the very same rules as the randomizer, so what it calls in logic is what the seed expects. The icons are made from
your own game files at **Set up** (`tools/map_icons.py`); without them the tracker shows coloured dots. The checks in
logic show on the minimap too, around Link as you play.

<img src="docs/images/map-tracker.jpg" alt="The map without Magnesis, its checks dimmed; with all four runes, bright; and a check's details: what it needs" width="100%">

### The multiworld in your Adventure Log
Two quests of the game's own start once you connect, at **Multiworld: _your slot_**. **Archipelago Goal** (Main
Quests) shows what your goal needs and how far along you are: champion powers ticked off as they arrive, the Master
Sword and the shrines cleared if they're needed, and your checks. **Archipelago Hints** (Side Quests) lists every hint about your items and your
world, newest first, the moment it's found or bought.

<img src="docs/images/quest-log.jpg" alt="The Archipelago Goal banner, the Goal page and the Hints page of the Adventure Log" width="100%">

### Progressive runes and champions
Remote Bomb, Stasis and the Sheikah Sensor come in two steps (the second is the **+**), Magnesis and Cryonis in
one. The four champion abilities are progressive too, with the Champions' Ballad **+**. The Great Plateau's rune
terminals and Purah's upgrades are checks of their own.

<img src="docs/images/runes.jpg" alt="Remote Bomb, then Remote Bomb +, then Stasis + arriving" width="100%">

### Shop sanity
About 450 shop slots across Hyrule: town stores, armor shops, traveling merchants, Beedle at every stable, Kilton,
the tech labs. Each slot sells the item it holds when it's one of yours, else an **Archipelago Item**, at the price of
what it replaces; buy it and its check goes out, and the shop sells its own good again. Pick which kinds count with `shop_types` (town shops, Beedle, traveling
merchants, Kilton and the tech labs); traveling merchants, who come and go, are off by default. A slot that isn't a
check sells its own good from the start.

<img src="docs/images/shop.jpg" alt="Archipelago Items for sale in Kakariko and from Giro, a traveling merchant" width="100%">

### Region lock
Hyrule opens region by region from the Great Plateau, one Sheikah Tower region per **Map** item. Walk into a region
whose Map you don't have and the fog thickens, then everything whites out and Link is back where he last stood clear
of it, like the Lost Woods.

<img src="docs/images/region-lock.jpg" alt="Link walks into a locked region, fog rises, it whites out, and he is back outside" width="100%">

### Traps that change Hyrule
Traps are announced by the game's own banner. A **Fog** or **Darkness Trap** changes all of Hyrule's
light for two minutes; **Heat** and **Cold** make the air scorching or freezing for one (dress for it); a
**Fire Trap** sets the air itself alight. Then there's weather (Thunderstorm, Blizzard, Downpour, Midnight), the
game's own bans (No Warping, No Saving, Hunger), Ouch, Rupee Drain and Warp.

<img src="docs/images/traps-world.jpg" alt="The Fire, Fog, Darkness and Cold Traps" width="100%">

### Blood Moons and thieves
A **Blood Moon Trap** is the game's own Blood Moon: the clock runs to midnight, the red moon rises, and every monster
you've slain comes back. A **Thief Trap** goes through your pouch and takes a weapon, bow or shield you aren't holding.

<img src="docs/images/traps-bloodmoon.jpg" alt="The Blood Moon Trap's banner, the red moon rising, its scene, and the Thief Trap" width="100%">

### Everything that was vanilla is in the pool
The runes and the Paraglider (you leave the plateau when it arrives; or keep them where the game gives them),
the small keys of the 13 shrines with a locked door (optional), the Thunder Helm, Hestu's Maracas, the Gerudo Set, Master
Cycle Zero (with the DLC), the
**Progressive Master Sword** (4 with the DLC: the sword, then each Trial of the Sword's power), Hestu's Weapon / Bow /
Shield Slots, the minigame prizes, horse gear and more.

<img src="docs/images/helm.jpg" alt="The Thunder Helm and a bridle arriving" width="100%">

**Also:** DeathLink, TrapLink, RingLink, and "ARCHIPELAGO" under the logo
on the title and loading screens.

---

## What you need

| | |
|---|---|
| **Game** | Your own dump of *Breath of the Wild* **1.9.0** for Switch (the Champions' Ballad is optional) |
| **Savage Wind Recomp** | The normal release (**0.7.0-beta.1** or newer), with your game files set up in it. Each new Savage Wind release gets its Archipelago build automatically, usually within a day |
| **Archipelago** | **0.6.8** or later, to generate seeds and host |
| **Python** | Only to install by hand: 3.12 with `oead`, `evfl` and `Pillow` |

> [!IMPORTANT]
> This repository contains **no Nintendo files**. The overlay (changed game files) is built on your machine from your
> own dump: it is yours alone, never share it. The Korok pictures are [Zelda Dungeon](https://www.zeldadungeon.net)'s
> screenshots: the launcher fetches them onto your machine at **Set up** (about 35 MB, once), they're not shipped here.

---

## Install with the launcher

<img src="docs/images/launcher.jpg" alt="The launcher: the Divine Beasts freed, the Shrine of Resurrection ready to play" width="100%">

The launcher is the Sheikah Slate's map: every setup step is a landmark where it really is in Hyrule. Click one to
see its step.

**MAKE SURE YOU SETUP SAVAGE WIND NORMALLY BEFORE HAND!**

1. Download **`BotW.AP.Launcher.exe`** from the [latest release](../../releases/latest).
2. Start it, click **Vah Ruta** and choose your **Savage Wind folder** (the one with `savagewind.exe`). Click the
   **Master Sword** to choose your **Archipelago** folder too, if you want the world installed.
3. Press **Set up**. The map flies to each Divine Beast in turn, and it fills with Sheikah blue while its part runs:
   - **Vah Rudania** puts the Archipelago build of Savage Wind in place (your original stays as `savagewind.stock.exe`),
   - **Vah Medoh** builds the overlay from your own game files and fetches the Korok pictures (a few minutes),
   - **Vah Naboris** turns it on in `launch-flags.txt`,
   - the **Master Sword** installs `botwsw.apworld` into Archipelago.
4. When all four beasts are free, the **Shrine of Resurrection** lights up. Fill in the server, slot name
   and password, pick your links and press **Play**.
5. Once you're in-game go to Options -> Archipelago -> Connect

### Updating Savage Wind

When Savage Wind has a new release, **Vah Ruta** says so: click it and press **Update Savage Wind**. The launcher
first gets the Archipelago build for the new version (a [GitHub workflow](.github/workflows/savagewind-ap.yml)
builds one for every Savage Wind release from Savage Wind's own source and this repository's patch), then runs
Savage Wind's own updater (checked and signed, undone if anything goes wrong). Savage Wind then opens its
Configuration window and builds the new version's game code from your files: close it when it's done, and the
launcher puts the Archipelago build of the new version in place. If the Archipelago build of a new version isn't out
yet, Savage Wind is left as it is.

To undo it, click Vah Rudania and **Restore the original Savage Wind**: your own `savagewind.exe` comes back and the
overlay is turned off. The launcher contains no game files: its look (BotW's font, logo, map and the Divine Beasts'
map icons) is read from your own dump when it opens.

---

## Install by hand

1. **Savage Wind with the patch.** In a [Savage Wind](https://github.com/Revivedx/SavageWindRecomp) checkout at the
   tag of the release you play (made against `v0.7.1-beta.1`; `--3way` carries it to newer ones), from an MSYS2
   UCRT64 shell (Savage Wind's own build tools, plus `pacman -S mingw-w64-ucrt-x86_64-nlohmann-json` for the client):
   ```sh
   git apply --3way savagewind-archipelago.patch
   make -j8 B=build/ap RELEASE=1 PGO=use LTO=thin build/ap/savagewind.exe
   ```
   and put `build/ap/savagewind.exe` over the one in your Savage Wind folder (keep the original). `RELEASE=1`, PGO
   and ThinLTO are how Savage Wind's own release is built: no console window, and the release's speed.

2. **The apworld.** Copy [`botwsw.apworld`](botwsw.apworld) into Archipelago's `custom_worlds` folder.

3. **The overlay**, built once from your own game files:
   ```sh
   python -m venv .venv
   .venv/Scripts/python -m pip install oead evfl Pillow
   python -I tools/build_overlay.py "<your Savage Wind folder>"
   ```
   (it also fetches the Korok pictures into `<your Savage Wind folder>/ap_pictures`)
   and add this line to `launch-flags.txt` next to `savagewind.exe`:
   ```
   SAVAGEWIND_ROMFS_OVERLAY=<your Savage Wind folder>/ap_overlay
   ```

---

## Play

1. Generate a seed with a YAML for **Breath of the Wild Savage Wind** (see [Options](#options)) and host it.
2. Start a **new game**.
3. **Options &rsaquo; Archipelago** (title screen, or pause menu &rsaquo; System &rsaquo; Options): enter the server,
   slot name and password, turn on the links you want, and press **Connect**.
4. Play. Checks go out the moment they happen; items arrive with their scenes. **Enter** opens the chat.

The full guide is in [`worlds/botw/docs/setup_en.md`](worlds/botw/docs/setup_en.md).

---

## Options

| Option | Default | Checks it adds | What it does |
|---|:---:|---|---|
| `goal` | calamity_ganon | — | `calamity_ganon`: defeat Calamity Ganon; `divine_beasts`: freeing all four Divine Beasts wins |
| `goal_shrines` | 0 | — | The goal also needs this many of the 120 shrines cleared |
| `required_champion_powers` | 4 | — | Champion abilities needed for defeating Calamity Ganon to count as your goal |
| `goal_needs_master_sword` | off | — | The goal also needs the Master Sword |
| `goal_needs_divine_beasts` | off | — | The goal also needs all four Divine Beasts freed; the sanctum stays sealed until it's met |
| `master_sword_hearts` | 10 | — | Heart Containers logic expects before pulling the Master Sword |
| `koroks` | on | 900 | The 900 Korok Seeds are checks |
| `chests` | on | 1,188 (+4 DLC, +117 Master Mode) | Overworld chests are checks |
| `shrine_chests` | on | 174 (+18 DLC) | Chests inside shrines are checks |
| `divine_beast_chests` | on | 35 | Chests inside the Divine Beasts are checks |
| `towers` | on | 15 | Activating each Sheikah Tower is a check |
| `memories` | on | 13 | Each memory remembered at its place is a check |
| `quests` | on | 142 (+11 DLC) | Main, shrine and side quests are checks |
| `minigames` | off | 17 (+1 DLC) | Races, archery, Snowling bowling... are checks |
| `hestu` | on | 36 | Hestu's 35 pouch upgrades and his gift are checks (slots become items) |
| `dlc` | off | +16 shrines, +18 shrine chests, +11 quests, +1 minigame, +4 chests (and more with the options below) | Champions' Ballad checks, the champions' **+** and 4 Master Swords (needs DLC 2) |
| `master_mode` | off | +117 chests (+4 Compendium entries) | The 117 chests that only exist in Master Mode are checks |
| `shop_sanity` | off | 323 with the default types (all four: 450) | Shop slots are checks: the kinds in `shop_types` |
| `shop_types` | Town Shops, Beedle, Kilton and Tech Labs | Town Shops 221, Beedle 79, Traveling Merchants 127, Kilton and Tech Labs 23 | Which shops count with `shop_sanity`: `Town Shops`, `Beedle`, `Traveling Merchants`, `Kilton and Tech Labs` |
| `rune_logic` | precise | — | `precise`: each overworld chest and Korok Seed needs what it really takes; `strict`: off the Great Plateau they all need all four runes |
| `compendium` | off | 384 (+4 DLC, +4 Master Mode) | Each Hyrule Compendium photo is a check (384; 4 more with DLC, 4 with Master Mode); needs the Camera in logic |
| `boss_sanity` | off | 84 (+2 DLC) | Each overworld Hinox, Stalnox, Talus and Molduga defeated is a check (84, 2 more with DLC) |
| `location_sanity` | off | 303 (+16 DLC) | Discovering each named place on the map is a check (303, 16 more with DLC) |
| `region_lock` | off | — | Hyrule opens region by region with 14 Map items |
| `randomize_small_keys` | off | +13 (their chests; 1 is DLC) | The small keys of the 13 shrines with a locked door are items; off: their chest gives the key |
| `randomize_runes_paraglider` | on | — | The runes and the Paraglider are items; off: each plateau shrine gives its rune and the old man the Paraglider |
| `trap_percentage` | 5 | — | Share of filler that is a trap |

Always checks: the 120 shrines, 4 rune terminals, 3 rune upgrades and 4 Divine Beasts (131). With the defaults a
seed has **2,635** checks; with everything on, **4,136**.

```yaml
name: Link
game: Breath of the Wild Savage Wind
Breath of the Wild Savage Wind:
  dlc: true
  shop_sanity: true
  region_lock: true
```

---

## Building from source

| Path | What it is |
|---|---|
| [`worlds/botw/`](worlds/botw) | The Archipelago world: items, options, logic, location data |
| [`tools/`](tools) | Builds the location data, the logic and the overlay from your own game files |
| [`savagewind-archipelago.patch`](savagewind-archipelago.patch) | Savage Wind changes: the built-in client, item scenes, shops, region lock |
| [`.github/workflows/savagewind-ap.yml`](.github/workflows/savagewind-ap.yml) | Builds the patched `savagewind.exe` for every new Savage Wind release, for the launcher's update |
| [`launcher/`](launcher) | The launcher: setup logic, its window, and the PyInstaller build |
| [`build.py`](build.py) | Zips `worlds/botw` into `botwsw.apworld` |

```sh
.venv/Scripts/python -I tools/extract.py "<your Savage Wind folder>/extracted"   # location data
python build.py                                                                  # botwsw.apworld
```

To build the launcher, put your patched `savagewind.exe` (with a `savagewind.exe.sha256` holding its SHA-256) and
`botwsw.apworld` in `launcher/payload`, then:

```sh
.venv/Scripts/python -m pip install pyinstaller
.venv/Scripts/python launcher/build_launcher.py                                 # dist/BotW AP Launcher.exe
```

---

## Notes

- Logic is open-world, like the game: off the Great Plateau you need the Paraglider; each check then needs what it
  really takes (a rune, bombs, the Flamebreaker Set on Death Mountain, the Gerudo Set to get into Gerudo Town...),
  from [EIdras's logic](https://github.com/EIdras/BOTW-Archipelago), [Zelda Dungeon](https://www.zeldadungeon.net)'s
  how-to for every Korok Seed and wiki page for every quest, [Zelda Maps](https://zeldamaps.com/?game=BotW) and the
  game's own data (buried chests need Magnesis, chests and Korok Seeds behind a cracked wall need bombs), checked
  against [IGN](https://www.ign.com/wikis/the-legend-of-zelda-breath-of-the-wild/Korok_Seed_Locations)'s Korok guide.
  Each plateau shrine needs its own rune. With `rune_logic: strict` every overworld chest and Korok Seed off the plateau
  needs all four runes instead.
- A check you turn off works as in the base game: a chest gives what it held (rupees, weapons, ores, arrows) and a
  shop slot sells its own good.
- The Camera comes back at Locked Mementos whatever that check holds; memories, photo quests and the shrines they
  raise (Kah Yah, Shoqa Tatone) wait on it. Vah Naboris needs the Thunder Helm.
- Filler is spread over about 250 materials, weapons, rupees and arrows, so no one item piles up.
- A weapon that arrives with a full pouch waits, and lands as soon as you free a slot; the Master Sword too.
- What waits on a Divine Beast in the game waits on it in logic too: the Champions' Ballad on all four, Dagah Keek and
  Zora's Domain's quests on Vah Ruta, Rito Village's on Vah Medoh, and so on. Zora Armor is needed for the waterfalls
  (Dagah Keek, Mah Eliya, Diving is Beauty!), and the Master Sword needs at least 10 Heart Containers, as in the game.
- Three chests nobody can open (Hateno Village's in front of the inn, Rassla Lake's, Aris Beach's in the sea) are never
  checks.
- Thanks to Eldras [BOTW-Archipelago](https://github.com/EIdras/BOTW-Archipelago) for the Region Lock and Poptracker ideas.
- This is a fan project, not affiliated with or endorsed by Nintendo. *The Legend of Zelda* is a trademark of Nintendo.

<div align="center">

Made with [Archipelago](https://archipelago.gg) &middot; MIT License

</div>
