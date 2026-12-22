"""Nintendo's formats as Breath of the Wild's Switch files have them: Yaz0 (packed data), SARC (archives), MSBT
(messages). The others: byml.py, flows.py (event flows), textures.py."""
import struct

import oead


# ---- Yaz0
def yaz0(data):
    """the data unpacked (as it is, if it wasn't packed)"""
    return bytes(oead.yaz0.decompress(data)) if data[:4] == b"Yaz0" else bytes(data)


def yaz0_align(raw):
    """what its header says of the buffer the game unpacks it into (a layout: 0x1000; with 0 there, a crash)"""
    return struct.unpack_from(">I", raw, 8)[0]


def yaz0_pack(data, align=0, level=7):
    return bytes(oead.yaz0.compress(data, data_alignment=align, level=level))


def yaz0_store(data, align=0):
    """Yaz0 without compression, every byte as itself where `stored` says: the game unpacks it like any other"""
    groups = (len(data) + 7) // 8
    out = bytearray(16 + groups + len(data))
    out[:16] = b"Yaz0" + struct.pack(">III", len(data), align, 0)
    out[16::9] = b"\xff" * groups
    for k in range(8):
        out[17 + k::9] = data[k::8]
    return bytes(out)


def stored(at):
    """where byte `at` of the data is in its yaz0_store"""
    return 16 + at // 8 * 9 + 1 + at % 8


def yaz0_keep(data, align, keep):
    """packed, but for the bytes at `keep`: each written as itself and copied by nothing else, so that it can be changed in
    the packed file: (packed, {place: place in the packed file}). Every other piece as oead packs it."""
    raw = yaz0_pack(data, align, 9)
    held = bytearray(len(data) + 1)
    for k in keep:
        held[k] = 1
    ops, i, at = [], 16, 0  # (place, None: the byte itself, or the copy's bytes)
    while at < len(data):
        code = raw[i]
        i += 1
        for bit in range(7, -1, -1):
            if at >= len(data):
                break
            if code >> bit & 1:
                ops.append((at, None))
                i += 1
                at += 1
                continue
            b1, b2 = raw[i], raw[i + 1]
            dist, n, step = ((b1 & 0xF) << 8 | b2) + 1, (b1 >> 4) + 2, 2
            if not b1 >> 4:
                n, step = raw[i + 2] + 0x12, 3
            if 1 in held[at - dist:at - dist + n] or 1 in held[at:at + n]:
                ops += [(k, None) for k in range(at, at + n)]
            else:
                ops.append((at, raw[i:i + step]))
            i += step
            at += n
    out, where = bytearray(raw[:16]), {}
    for k in range(0, len(ops), 8):
        head = len(out)
        out.append(0)
        for j, (o, copy) in enumerate(ops[k:k + 8]):
            if copy is None:
                out[head] |= 0x80 >> j
                if held[o]:
                    where[o] = len(out)
                out.append(data[o])
            else:
                out += copy
    return bytes(out), where


# ---- SARC
class Sarc:
    """An archive's files by name. One put back goes where it was, every other byte of the archive kept (a layout archive
    laid out anew crashes the game); a bigger one that has no room there goes to the end."""
    HEAD, NODE = 0x14, 16

    def __init__(self, raw):
        self.data = d = bytearray(yaz0(raw))
        assert d[:4] == b"SARC" and d[6:8] == b"\xff\xfe", "not a (little-endian) SARC"
        self.base = struct.unpack_from("<I", d, 0x0C)[0]
        count = struct.unpack_from("<H", d, self.HEAD + 6)[0]
        names = self.HEAD + 12 + count * self.NODE + 8
        self.nodes = {}  # name -> where its line of the file table is
        for k in range(count):
            node = self.HEAD + 12 + k * self.NODE
            o = names + (struct.unpack_from("<I", d, node + 4)[0] & 0xFFFF) * 4
            self.nodes[d[o:d.index(b"\0", o)].decode()] = node

    def _range(self, name):
        return struct.unpack_from("<II", self.data, self.nodes[name] + 8)

    def __iter__(self):
        return iter(self.nodes)

    def __contains__(self, name):
        return name in self.nodes

    def __getitem__(self, name):
        start, end = self._range(name)
        return bytes(self.data[self.base + start:self.base + end])

    def items(self):
        return ((name, self[name]) for name in self.nodes)

    def at(self, name):
        """where a file starts, in the archive"""
        return self.base + self._range(name)[0]

    def __setitem__(self, name, new):
        start = self._range(name)[0]
        room = min([s for s, _ in map(self._range, self.nodes) if s > start] + [len(self.data) - self.base])
        if start + len(new) > room:  # (aligned as big as anything is)
            self.data += bytes(-len(self.data) % 0x2000)
            start = room = len(self.data) - self.base
        end = start + len(new)
        self.data[self.base + start:self.base + max(room, end)] = new + bytes(max(room - end, 0))
        struct.pack_into("<II", self.data, self.nodes[name] + 8, start, end)
        struct.pack_into("<I", self.data, 8, len(self.data))

    def __bytes__(self):
        return bytes(self.data)


def sarc(raw):
    """{name: bytes} of an archive"""
    return dict(Sarc(raw).items())


