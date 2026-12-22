"""Quests give the Archipelago Item instead of their reward.

A quest's check is its last step's flag (extract.py). Its reward is what an event gives around completing it: an item-get
scene (GetDemo<GetItemByName> / <GetManyItemsByName>) or rupees (Demo_IncreaseRupee) on the same path as a Demo_FlagON of
that flag or a Demo_AdvanceQuest into the last step (within REACH events either way). The scene gets the Archipelago Item
instead; rupees become 0, with an Archipelago Item scene after.

What they gave is in the item pool (worlds/botw/items.py), and so is what these no longer do: a minigame's prizes (every
tier, every run), the paraglider, the runes and their "+", the Trials' power for the Master Sword, the slots of Hestu's
trades and his gift, the Champions' Ballad's "+" powers and its Master Cycle.

Event packs carry their own copies of the flows they use, so every copy of a changed flow is changed.
Left as they are: KEEP, and rewards picked by an argument (the caller decides the item).
"""
from collections import Counter, defaultdict

from evfl.util import make_index, make_rindex

import byml
import flows
import nin
from ap_item import NAME
from game import TITLE
from overlay import EVENTS

REACH = 30
KEEP = {
    "CompleteDungeon",   # the monks' Spirit Orb: strip_rewards.py
    "ShieldofKolog",     # the Test of Wood's gear: lent for the trial and taken back, the trial needs it
    "GanonQuest", "bf2_collabo",  # not checks
}
GIVE = ("GetItemByName", "GetManyItemsByName")
SWORD_POWER, SWORD_FULL = "MasterSword_Add_Power", "Open_MasterSword_FullPower"
# the runes and their "+": the plateau shrines' terminals (Demo003_0: their own flags are the checks), the Sheikah Sensor
# (Demo004_0, Purah's Demo032_0) and Purah's upgrades (Demo032_0; Hateno_SheikPad_Lv2_Total counts them: the checks)
RUNE_PLUS = ("IsGet_Obj_RemoteBombLv2", "IsGet_Obj_StopTimerLv2", "IsGet_Obj_SheikSensorLv2")
SENSOR = ("IsGet_Obj_SheikSensor", "IsStart_Obj_SheikSensor")
RUNES = ("IsGet_Obj_RemoteBomb", "IsGet_Obj_StopTimer", "IsGet_Obj_Magnetglove", "IsGet_Obj_IceMaker", *SENSOR, *RUNE_PLUS)
CYCLE = "IsGet_Obj_Motorcycle"
SLOTS = ("WeaponPorchStockNum", "BowPorchStockNum", "ShieldPorchStockNum")
VOID, NEVER = "AP_Void", "AP_Never"  # flags no event reads (where the game's own gifts go now), and that none sets
# a flow has something to change only with one of these in it (reading each of the game's takes a while)
MARKS = [m.encode() for m in (*GIVE, "Demo_IncreaseRupee", SWORD_POWER, SWORD_FULL, "PorchStockNum", "IsGet_Obj_", SENSOR[1],
                              "Demo_OpenItemDownloadDemo", "Demo_DeletePorchItemInEquip", "BossRoom0", "BossRoom1")]


def is_minigame(name):
    return name.startswith("MiniGame") or name.endswith("_mini")


def scene(e):
    """the item an item-get scene gives (None: not one, or picked by an argument)"""
    d = e.data
    if getattr(d, "res_flowchart_name", None) == "GetDemo" and d.entry_point_name in GIVE:
        item = d.params.data.get("CheckTargetActorName")
        return item if isinstance(item, str) else None
    return None


def rupees(e):
    """the rupees an event gives (0: none)"""
    act, p = flows.action(e)
    n = p.get("Value") if act == "Demo_IncreaseRupee" else 0
    return n if isinstance(n, int) and n > 0 else 0


# ---- what is changed whatever the quest: each is a function (flow's Flow, event) that does it
def _void(fl, e):
    e.data.params.data["FlagName"] = VOID


def _no_value(fl, e):
    e.data.params.data["Value"] = 0


def _give(fl, e):
    e.data.params.data["CheckTargetActorName"] = NAME


def _no_rupees(fl, e):  # (and the Archipelago Item's scene right after)
    _no_value(fl, e)
    e.data.nxt = make_index(fl.give(NAME, e.data.nxt.v))


def _no_power(fl, e):  # (+0: the action the flow already has for it)
    actor = fl.actor(e.data.actor.v.identifier.name, actions=["Demo_IncreaseGameDataInt"])
    e.data.actor_action = make_rindex(actor.find_action("Demo_IncreaseGameDataInt"))
    _no_value(fl, e)


