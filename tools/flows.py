"""Event flows (BFEVFL, through the evfl library): read and written, followed, added to."""
import io

import evfl
from evfl import Container, EntryPoint, Event
from evfl.actor import Actor
from evfl.common import ActorIdentifier, StringHolder
from evfl.event import ActionEvent, ForkEvent, JoinEvent, SubFlowEvent, SwitchEvent
from evfl.util import make_index, make_rindex

EXT = ".bfevfl"
SYSTEM = "EventSystemActor"  # (the actor of most of the game's own actions)


def read(data):
    f = evfl.EventFlow()
    f.read(data)
    return f


def new(name):
    f = evfl.EventFlow()
    f.name, f.flowchart = name, evfl.flowchart.Flowchart()
    f.flowchart.name = name
    return f


def write(f):
    out = io.BytesIO()
    f.write(out)
    return out.getvalue()


def after(event):
    """the events that may come right after"""
    d = event.data
    to = [*getattr(d, "cases", {}).values(), *getattr(d, "forks", ()), getattr(d, "join", None), getattr(d, "nxt", None)]
    return [x.v for x in to if x and x.v]


def action(event):
    """(the name of the action an event is, its parameters), or (None, {})"""
    d = event.data
    return (str(d.actor_action.v), d.params.data if d.params else {}) if isinstance(d, ActionEvent) else (None, {})


def query(event):
    """(the name of the question a switch asks, its parameters), or (None, {})"""
    d = event.data
    return (str(d.actor_query.v), d.params.data if d.params else {}) if isinstance(d, SwitchEvent) else (None, {})


class Flow:
    """a flow's events, to change and to add to"""
    def __init__(self, f):
        self.fc = f.flowchart
        self._names = {e.name for e in self.fc.events}

    def actor(self, name, actions=(), queries=()):
        a = next((a for a in self.fc.actors if a.identifier.name == name and not a.identifier.sub_name), None)
        if a is None:
            a = Actor()
            a.identifier = ActorIdentifier(name)
            a.params = Container()
            a.params.data.update({"CreateMode": 0, "IsGrounding": False, "IsWorld": False, "PosX": 0.0, "PosY": 0.0,
                                  "PosZ": 0.0, "RotX": 0.0, "RotY": 0.0, "RotZ": 0.0})
            self.fc.actors.append(a)
        for want, have in ((actions, a.actions), (queries, a.queries)):
            have += [StringHolder(n) for n in want if not any(str(x) == n for x in have)]
        return a

    def _add(self, data):
        e, n = Event(), len(self.fc.events)
        while f"AP{n}" in self._names:
            n += 1
        e.name, e.data = f"AP{n}", data
        self._names.add(e.name)
        self.fc.events.append(e)
        return e

    @staticmethod
    def _params(values):
        c = Container()
        c.data.update(values)
        return c

    def action(self, actor, name, params, then=None):
        a, d = self.actor(actor, actions=[name]), ActionEvent()
        d.actor, d.actor_action, d.params = make_rindex(a), make_rindex(a.find_action(name)), self._params(params)
        d.nxt = make_index(then)
        return self._add(d)

    def system(self, name, params=(), then=None):
        """an action of the event system, waited for"""
        return self.action(SYSTEM, name, {"IsWaitFinish": True, **dict(params)}, then)

    def switch(self, actor, query, params, cases):
        a, d = self.actor(actor, queries=[query]), SwitchEvent()
        d.actor, d.actor_query, d.params = make_rindex(a), make_rindex(a.find_query(query)), self._params(params)
        d.cases = {k: make_rindex(v) for k, v in cases.items()}
        return self._add(d)

    def flag(self, name, on, off):
        """`on` when that flag is, else `off`"""
        return self.switch(SYSTEM, "CheckFlag", {"FlagName": name}, {1: on, 0: off})

    def subflow(self, flow, entry, params, then=None):
        d = SubFlowEvent()
        d.res_flowchart_name, d.entry_point_name, d.params = flow, entry, self._params(params)
        d.nxt = make_index(then)
        return self._add(d)

    def give(self, actor, then=None):
        """the game's item-get scene, which puts the item in the pouch"""
        return self.subflow("GetDemo", "GetItemByName", {"CheckTargetActorName": actor, "IsInvalidOpenPouch": False}, then)

    def fork(self, branches):
        """the branches side by side"""
        join, d = self._add(JoinEvent()), ForkEvent()
        d.forks, d.join = [make_rindex(b) for b in branches], make_rindex(join)
        return self._add(d)

    def entry(self, name, first):
        ep = EntryPoint(name)
        ep.main_event = make_index(first)
        self.fc.entry_points.append(ep)

    def redirect(self, old, to):
        """all that led to an event leads to another (what that one leads to stays); None: ends there"""
        for e in self.fc.events:
            d = e.data
            if e is to:
                continue
            if isinstance(d, ForkEvent):
                d.forks = [make_rindex(to) if b.v is old else b for b in d.forks if to or b.v is not old]
            elif isinstance(d, SwitchEvent):
                d.cases = {c: make_rindex(to) if b.v is old else b for c, b in d.cases.items() if to or b.v is not old}
            elif getattr(d, "nxt", None) and d.nxt.v is old:
                d.nxt = make_index(to)
        for ep in self.fc.entry_points:
            if ep.main_event.v is old:
                ep.main_event = make_index(to)
