"""Adds Duration and Cues to a MediaRecorder WebM so players can show a length and seek.
Usage: python3 fix_webm.py in.webm out.webm. No re-encoding; only metadata is added."""
import struct
import sys

d = open(sys.argv[1], "rb").read()
SEG, INFO, TRACKS, CLUSTER, SBLOCK, TC = 0x18538067, 0x1549A966, 0x1654AE6B, 0x1F43B675, 0xA3, 0xE7


def vint(i, marker=False):
    f = d[i]
    n = 1
    while not f & (0x80 >> (n - 1)):
        n += 1
    v = f if marker else f & ((0x80 >> (n - 1)) - 1)
    for k in range(1, n):
        v = (v << 8) | d[i + k]
    return v, n


def elem(i):
    id_, n = vint(i, True)
    sz, m = vint(i + n)
    unknown = sz == (1 << (7 * m)) - 1
    return id_, n + m, (None if unknown else sz)


# top level: EBML header, then Segment (unknown size)
i = 0
id_, hl, sz = elem(0)
ebml_end = hl + sz
sid, shl, ssz = elem(ebml_end)
assert sid == SEG, hex(sid)
seg_data = ebml_end + shl
info_at = seg_data
iid, ihl, isz = elem(info_at)
assert iid == INFO
tracks_at = info_at + ihl + isz
tid, thl, tsz = elem(tracks_at)
assert tid == TRACKS
first_cluster = tracks_at + thl + tsz

# walk clusters: record (timecode, offset from segment data), and the latest block time
clusters, last = [], 0
i = first_cluster
cur_tc = None
while i < len(d):
    id_, hl, sz = elem(i)
    if id_ == CLUSTER:
        clusters.append([None, i])
        i += hl
        cur_tc = None
        continue
    body = i + hl
    if id_ == TC:
        cur_tc = int.from_bytes(d[body:body + sz], "big")
        clusters[-1][0] = cur_tc
    elif id_ == SBLOCK:
        _, tn = vint(body)
        rel = struct.unpack(">h", d[body + tn:body + tn + 2])[0]
        last = max(last, (cur_tc or 0) + rel)
    elif id_ == 0xA0:  # BlockGroup: Block (0xA1) plus optional BlockDuration (0x9B)
        j, bdur = body, 0
        while j < body + sz:
            cid, ch, csz = elem(j)
            cb = j + ch
            if cid == 0xA1:
                _, tn = vint(cb)
                rel = struct.unpack(">h", d[cb + tn:cb + tn + 2])[0]
                last = max(last, (cur_tc or 0) + rel)
            elif cid == 0x9B:
                bdur = int.from_bytes(d[cb:cb + csz], "big")
            j = cb + csz
        last = max(last, last + bdur) if bdur else last
    i = body + (sz or 0)
duration_ms = float(last + 34)

# build new Info with Duration (ms, default TimecodeScale 1,000,000 ns)
info_body = d[info_at + ihl:info_at + ihl + isz] + b"\x44\x89\x88" + struct.pack(">d", duration_ms)
new_info = b"\x15\x49\xA9\x66" + bytes([0x80 | len(info_body)]) + info_body
tracks = d[tracks_at:first_cluster]


def cues_for(shift):
    out = b""
    for tc, off in clusters:
        pos = off - seg_data + shift
        tp = b"\xF7\x81\x01" + b"\xF1\x84" + struct.pack(">I", pos)
        tp = b"\xB7" + bytes([0x80 | len(tp)]) + tp
        cp = b"\xB3\x84" + struct.pack(">I", tc) + tp
        out += b"\xBB" + bytes([0x80 | len(cp)]) + cp
    return b"\x1C\x53\xBB\x6B" + struct.pack(">I", 0x10000000 | len(out)) + out


# cluster positions shift by (new_info - old_info) + len(cues); cues length does not depend on shift
old_len = ihl + isz
shift0 = len(new_info) - old_len
cues_len = len(cues_for(0))
cues = cues_for(shift0 + cues_len)
res = d[:info_at] + new_info + tracks + cues + d[first_cluster:]
open(sys.argv[2], "wb").write(res)
print(f"clusters {len(clusters)}, duration {duration_ms / 1000:.2f}s, {len(d)} -> {len(res)} bytes")