def _not_awakened(fl, e):  # (the trial's own clear flag instead: it goes on right after anyway)
    e.data.params.data["FlagName"] = "100enemy_Clear_Senior"


def _keep_power(fl, e):  # (the power its "+" was going to replace stays: the Archipelago Item leaves the pouch instead)
    e.data.params.data["PorchItemName"] = NAME


def _never(fl, e):  # (Purah's offers: open until bought)
    e.data.params.data["FlagName"] = NEVER


def _skip(fl, e):
    fl.redirect(e, e.data.nxt.v)


def _has_sensor(fl, e):
    # (a tower, Demo004_0: the first one gave the sensor and showed it off - its gauge waits for a sensor Link may not
    # have, so the event never ended. Always the way for one he already has)
    e.data.cases = {c: e.data.cases[1] for c in e.data.cases}


def _download(fl, e):
    """a rune's screen: the Archipelago Item's scene, then what came after (a plateau terminal: after Zelda's words about
    the rune, which close that screen)"""
    after = e.data.nxt.v
    if fl.fc.name == "Demo003_0":
        after = after.data.nxt.v
        assert flows.action(after)[0] == "Demo_OpenMessageDialog", after.name
        after = after.data.nxt.v
    fl.redirect(e, fl.give(NAME, after))


def _goal_gate(fl, e):
    """Hyrule Castle's sanctum, first visit and later: Calamity Ganon only once the goal is met (AP_GoalReady, the
    client's). Until then the game's banner and no fight: it stays empty until Link comes back"""
    sealed = fl.system("Demo_OpenDungeonMessage", {"MessageId": "EventFlowMsg/Archipelago:SanctumSealed"})
    gate = fl.flag("AP_GoalReady", e, sealed)
    for ep in fl.fc.entry_points:
        if ep.main_event.v is e:
            ep.main_event = make_index(gate)


NEW_SCENE = (_no_rupees, _download)  # (an item-get scene where there wasn't one)
GIVES = (_give, *NEW_SCENE)


def always(name, f):
    """{event name: (what for: a quest's name in the game, or ours, how to change it)} whatever quest is done there"""
    out = {}
    for e in f.flowchart.events:
        act, p = flows.action(e)
        ask, asked = flows.query(e)
        d, flag = e.data, p.get("FlagName") if act == "Demo_FlagON" else None
        asked = asked.get("FlagName") if ask == "CheckFlag" else None
        gift = scene(e) or ""
        if act in ("Demo_SetGameDataInt", "Demo_IncreaseGameDataInt") and p.get("GameDataIntName") == SWORD_POWER:
            out[e.name] = "100enemy", _no_power
        elif act == "Demo_IncreaseGameDataInt" and p.get("GameDataIntName") in SLOTS:
            out[e.name] = "Hestu", _no_value
        elif flag == SWORD_FULL:
            out[e.name] = "100enemy", _not_awakened
        elif flag in RUNES:
            out[e.name] = "Runes", _void
        elif flag == CYCLE:
            out[e.name] = "BalladOfHeroes", _void
        elif act == "Demo_OpenItemDownloadDemo" and (name == "Demo003_0" or p.get("IsPowerUp")):
            out[e.name] = "Runes", _download
        elif act == "Demo_DeletePorchItemInEquip" and str(p.get("PorchItemName", "")).startswith("Obj_HeroSoul_"):
            out[e.name] = "BalladOfHeroes", _keep_power
        elif asked in RUNE_PLUS:
            out[e.name] = "Runes", _never
        elif asked in SENSOR and name == "Demo004_0":
            out[e.name] = "Runes", _has_sensor
        elif name == "Demo003_0" and (getattr(d, "res_flowchart_name", ""), getattr(d, "entry_point_name", "")) == \
                ("OperationGuide", "Guide_ItemUse"):  # (how to use a rune Link didn't get)
            out[e.name] = "Runes", _skip
        elif gift.startswith("Obj_DLC_HeroSoul_"):
            out[e.name] = "BalladOfHeroes", _give
        elif gift == "Obj_ProofKorok":
            out[e.name] = "Hestu", _give
        elif gift == "PlayerStole2":
            out[e.name] = "FindDungeon", _give
    if name == "HyruleCastle":
        for ep in f.flowchart.entry_points:
            if ep.name in ("BossRoom0", "BossRoom1"):
                out[ep.main_event.v.name] = "Sanctum", _goal_gate
    return out


