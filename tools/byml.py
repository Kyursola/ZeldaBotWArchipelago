"""BYML (little-endian, as on the Switch) read and write, keeping every value's type so a rewritten file is what the
game expects. Plain Python containers; numbers come back as S32/U32/F32/S64/U64/F64 (int/float subclasses), and a
plain int or float written is s32 / f32. What is read may be packed (Yaz0).

    python tools/byml.py <file.smubin>   # self-check: read, write, read again, compare
"""
import struct
import sys

import nin


class S32(int): T = 0xD1
class U32(int): T = 0xD3
class S64(int): T = 0xD4
class U64(int): T = 0xD5
class F32(float): T = 0xD2
class F64(float): T = 0xD6


def read(data: bytes):
    data = nin.yaz0(data)
    if data[:2] != b"YB":
        raise ValueError("not a little-endian BYML")
    unpack = struct.unpack_from
    u32 = lambda o: unpack("<I", data, o)[0]

    def table(off):
        if not off:
            return []
        n = u32(off) >> 8
        return [data[off + o:data.index(b"\0", off + o)].decode("utf8") for o in unpack(f"<{n}I", data, off + 4)]

    keys, strs, root_off = table(u32(4)), table(u32(8)), u32(12)

    def node(t, v):
        if t == 0xA0: return strs[v]
        if t == 0xD2: return F32(struct.unpack("<f", struct.pack("<I", v))[0])
        if t == 0xD1: return S32(v if v < 0x80000000 else v - 0x100000000)
        if t == 0xC1: return dct(v)
        if t == 0xC0: return arr(v)
        if t == 0xD0: return bool(v)
        if t == 0xD3: return U32(v)
        if t == 0xD4: return S64(unpack("<q", data, v)[0])
        if t == 0xD5: return U64(unpack("<Q", data, v)[0])
        if t == 0xD6: return F64(unpack("<d", data, v)[0])
        if t == 0xFF: return None
        raise ValueError(f"BYML node type {t:#x}")

    def arr(off):
        n = u32(off) >> 8
        return [node(t, v) for t, v in zip(data[off + 4:off + 4 + n], unpack(f"<{n}I", data, off + 4 + (n + 3 & ~3)))]

    def dct(off):
        kv = unpack(f"<{2 * (u32(off) >> 8)}I", data, off + 4)
        return {keys[w & 0xFFFFFF]: node(w >> 24, v) for w, v in zip(kv[::2], kv[1::2])}

    return arr(root_off) if data[root_off] == 0xC0 else dct(root_off)


def version(data: bytes) -> int:
    return struct.unpack_from("<H", data, 2)[0]


