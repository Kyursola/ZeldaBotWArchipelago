"""Items from the multiworld handed to Link at once, with the game's own item-get scene or its banner, wherever he is; and
what the game saves of them.

The client sets AP_Q<n> (which one) and AP_Pending, and Savage Wind starts the event Archipelago<AP_Dispatch> the way the
game starts its own scripted events (runtime/ap_event.c): it plays the first AP_Q<n> that is on - a scene or a
banner (worlds/botw/items.py SCENES, BANNERS), or nothing for the last one, SYNC -, then AP_Done goes on and the others off. This
makes the event, its flags and its registration.

The game saves only what its events set, not a value written in its memory: so each number or flag items write has a
want, AP_Want_<name>, which the client writes and the event copies (SYNC). A load (a Game Over) goes back to what that
save had, the count of the items given (AP_Given) with it, and the client gives the ones after it again.

Also here: the environment traps' weather tags, in the overworld's map, and the enemy traps' spawns.
"""
from collections import Counter, defaultdict

from evfl.event import ForkEvent
from evfl.util import make_index, make_rindex

import byml
import flows
import nin
import own_items
from overlay import crc
from quest_rewards import NEVER, VOID
from texts import tr
from world import items

RUNES = {"Obj_RemoteBomb", "Obj_RemoteBombLv2", "Obj_StopTimer", "Obj_StopTimerLv2", "Obj_Magnetglove", "Obj_IceMaker"}
QUEUE = [f"AP_Q{i + 1}" for i in range(len(items.SCENES) + 96)]  # (95 banners at most)
SYNC = QUEUE[-1]
assert len(items.SCENES) + len(items.BANNERS) < len(QUEUE), "more banners than flags"

# a trap's or effect's words; any other item's: GOT, a region's map: MAP
GOT, MAP = "You got {item}!", "The region of {item} is now open!"
SEALED = "The sanctum is sealed. Return when your goal is complete."
BANNER_TEXT = {
    "Thunderstorm Trap": "A thunderstorm is rolling in!", "Midnight Trap": "Night has fallen...",
    "Blizzard Trap": "A blizzard is sweeping in!", "Downpour Trap": "The skies have opened up!",
    "No Warping Trap": "Warping is now disabled", "No Saving Trap": "Saving is now disabled",
    "Hunger Trap": "Eating is now disabled", "Ouch Trap": "Ouch! Half your hearts are gone",
    "Rupee Drain Trap": "50 rupees went missing...", "Warp Trap": "You're being whisked away!",
    "Full Recovery": "Your hearts are fully restored", "Heat Trap": "A heat wave is scorching Hyrule!",
    "Cold Trap": "A cold snap is freezing Hyrule!", "Fire Trap": "The air is hot enough to burn!",
    "Fog Trap": "A thick fog is rolling in...", "Darkness Trap": "Darkness is falling over Hyrule...",
    "Bokoblin Trap": "Bokoblins are on the prowl!", "Moblin Trap": "Moblins are on the prowl!",
    "Lynel Trap": "Lynels are on the hunt!", "Thief Trap": "A thief went through your pouch!",
    "Blood Moon Trap": "The Blood Moon is rising..."}
BANNER_FIRST = {  # what the event does before the words
    "Full Recovery": ("Demo_RecoverPlayerLife", {}),
    "Master Cycle Zero": ("Demo_FlagON", {"FlagName": "IsGet_Obj_Motorcycle"})}  # (a rune: in the Slate, as the others)