def reach(start):
    seen, front = set(), [(start, 0)]
    while front:
        e, far = front.pop()
        if e.name not in seen and far <= REACH:
            seen.add(e.name)
            front += [(x, far + 1) for x in flows.after(e)]
    return seen


def rewards(name, f, quests):
    """the same for the rewards of the quests done in this flow, and every prize of a minigame's own"""
    events = {e.name: e for e in f.flowchart.events}
    if is_minigame(name):
        return {n: (name, _give) for n, e in events.items() if scene(e)}
    done = defaultdict(set)  # quest -> the events here that end it
    for n, e in events.items():
        act, p = flows.action(e)
        for q, (flag, last) in quests.items() if act in ("Demo_FlagON", "Demo_AdvanceQuest") else ():
            if p.get("FlagName") == flag if act == "Demo_FlagON" else \
                    (p.get("QuestName") or name) == q and p.get("StepName") == last:
                done[q].add(n)
    from_end = {n: reach(events[n]) for ends in done.values() for n in ends}
    out = {}
    for n, e in events.items() if done else ():
        if scene(e) or rupees(e):
            after = reach(e)
            for q, ends in done.items():
                if ends & after or any(n in from_end[end] for end in ends):
                    out[n] = q, _give if scene(e) else _no_rupees
    return out


def main(ov):
    title = ov.pack(TITLE)
    quests = {}  # {quest: (its last step's flag, that step)}
    for q in byml.read(title["Quest/QuestProduct.sbquestpack"]):
        if q["Name"] not in KEEP and not is_minigame(q["Name"]):
            quests[q["Name"]] = q["Steps"][-1]["NextFlag"], q["Steps"][-1]["Name"]
    # which events of which flows (by file name) to change
    packs = [TITLE, *ov.files("Event", ".sbeventpack")]
    flow_of = lambda key: key.rsplit("/", 1)[1].removesuffix(flows.EXT)
    change, holds = {}, defaultdict(list)  # {flow file: {event name: (what for, how)}}, {pack: its flow files}
    seen = set()
    for rel in packs:
        for key, data in (title if rel == TITLE else nin.Sarc(ov.read(rel))).items():
            if not key.endswith(flows.EXT):
                continue
            holds[rel].append(key)
            if key in seen or not any(m in data for m in MARKS):
                continue
            seen.add(key)
            f = flows.read(data)
            found = rewards(flow_of(key), f, quests) | always(flow_of(key), f)
            if found:
                change[key] = found
    # which check each flow's Archipelago Item stands for (not the minigames': they pay at every win)
    for key, events in change.items():
        whose = {q for q, how in events.values() if how in GIVES}
        if len(whose) == 1 and (q := whose.pop()) in quests:
            ov.gifts[flow_of(key)] = quests[q][0]
    # every copy of them
    packed = 0
    for rel in packs:
        mine = [key for key in holds[rel] if key in change]
        if not mine:
            continue
        raw = None if rel == TITLE else ov.read(rel)
        files = title if rel == TITLE else nin.sarc(raw)
        for key in mine:
            f = flows.read(files[key])
            fl = flows.Flow(f)
            for e in list(f.flowchart.events):
                if e.name in change[key]:
                    change[key][e.name][1](fl, e)
            files[key] = flows.write(f)
            ov.need(key, len(files[key]), new=True)
        if raw:
            data = nin.sarc_write(files, nin.yaz0(raw))
            ov.write(rel, nin.yaz0_pack(data, nin.yaz0_align(raw)), len(data), new=True)
        packed += 1
    # an event now playing the item-get scene where it didn't lists GetDemo among the flows it loads, as the game's do
    fresh = {flow_of(k) + flows.EXT for k, ev in change.items() if any(how in NEW_SCENE for _, how in ev.values())}
    for name, line in byml.read(ov.boot[EVENTS]).items():
        loads = {x["file"] for x in line.get("subfile", ())}
        if (name.split("<")[0] + flows.EXT in fresh or fresh & loads) and "GetDemo.bfevfl" not in loads:
            line.setdefault("subfile", []).append({"file": "GetDemo.bfevfl"})
            ov.events[name] = line
    whose = Counter(q for ev in change.values() for q, _ in ev.values())
    ov.log("quests: " + ", ".join(f"{q} {n}" if n > 1 else q for q, n in sorted(whose.items())))
    ov.log(f"quests: {len(whose)} of them, {sum(whose.values())} changes in {len(change)} flows, {packed} packs")