def write(root, version: int = 2, more=(), apart=()) -> bytes:
    """more: strings for its table that nothing in it uses (yet: tools/real_rewards.py); apart: id() of containers written
    on their own, even with another just like them"""
    keys, strs = set(), set(more)
    shapes, shape = {}, {}  # identical containers are written once, as Nintendo's files do (else maps outgrow their size
    #                         table): {what one holds: its number}, {id() of a container: its number}

    def look(n):  # (what a value is, for `shapes`; its keys and strings noted on the way)
        t = type(n)
        if t is str:
            strs.add(n)
            return n
        if t is dict:
            keys.update(n)
            k = tuple([(k, look(n[k])) for k in sorted(n)])
        elif t is list:
            k = (None, *[look(v) for v in n])
        else:
            return t, n or repr(n)  # (0.0 isn't -0.0)
        shape[id(n)] = shapes.setdefault(k, len(shapes))
        return shape[id(n)], None, None

    look(root)
    keys, strs = (sorted(s, key=str.encode) for s in (keys, strs))  # (sorted: the game refuses a file whose tables aren't)
    kidx, sidx = {k: i for i, k in enumerate(keys)}, {s: i for i, s in enumerate(strs)}
    out = bytearray(16)

    def align(a):
        out.extend(b"\0" * (-len(out) % a))

    def put_table(items):
        if not items:
            return 0
        align(4)
        start, enc, pos = len(out), [s.encode() + b"\0" for s in items], 4 + 4 * (len(items) + 1)
        out.extend(struct.pack("<I", 0xC2 | len(items) << 8))
        for e in enc:
            out.extend(struct.pack("<I", pos))
            pos += len(e)
        out.extend(struct.pack("<I", pos) + b"".join(enc))
        return start

    k_off, s_off = put_table(keys), put_table(strs)
    float32, bits32 = struct.Struct("<f").pack, struct.Struct("<I").unpack
    big = {0xD4: "<q", 0xD5: "<Q", 0xD6: "<d"}
    kind = {t: t.T for t in (S32, U32, F32, S64, U64, F64)}
    kind |= {str: 0xA0, list: 0xC0, dict: 0xC1, bool: 0xD0, int: 0xD1, float: 0xD2, type(None): 0xFF}
    later, written = [], {}  # (place to patch, 8 bytes): 64-bit values go after the containers; {shape: its place}

    def container(n):
        # (4-aligned from here on: the tables end anywhere, a container never does but for an array's types, padded)
        if id(n) not in apart:
            if shape[id(n)] in written:
                return written[shape[id(n)]]
            written[shape[id(n)]] = len(out)
        start = len(out)
        if type(n) is dict:
            names, values = zip(*sorted(n.items())) if n else ((), ())
            at, step = start + 8, 8
        else:
            names, values = None, n
            at, step = start + 4 + (len(n) + 3 & ~3), 4
        types, words, down = [kind[type(v)] for v in values], [], []
        for i, (t, v) in enumerate(zip(types, values)):
            if t == 0xA0: w = sidx[v]
            elif t == 0xD2: w = bits32(float32(v))[0]
            elif t in (0xC0, 0xC1): w = 0; down.append((at + step * i, v))
            elif t in big: w = 0; later.append((at + step * i, struct.pack(big[t], v)))
            else: w = (v or 0) & 0xFFFFFFFF
            words.append(w)
        if names is None:
            out.extend(struct.pack("<I", 0xC0 | len(n) << 8) + bytes(types) + b"\0" * (-len(n) % 4))
            out.extend(struct.pack(f"<{len(n)}I", *words))
        else:
            row = [x for k, t, w in zip(names, types, words) for x in (kidx[k] | t << 24, w)]
            out.extend(struct.pack(f"<{1 + len(row)}I", 0xC1 | len(n) << 8, *row))
        for o, v in down:
            struct.pack_into("<I", out, o, container(v))
        return start

    align(4)
    root_off = container(root)
    for at, val in later:
        align(8)
        struct.pack_into("<I", out, at, len(out))
        out.extend(val)
    out[0:16] = b"YB" + struct.pack("<HIII", version, k_off, s_off, root_off)
    return bytes(out)


def accepted(data: bytes) -> bool:
    """Would the game take this file? It checks both tables before it reads anything: each string where the one before
    ends, and none that sorts before it - a whole map unit is refused for one name out of order"""
    u32 = lambda o: struct.unpack_from("<I", data, o)[0]
    for t in (u32(4), u32(8)):
        if not t:
            continue
        n = u32(t) >> 8
        at = struct.unpack_from(f"<{n + 1}I", data, t + 4)
        s = [data[t + a:data.index(b"\0", t + a)] for a in at[:-1]]
        if data[t] != 0xC2 or not n or at[0] != 4 * n + 8 or any(x >= y for x, y in zip(at, at[1:])) or \
                any(data[t + a - 1] for a in at) or any(x > y for x, y in zip(s, s[1:])):
            return False
    return data[:2] == b"YB"


class Places:
    """Where the values of an (unpacked) file are, to change them in it"""
    def __init__(self, data):
        self.data = data
        self.keys, self.strings = (self._table(self.u32(o)) for o in (4, 8))  # [(where it is, its bytes)]
        self.root = 12

    def u32(self, at):
        return struct.unpack_from("<I", self.data, at)[0]

    def _table(self, off):
        at = [off + o for o in struct.unpack_from(f"<{self.u32(off) >> 8}I", self.data, off + 4)] if off else []
        return [(o, bytes(self.data[o:self.data.index(b"\0", o)])) for o in at]

    def get(self, at, key, must=False):
        """where the value under that key is, in the dictionary the value at `at` leads to; None: no such key"""
        off = self.u32(at)
        for k in range(self.u32(off) >> 8):
            if self.keys[self.u32(off + 4 + 8 * k) & 0xFFFFFF][1] == key.encode():
                return off + 8 + 8 * k
        assert not must, key
        return None

    def items(self, at):
        """where each value of the array that one leads to is"""
        off = self.u32(at)
        n = self.u32(off) >> 8
        return [off + 4 + (n + 3 & ~3) + 4 * k for k in range(n)]


if __name__ == "__main__":
    raw = nin.yaz0(open(sys.argv[1], "rb").read())
    a = read(raw)
    b = read(write(a, version(raw)))
    assert a == b and repr(a) == repr(b), "round trip differs"
    print("ok", len(raw), "bytes")