# The environment traps: the game's own ChangeWeatherTag (what the overworld's mountains, the desert's storm and the
# Divine Beasts set their weather and temperature with), wired as the map wires its own: an Area around Link and a link
# tag that reads the trap's flag both signal an AND link tag, and that signals the weather tag. The overworld's static map
# units are loaded whole, so one set in one of them works everywhere (the Area covers the map); link tags do nothing in
# the dynamic units, and the static pack can't grow much (a set in every tile crashed the game).
ENV_TILE = "I-8"  # (as Waikuteru's randomizer's: an out-of-the-way corner)
SAME = 99999.9  # (the temperature isn't changed; for the others: -1)
ENV = {  # flag: (PaletteSel, Weather, WeatherEff, IgnitedLevel, temperature)
    "AP_Env_Heat": (-1, 0, 2, 0, 50.0),   # (the desert's day is about 40)
    "AP_Env_Cold": (-1, 4, 2, 0, -15.0),  # (snow; Hebra's peaks are about -20)
    "AP_Env_Fire": (-1, -1, -1, 1, SAME),  # (as on Death Mountain's summit: Link and the grass catch fire)
    "AP_Env_Fog": (8, -1, -1, 0, SAME),   # (the desert storm's palette: a thick yellow haze)
    "AP_Env_Dark": (45, -1, 0, 0, SAME)}  # (a dark blue, starry gloom; the Lost Woods' 7 turns the screen black)

# The enemy traps (older seeds': worlds/botw/items.py ENEMY_TRAPS): these join the wildlife the overworld's spawns pick
# from as Link travels (Ecosystem/AreaData's Animal lists), and the game's own event for them makes them only while the
# flag is on. None is in a vanilla spawn event (the Lizalfos and Keese are: they'd spawn always).
SPAWNS = {  # flag: (the enemies, how many at most in a group)
    "AP_Spawn_Bokoblin": (["Enemy_Bokoblin_Junior", "Enemy_Bokoblin_Middle", "Enemy_Bokoblin_Senior"], 2),
    "AP_Spawn_Moblin": (["Enemy_Moriblin_Junior", "Enemy_Moriblin_Middle"], 1),
    "AP_Spawn_Lynel": (["Enemy_Lynel_Junior"], 1)}
AREAS, SPAWN_FLOW = "Ecosystem/AreaData.sbyml", "EventFlow/AutoPlacement_Animal.bfevfl"  # (in Bootup.pack)

# The quest log's Archipelago quests (quest_log.py), Hints and Goal: shown once their first step's flag is on. Quests the
# game declares flags for but never shipped (their <quest>_Ready already on: a quest only shows with it; TurnTestQuest as
# EIdras' BOTW-Archipelago uses it).
QUESTS = ["PrezentationOkamura", "TurnTestQuest"]
QUEST_FLAGS = [f"{q}_Activated" for q in QUESTS]
# what follows its want both ways (a link tag, the quest log only see a flag an event changed)
FOLLOW = [*ENV, *SPAWNS, *QUEST_FLAGS]


def written(op):
    """the game data items write with that action ("!set", "!add")"""
    return sorted({a.split()[-2] for i in items.ITEMS.values() for a in i.gives if f"{op} " in a})


# Hearts and stamina given without their item's scene (none wanted, or a release's many items): the gauge goes up by the sum of
# the AP_Up_<name>_<so many> that are on, with the game's own actions for it - what the Horned Statue in Hateno gives back with
GAUGES = {"MaxHartValue": "Demo_IncreasePlayerMaxHeart", "StaminaMax": "Demo_IncreasePlayerMaxStamina"}
UP = [(f"AP_Up_{name}_{n}", action, n) for name, action in GAUGES.items() for n in (8, 4, 2, 1)]

# what items write, saved from its want: a flag turned on (never off: the want is 0 after a load), a number copied when its
# AP_Set_<name> is on
TURNED_ON = written("!set")
COPIED = [n for n in written("!add") if n not in GAUGES and n != "CurrentHart"]
FLOW, MESSAGES = "Archipelago", "EventFlowMsg/Archipelago"  # (the banners' words: labels Banner<k>)