def sarc_write(files, like=None):
    """An archive of {name: bytes} laid out anew, as Nintendo's own tool does; like: the (unpacked) one it was, or one of
    its kind"""
    w = oead.SarcWriter(oead.Endianness.Little)
    if like:
        was = Sarc(like)
        w = oead.SarcWriter.from_sarc(oead.Sarc(like))
        if all(was.at(n) % 0x100 == 0 for n in was):  # (an event's pack, which oead doesn't see)
            w.set_min_alignment(0x100)
        for name in was.nodes.keys() - files.keys():
            del w.files[name]
    for name, data in files.items():
        w.files[name] = data
    return bytes(w.write()[1])


# ---- MSBT
class Msbt:
    """A message file: its texts by label, to read (msbt[label], the control tags dropped) and to add to; bytes(msbt) is
    the file, every other section as it was"""
    def __init__(self, data):
        assert data[:8] == b"MsgStdBn" and data[8:10] == b"\xff\xfe", "not a (little-endian) MSBT"
        self.head, self.sections, self.changed = data[:0x20], {}, False
        o = 0x20
        for _ in range(struct.unpack_from("<H", data, 0x0E)[0]):
            size = struct.unpack_from("<I", data, o + 4)[0]
            self.sections[bytes(data[o:o + 4])] = bytes(data[o + 16:o + 16 + size])
            o = o + 16 + size + 15 & ~15
        text, labels = self.sections[b"TXT2"], self.sections[b"LBL1"]
        n = struct.unpack_from("<I", text, 0)[0]
        at = [*struct.unpack_from(f"<{n}I", text, 4), len(text)]
        self.texts = [text[a:b] for a, b in zip(at, at[1:])]  # (as they are: UTF-16, their tags in)
        self.buckets, self.number = [], {}  # each bucket's labels, in order; label -> its text's number
        for b in range(struct.unpack_from("<I", labels, 0)[0]):
            count, o = struct.unpack_from("<II", labels, 4 + 8 * b)
            self.buckets.append([])
            for _ in range(count):
                name = labels[o + 1:o + 1 + labels[o]].decode()
                o += 1 + labels[o]
                self.buckets[-1].append(name)
                self.number[name] = struct.unpack_from("<I", labels, o)[0]
                o += 4

    def __iter__(self):
        return iter(self.number)

    def __contains__(self, label):
        return label in self.number

    def __getitem__(self, label):
        raw, out, i = self.texts[self.number[label]], [], 0
        chars = struct.unpack(f"<{len(raw) // 2}H", raw[:len(raw) & ~1])
        while i < len(chars):
            if chars[i] == 0x0E:  # (a tag: its group, its type, how many bytes follow)
                i += 4 + chars[i + 3] // 2
            elif chars[i] == 0x0F:
                i += 3
            else:
                if chars[i]:
                    out.append(chr(chars[i]))
                i += 1
        return "".join(out)

    def items(self):
        return ((label, self[label]) for label in self.number)

    def add(self, labels):
        """{label: text}: a label it has gets the new text"""
        self.changed = True
        for label, text in labels.items():
            raw = text.encode("utf-16-le") + b"\0\0"
            if label in self.number:
                self.texts[self.number[label]] = raw
                continue
            h = 0
            for c in label.encode():
                h = (h * 0x492 + c) & 0xFFFFFFFF
            self.buckets[h % len(self.buckets)].append(label)
            self.number[label] = len(self.texts)
            self.texts.append(raw)

    def __bytes__(self):
        return self._write()[0]

    def places(self):
        """{label: (where its text's number is in the file, that number)}"""
        return {label: (o, self.number[label]) for label, o in self._write()[1].items()}

    def _write(self):
        sections, was = dict(self.sections), struct.unpack_from("<I", self.sections[b"TXT2"], 0)[0]
        head, body, at = bytearray(struct.pack("<I", len(self.buckets))), bytearray(), {}
        first = 4 + 8 * len(self.buckets)
        for b in self.buckets:
            head += struct.pack("<II", len(b), first + len(body))
            for label in b:
                body += bytes([len(label.encode())]) + label.encode()
                at[label] = first + len(body)
                body += struct.pack("<I", self.number[label])
        sections[b"LBL1"] = bytes(head + body)
        starts, o = [], 4 + 4 * len(self.texts)
        for t in self.texts:
            starts.append(o)
            o += len(t)
        sections[b"TXT2"] = struct.pack(f"<{1 + len(starts)}I", len(starts), *starts) + b"".join(self.texts)
        if b"ATR1" in sections and len(starts) > was:  # (each text's attributes: none for the new ones)
            a = sections[b"ATR1"]
            count, size = struct.unpack_from("<II", a, 0)
            assert len(a) == 8 + count * size, "attributes with strings: not handled"
            sections[b"ATR1"] = struct.pack("<II", len(starts), size) + a[8:] + bytes(size * (len(starts) - count))
        if b"TSY1" in sections:
            sections[b"TSY1"] += bytes(4 * (len(starts) - was))
        out = bytearray(self.head)
        for magic, data in sections.items():
            if magic == b"LBL1":
                at = {label: len(out) + 16 + o for label, o in at.items()}
            out += magic + struct.pack("<III", len(data), 0, 0) + data
            out += b"\xab" * (-len(out) % 16)
        struct.pack_into("<I", out, 0x12, len(out))
        return bytes(out), at
