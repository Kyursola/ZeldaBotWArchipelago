<div align="center">

# Breath of the Wild &times; Archipelago

**A multiworld randomizer for _The Legend of Zelda: Breath of the Wild_, running natively on the
[Savage Wind](https://github.com/Revivedx/SavageWindRecomp) PC recompilation.**

<img src="docs/images/play.jpg" alt="Link gliding off the Great Plateau; the panel at the top right counts the checks found and in logic" width="820">

![Archipelago 0.6.8+](https://img.shields.io/badge/Archipelago-0.6.8%2B-6d8be8)
![Savage Wind 0.7.1-beta.1](https://img.shields.io/badge/Savage%20Wind-0.7.1--beta.1-c9a227)
![Game version 1.9.0](https://img.shields.io/badge/BotW-1.9.0-3f8f5f)
![Checks](https://img.shields.io/badge/checks-up%20to%203%2C959-b5523b)
![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)

</div>

Shrines, Korok Seeds, chests, towers, memories, quests, Divine Beasts and shops become checks: what they give is somewhere
in the multiworld, and what the other players find for you arrives at once, with the game's own item scene, wherever Link
is. The whole client is inside the game: no other window to keep open.

**[Features](#features)** &middot; **[Install](#install)** &middot; **[Play](#play)** &middot; **[Options](#options)**
&middot; **[For developers](#for-developers)** &middot; **[Credits](#credits)**

---

## Features

### Every check on the map
Each check left has its icon on the game's map: bright when you can get it now, dimmed when you can't yet, ringed in gold
when it has been hinted. Point at one to see what it is and what it still needs, with a picture of the place for Korok
Seeds. The legend counts each kind and hides it at a click, and the mini-map shows the checks in logic around Link.

<img src="docs/images/map-tracker.jpg" alt="The map with its checks, the legend's counts, and a Korok Seed that needs Stasis with its picture" width="100%">

### A panel and pages in the game
The panel at the top right keeps your checks, how many are in logic and your goal in sight (small, full or off). **F1 &rsaquo;
Archipelago** has the rest: progress by kind of check, the key items you have and where the others are, the regions, the
hints, what the stables' books told you, and a search through every check of your world.

<img src="docs/images/menu.jpg" alt="The Archipelago page of the menu" width="100%">

### Items arrive as the game gives them
Key items play the game's item scene the moment they come, in the field, in a shrine or in a Divine Beast; the rest is told
at the bottom left. You choose which items stop Link and which messages show. A check that holds one of your own items
shows that item; one that holds another player's shows the **Archipelago Item**. Whatever isn't a check in your seed
gives what it does in the base game.

<img src="docs/images/received.jpg" alt="Mipha's Grace, found by a Stardew Valley player, arrives in the middle of a field with the game's item scene" width="100%">

### Region lock
Hyrule opens region by region from the Great Plateau, one **Map** item for each Sheikah Tower's region. Walk into a region
that is still locked and the fog thickens, whites everything out, and Link stands back where he came from. You choose how
many regions are open from the start; each can be reached on foot from the plateau, straight or through the others.

<img src="docs/images/region-lock.jpg" alt="The map: the checks of the locked regions are dimmed, and a Korok Seed in Eldin needs the Eldin Map" width="100%">

### Traps that change Hyrule
Fog, darkness, heat, cold, fire, storms, a hunger ban, no warping, no saving, a thief in your pouch, a warp to a random
stable, or a Blood Moon that brings every monster back. The panel counts down the ones that last.

<img src="docs/images/trap.jpg" alt="The sky turns red over Hyrule: a Blood Moon Trap found by another player" width="100%">

### Goals and hints in the Adventure Log
Two quests start once you connect: **Archipelago Goal** says what your seed asks for and how far along you are,
**Archipelago Hints** lists every hint about your items and your world, newest first.

<p>
<img src="docs/images/log-goal.jpg" alt="Archipelago Goal: two champion powers out of four, then Calamity Ganon" width="49%">
<img src="docs/images/log-hints.jpg" alt="Archipelago Hints: the latest hints, each with the item and where it is" width="49%">
</p>

### Rumors in the stables
11 *Rumor Mill* books (one in nine of the 15 stables, one in Kakariko Village, one at Kara Kara Bazaar) give one hint each:
where one of your items is, noted on the map too, or who gives a long quest, and where.

<img src="docs/images/rumor.jpg" alt="Link reads the Super Rumor Mill in a stable: his Zora Armor is in another player's world" width="100%">

### And also
- **Five goals**: Calamity Ganon, the four Divine Beasts, a Triforce Hunt, shrines or memories, each with extra
  requirements if you want them (champion powers, the Master Sword, Divine Beasts, shrines).
- **Shops**: each slot can sell an item of the multiworld, and the game can say which one and whose it is.
- **Progressive items**: Remote Bomb, Stasis, the Sheikah Sensor and the champion powers come in steps; with the DLC the
  Master Sword does too.
- **Chat**: **Enter** opens it in the world. Talk to the room, or ask for a hint with `!hint <item>`.
- **DeathLink** (every death, or one in so many), **TrapLink** and **RingLink** (rupees).
- **Seed guard**: a save played in another seed is never used by mistake.
- **Names in your language**: items and checks are called what the game calls them. The mod's own words are in French and
  English.
- **Logic made for the game**: each chest and Korok Seed asks for what it really takes, and the map follows the same rules
  as the randomizer.

---

## Install

You need:

| | |
|---|---|
| **The game** | Your own dump of *Breath of the Wild* **1.9.0** for Switch. The DLC is optional |
| **Savage Wind** | Version [**0.7.1-beta.1**](https://github.com/Revivedx/SavageWindRecomp/releases/tag/v0.7.1-beta.1), or its [**BLSS fork**](https://github.com/Kyursola/SavageWindRecomp-BLSS/releases/tag/v0.7.1-beta.1-blss), already set up with your game files and able to start. The mod isn't ready for 0.7.2 |
| **Archipelago** | [0.6.8 or later](https://github.com/ArchipelagoMW/Archipelago/releases), to generate and host. Not needed to join someone else's room |

**The BLSS fork** is the same Savage Wind with one more option, on by default: the *Bow Lift Smuggle Slide*, the speedrun
glitch that version 1.8.0 of the game removed (**F1 &rsaquo; Gameplay**). The mod is the same on both, and no seed ever needs
the glitch. Turn off **Check for updates** in Savage Wind Configuration: an update would put the official program back.

> [!IMPORTANT]
> Neither this repository nor the launcher contains **any Nintendo file**. The changed game files (`ap_overlay`) are made on
> your computer from your own dump. **Never share that folder.**

### With the launcher

1. Take **`BotW-Archipelago-Launcher.exe`** from the [latest release](../../releases/latest) and open it (Windows 10 or 11).
   Windows warns about programs it doesn't know yet: **More info &rsaquo; Run anyway**.
2. Choose your Savage Wind folder, the official one or the BLSS fork's, if it isn't found by itself, and Archipelago's if
   you generate or host.
3. **Install.** It makes the changed game files (2.3 GB, a few minutes, with the Korok pictures it downloads), puts the mod
   into your own `savagewind.exe`, whose original is kept, and the world into Archipelago.
4. Type your room, or paste the link of your slot in the room's page as the server, then **Play**.

To check: "ARCHIPELAGO" is under the logo on the title screen, and **F1** has an **Archipelago** page.

**Updating the mod:** open the new launcher, **Update**. **Removing it:** **Remove the mod** puts Savage Wind back as it was;
your saves stay. **Updating Savage Wind** puts its own program back, so wait until the mod is ready for the new version.

### By hand

This takes Python 3.11 or 3.12, and MSYS2 for the program. `<Savage Wind>` is the folder that holds `savagewind.exe`.

**1. The game's program.** [Build it](#building-savagewindexe). Rename `<Savage Wind>/savagewind.exe` to
`savagewind.stock.exe` to keep it, and put the new one in its place, named `savagewind.exe`.

**2. The changed game files.** In this repository's folder, with Savage Wind closed:

```sh
py -m venv .venv
.venv\Scripts\python -m pip install -r tools/requirements.txt
.venv\Scripts\python tools/build_overlay.py "<Savage Wind>"
```

**3. Turn them on.** Add this line to `<Savage Wind>/launch-flags.txt` (make the file if there is none):

```
SAVAGEWIND_ROMFS_OVERLAY=ap_overlay
```

**4. The Archipelago world**, for whoever generates the seed: double-click `botwsw.apworld`, or copy it into Archipelago's
`custom_worlds` folder.

To remove it all, put `savagewind.stock.exe` back under its name and take the line out of `launch-flags.txt`.

---

## Play

1. **Make your YAML** on [kyursola.github.io](https://kyursola.github.io) (in English or French: it counts your checks as
   you choose; [`docs/generateur-yaml.html`](docs/generateur-yaml.html) is the same page, to use offline) or with
   Archipelago's own **Options Creator**.
2. **Generate and host** the seed with Archipelago, as for any other game.
3. **Connect**: the mod's launcher starts the game in your room. In the game, **F1 &rsaquo; Archipelago** does it too: fill in
   the server, the slot name and the password, then **Connect**. With Archipelago installed, its Launcher's **Breath of the
   Wild Savage Wind** button starts the game, and a click on your slot in the room's page starts it already in that room.
4. **Start a new game.** Each seed needs its own.

Link can't leave the Great Plateau before the Paraglider arrives. By default it is somewhere a player can reach early.

---

## Options

With the defaults a seed has **2,602** checks. The presets are a good start: **Short** (536 checks), **Medium** (1,053),
**Region by Region**, **Triforce Hunt**, **Shrine Rush** and **Everything** (3,959).

| Checks | Default | How many |
|---|:---:|---|
| Shrines, rune terminals, rune upgrades, Divine Beasts | always | 131 |
| `koroks` | 100 % | 900, or any share of them |
| `chests` (overworld) | 100 % | 1,166, or any share of them |
| `shrine_chests` | on | 174 |
| `divine_beast_chests` | on | 35 |
| `towers` | on | 15 |
| `memories` | on | 13 |
| `quests` | on | 132 |
| `hestu` (his pouch upgrades) | on | 36 |
| `minigames` | off | 17 |
| `shop_sanity`, by `shop_types` | off | 331: town shops 134, Beedle 79, traveling merchants 95, Kilton and the tech lab 23 |
| `compendium` (photos) | off | 384 |
| `boss_sanity` (Hinox, Stalnox, Talus, Molduga) | off | 84 |
| `location_sanity` (named places) | off | 303 |
| `randomize_small_keys` | off | 12 more shrine chests |
| `dlc`, `master_mode` | off | what each of them adds to the kinds above |

| World | Default | What it does |
|---|:---:|---|
| `goal` | `calamity_ganon` | or `divine_beasts`, `triforce_hunt`, `shrines`, `memories` |
| `required_champion_powers` | 4 | How many champion powers the goal needs |
| `goal_shrines`, `goal_needs_master_sword`, `goal_needs_divine_beasts` | none | What else the goal needs |
| `triforce_shards_required`, `triforce_shards_extra` | 20, 50 % | The Triforce Hunt's shards, and how many more there are |
| `region_lock`, `starting_regions` | off, 1 | Hyrule opens region by region; how many are open from the start |
| `stable_rumors` | all four | What the stables' books tell of: `Key Items`, `Equipment`, `Region Maps` (with `region_lock` on), `Long Quests` (with `quests` on); `[]` for nothing |
| `randomize_runes_paraglider` | on | The runes and the Paraglider are items |
| `early_paraglider` | `early` | Where the Paraglider can be: `anywhere`, `early`, `early_own_world` |
| `rune_logic` | `precise` | `strict`: off the plateau, every chest and Korok Seed expects all four runes |
| `master_sword_hearts` | 10 | Heart Containers logic expects for the Master Sword |
| `hestu_max_price` | 55 | The most Korok Seeds Hestu asks for one slot (1 to 55). All of his slots take 441 seeds at 55, 253 at 10, 147 at 5, 35 at 1 |
| `korok_seeds_per_item` | 1 | How many seeds each Korok Seed item gives: with 10, the 441 seeds come in 45 items |
| `filler_weights` | | What the filler is made of |
| `trap_percentage`, `trap_weights` | 5 % | How much of the filler is traps, and which ones |

```yaml
name: Link
game: Breath of the Wild Savage Wind
Breath of the Wild Savage Wind:
  koroks: 25
  chests: 50
  region_lock: true
  starting_regions: 3
```

---

## For developers

| Path | What it is |
|---|---|
| [`worlds/botw/`](worlds/botw) | The Archipelago world: items, options, locations, logic, tests |
| [`tools/`](tools) | Makes the location data and the overlay from your own game files |
| [`launcher/`](launcher) | The launcher: its window, what it does, its tests, and what makes the `.exe` |
| [`savagewind-archipelago.patch`](savagewind-archipelago.patch) | The changes to Savage Wind: client, tracker, item scenes, shops, region lock |
| [`build.py`](build.py) | Makes `botwsw.apworld` from `worlds/botw` |

### Building savagewind.exe

In an [MSYS2](https://www.msys2.org) **UCRT64** shell, in a folder whose path has no spaces:

```sh
pacman -S --needed make git mingw-w64-ucrt-x86_64-{clang,lld,llvm,sdl3,ffmpeg,vulkan-headers,vulkan-loader,shaderc,spirv-tools,pkgconf,nasm,nlohmann-json}
git clone --branch v0.7.1-beta.1 https://github.com/Revivedx/SavageWindRecomp.git
cd SavageWindRecomp
git apply --whitespace=nowarn "<this repository>/savagewind-archipelago.patch"
make -j8 B=build/ap RELEASE=1 PGO=use LTO=thin build/ap/savagewind.exe
```

The program is `build/ap/savagewind.exe`. It holds no game files. For the BLSS fork, clone
`https://github.com/Kyursola/SavageWindRecomp-BLSS.git` instead, with `--branch v0.7.1-beta.1-blss`: the same patch goes on it.

### Building the launcher

It carries what the mod changes in Savage Wind's program, not the program: that is worked out from an untouched Savage Wind
0.7.1-beta.1 (as unzipped) and the program built above, without its debug data. The same two again for the BLSS fork.

```sh
strip --strip-debug -o savagewind-ap.exe build/ap/savagewind.exe       # in the MSYS2 shell, for each program
```

```sh
.venv\Scripts\python -m pip install -r launcher/requirements.txt
# dist/BotW-Archipelago-Launcher.exe
.venv\Scripts\python launcher/build_launcher.py "<Savage Wind>" savagewind-ap.exe "<BLSS fork>" savagewind-blss-ap.exe
.venv\Scripts\python launcher/build_launcher.py                       # again, when only the rest changed
.venv\Scripts\python launcher/launcher.py                             # the launcher without its .exe
.venv\Scripts\python -m unittest discover launcher
```

### The world and its data

```sh
.venv\Scripts\python tools/extract.py "<Savage Wind>/extracted"   # worlds/botw/data
.venv\Scripts\python build.py                                     # botwsw.apworld
```

---

## Credits

- [BOTWArchipelago](https://github.com/Boi-027/BOTWArchipelago) by Boi-027 (MIT), the mod this one is a rework of.
- [Savage Wind](https://github.com/Revivedx/SavageWindRecomp) by Revivedx and its contributors (MIT).
- [Archipelago](https://archipelago.gg) (MIT). Its logo, on the Archipelago Item, is &copy; 2022 Krista Corkos and Christopher
  Wilson ([CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)).
- [EIdras's BOTW-Archipelago](https://github.com/EIdras/BOTW-Archipelago) for the runes many checks take, and the
  region lock idea.
- [Zelda Dungeon](https://www.zeldadungeon.net) for the Korok pictures and guides, [Map Genie](https://mapgenie.io),
  [Zelda Maps](https://zeldamaps.com/?game=BotW) and [IGN](https://www.ign.com/wikis/the-legend-of-zelda-breath-of-the-wild)
  for what each check takes.
- For the look of the launcher and of the YAML page:
  [Zelda BOTW UI Kit](https://www.figma.com/community/file/965825767811358609) by Hunter Paramore
  ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), some of its drawings by way of
  [zelda-hyrule-ui](https://github.com/chaos-xxl/zelda-hyrule-ui), [Hylia Serif](https://artsyomni.com/hyliaserif) by Omni
  Jacala (free, not to be sold) and Roboto ([SIL OFL 1.1](docs/fonts/Roboto-LICENSE.txt)).

The mod is under the [MIT License](LICENSE); the logo, the UI kit and the fonts above keep their own. The launcher has
[oead](https://github.com/zeldamods/oead) and [evfl](https://github.com/zeldamods/evfl) in it, so its `.exe` as a whole is
under the GPL, version 2 or later: its **Licenses** has every one.

A fan project, not affiliated with or endorsed by Nintendo. *The Legend of Zelda* is a trademark of Nintendo.