# ---- the event
def dispatch():
    f = flows.new(FLOW)
    fl = flows.Flow(f)
    turn = lambda name, on, then: fl.system("Demo_FlagON" if on else "Demo_FlagOFF", {"FlagName": name}, then)
    # (the game's own events copy numbers with that actor: 100enemy)
    number = lambda want, name, then: fl.action("GameDataCalcMachine", "Demo_GameDataCopyInt", {
        "IsWaitFinish": True, "GameDataIntSrcName": want, "GameDataIntDstName": name}, then)
    # (AP_Done before AP_Pending goes off: the client never sees both off unless a load cleared them; nothing set - a start
    # asked for again -: AP_Pending off only, so no delivery is reported)
    clear = turn("AP_Pending", False, None)
    done = turn("AP_Done", True, clear)
    # every run ends with the client's count of items given into the save: a scene and the count of it go together. Only
    # once the client has its count right since the last load (AP_Set_Given, not saved): a want of 0 after a load isn't
    # copied over the save's. With it, whose save it is
    done = fl.flag("AP_Set_Given", number("AP_Want_Given", "AP_Given", number("AP_Want_Seed", "AP_Seed", done)), done)
    first = clear
    for actor, q in reversed(list(zip(items.SCENES, QUEUE))):
        off = turn(q, False, done)
        after = off
        if actor == "Obj_HeartUtuwa_A_01":
            after = fl.system("Demo_StartLifeUpDemo", {}, fl.system("Demo_WaitUntilLifeUpDemoEnd", {}, off))
        elif actor == "Obj_StaminaUtuwa_A_01":
            after = fl.system("Demo_StartStaminaUpDemo", {}, fl.system("Demo_WaitForStaminaUpDemoEnd", {}, off))
        elif actor == "Weapon_Sword_070":  # (into the pouch in its own slot, as the pull's Demo202_0 has it)
            after = fl.system("Demo_SetItemDataToPouch", {"TargetActorName": actor}, off)
        elif actor.startswith("Obj_DLC_HeroSoul_"):  # (the power it improves leaves the pouch, as in Demo622)
            after = fl.system("Demo_DeletePorchItemInEquip", {"DeleteNum": -1, "PorchItemName": actor.replace("DLC_", "")}, off)
        elif actor in RUNES:  # (its flag puts it in the Slate. What else the terminals' download screen did, choosing the
            # rune in hand, the runtime does: runtime/ap_event.c, rune_choose)
            after = turn("IsGet_" + actor, True, off)
        first = fl.flag(q, fl.give(actor, after), first)
    for k, (name, q) in reversed(list(enumerate(zip(items.BANNERS, QUEUE[len(items.SCENES):])))):
        words = fl.system("Demo_OpenDungeonMessage", {"MessageId": f"{MESSAGES}:Banner{k}"}, turn(q, False, done))
        if name in BANNER_FIRST:
            words = fl.system(*BANNER_FIRST[name], words)
        first = fl.flag(q, words, first)
    then = turn(SYNC, False, done)
    for name in reversed(COPIED):
        then = fl.flag(f"AP_Set_{name}", number(f"AP_Want_{name}", name, turn(f"AP_Set_{name}", False, then)), then)
    for name in reversed(TURNED_ON):
        then = fl.flag(f"AP_Want_{name}", turn(name, True, then), then)
    for name, action, n in UP:
        then = fl.flag(name, fl.system(action, {"Value": n, "IsMoveCenter": False}, turn(name, False, then)), then)
    for name in reversed(FOLLOW):
        on, off = turn(name, True, then), then
        if name in QUEST_FLAGS:  # (a quest starts as the game's own do, its first step then its flag - once: advancing
            # again would finish it -, and stays: its want is off after every load)
            on = fl.system("Demo_AdvanceQuest", {"QuestName": name.removesuffix("_Activated"), "StepName": "",
                                                 "ForceRunTelop": False}, on)
            on = fl.flag(name, then, on)
        else:
            off = turn(name, False, then)
        then = fl.flag(f"AP_Want_{name}", on, off)
    fl.entry("AP_Dispatch", fl.flag(SYNC, then, first))
    return flows.write(f)


def banner(lang, name, called):
    """a banner's words; called: what the game calls the item in that language"""
    if name in items.MAPS:
        return tr(lang, MAP, item=called)
    return tr(lang, BANNER_TEXT[name]) if name in BANNER_TEXT else tr(lang, GOT, item=called)


# ---- the traps
def env_tags(ov):
    """ENV's weather tags, wired to their flags and to an Area over the whole map, into ENV_TILE's static unit"""
    u = next(u for u in ov.units if u.tile == ENV_TILE and u.kind == "Static")
    column, row = u.tile.split("-")
    x, z = -4500.0 + 1000 * (ord(column) - ord("A")), -3500.0 + 1000 * (int(row) - 1)  # (the tile's middle)
    ys = sorted(o["Translate"][1] for o in u.objs if "Translate" in o) or [200.0]
    y = ys[len(ys) // 2]
    signal = lambda to: {"!Parameters": {"NoAutoDemoMember": False}, "DefinitionName": "BasicSig", "DestUnitHashId": to}

    def add(name, what, parameters, up=0, side=0, **more):
        u.objs.append({"!Parameters": parameters, "HashId": ov.new_hash(f"{u.tile}/{what}"), "SRTHash": 0,
                       "Translate": [float(x + side), float(y + up), z], "UnitConfigName": name, **more})
        return u.objs[-1]["HashId"]

    link = {"IncrementSave": False, "MakeSaveFlag": 0, "NoChangeSignal": False, "SaveFlagOnOffType": 0}
    ands = []
    for k, (flag, (palette, weather, effect, fire, degrees)) in enumerate(ENV.items()):
        tag = add("ChangeWeatherTag", f"{flag}/weather", {
            "BluffThunderOff": False, "CloudShadowOff": False, "FogMinusCorrection": False, "IgnitedLevel": fire,
            "PSelSpeed": 0, "PaletteSel": palette, "Weather": weather, "WeatherEff": effect,
            **dict.fromkeys(("TemperatureDay", "TemperatureNight", "TemperatureDirectDay", "TemperatureDirectNight"),
                            degrees)}, 4, 2 * k)
        ands.append(add("LinkTagAnd", f"{flag}/and", dict(link), 2, 2 * k, LinksToObj=[signal(tag)]))
        add("LinkTagAnd", f"{flag}/flag", link | {"SaveFlag": flag}, 0, 2 * k, LinksToObj=[signal(ands[-1])])
    add("Area", "area", {"AutoSave": False, "CameraPriority": 1, "CameraSet": "-", "ForceCalcInEvent": False,
                         "Shape": "Sphere"},
        Scale=12000.0, LinksToObj=[signal(h) for h in ands])  # (from any tile's middle to the map's farthest corner)
    u.changed = True


def spawns(ov):
    """SPAWNS in every area's Animal list, and the gated branches that make them in those lists' event"""
    # (their weapons: the six the overworld's map gives each most)
    worn = defaultdict(Counter)
    for u in ov.units:
        for o in u.objs:
            p = o.get("!Parameters") or {}
            carried = [p[k] for k in ("EquipItem1", "EquipItem2") if p.get(k, "Default") not in ("Default", "")]
            if carried:
                worn[o["UnitConfigName"]][",".join(carried)] += 1
    raw = nin.yaz0(ov.boot[AREAS])
    areas = byml.read(raw)
    for a in areas:
        if not isinstance(a.get("Animal"), list):  # (missing, or an empty string)
            a["Animal"] = []
        a["Animal"] += [{"name": e, "num": 1.0, "weapons": [{"name": w, "prob": float(n)} for w, n in worn[e].most_common(6)]}
                        for enemies, _ in SPAWNS.values() for e in enemies]
    data = byml.write(areas, byml.version(raw))
    ov.boot[AREAS] = nin.yaz0_pack(data)
    ov.need("Ecosystem/AreaData.byml", len(data))
    f = flows.read(ov.boot[SPAWN_FLOW])
    fl, start = flows.Flow(f), f.flowchart.entry_points[0]
    root = start.main_event.v
    if not isinstance(root.data, ForkEvent):  # (it starts with a check: a fork before it, as Waikuteru's)
        root = fl.fork([root])
        start.main_event = make_index(root)
    for flag, (enemies, most) in SPAWNS.items():
        make = fl.action("AutoPlacement", "CreateData", {"MinNum": 1, "MaxNum": most, "GroupRadius": 8.0, "OffsetPosY": 0.0,
                                                         "RideList": "", "Mimicry": False, "EquipWeaponActorCount": -1})
        gate = fl.switch("AutoPlacement", "CheckGameData", {"Label": flag}, {1: make})
        for e in enemies:
            root.data.forks.append(make_rindex(fl.switch("AutoPlacement", "EcoAreaActorName", {"ActorName": e}, {1: gate})))
    ov.boot[SPAWN_FLOW] = flows.write(f)
    ov.need(SPAWN_FLOW, len(ov.boot[SPAWN_FLOW]))


def flags_of(event):
    """the game data an event flow names"""
    said = [flows.action(e)[1] | flows.query(e)[1] for e in flows.read(event).flowchart.events]
    return {v for p in said for k, v in p.items() if k.startswith(("FlagName", "GameDataInt"))}


def main(ov):
    flow = f"EventFlow/{FLOW}{flows.EXT}"
    event = dispatch()
    data = nin.sarc_write({flow: event}, nin.yaz0(ov.read("Event/SignalFlowchart.sbeventpack")))
    ov.need(flow, len(event), new=True)
    ov.write(f"Event/{FLOW}.sbeventpack", nin.yaz0_pack(data, nin.yaz0_align(ov.read("Event/SignalFlowchart.sbeventpack"))),
             len(data), new=True)
    ov.events[f"{FLOW}<AP_Dispatch>"] = {"is_startable_air": True, "is_timeline": False, "mode": "Seamless",
                                         "subfile": [{"file": "GetDemo.bfevfl"}]}
    regions = [f"AP_Region_{i:02d}" for i in range(len(items.REGION_NAMES))]
    ov.flags(["AP_RegionLock", *regions], "saved")  # (region lock: the slot has it, a region's map received)
    ov.flags(["AP_Pending", "AP_Done", VOID, NEVER, "AP_GoalReady", *QUEUE, *ENV, *(f"AP_Want_{n}" for n in FOLLOW + TURNED_ON),
              *(f"AP_Set_{n}" for n in COPIED + ["Given"]), *(name for name, _, _ in UP)], "event")
    # (the quests' own flags: the game has them, saved)
    ov.flags(list(SPAWNS), "spawn")
    ov.numbers(["AP_Given", "AP_Seed"], saved=True)
    ov.numbers([f"AP_Want_{n}" for n in COPIED + ["Given", "Seed"]], saved=False)
    ours = {f for f in flags_of(event) if f.startswith("AP_")}
    assert ours <= ov.known(), f"the event's, not in the game data: {sorted(ours - ov.known())}"
    env_tags(ov)
    spawns(ov)
    names = own_items.names(ov)
    for lang, msg in ov.messages.items():
        msg.new(MESSAGES).add({**{f"Banner{k}": banner(lang, n, names[lang].get(n)) for k, n in enumerate(items.BANNERS)},
                               "SanctumSealed": tr(lang, SEALED)})
    ov.log(f"items: {len(items.SCENES)} scenes, {len(items.BANNERS)} banners in the event {FLOW}<AP_Dispatch>, "
           f"{len(TURNED_ON) + len(COPIED)} saved from their wants")
