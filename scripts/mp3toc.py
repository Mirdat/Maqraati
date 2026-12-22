"""Xing table of contents of a VBR MP3 -> where Chrome really lands (see toc.py)"""
import numpy as np
BR1 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]; SRS = [44100, 48000, 32000]

def toc_offsets(d):
    pos = 0
    if d[:3] == b"ID3": pos = 10 + ((d[6] & 127) << 21 | (d[7] & 127) << 14 | (d[8] & 127) << 7 | (d[9] & 127)) + (10 if d[5] & 16 else 0)
    def hdr(p):
        if p + 4 > len(d): return None
        h = int.from_bytes(d[p:p + 4], "big")
        if (h >> 21) & 0x7FF != 0x7FF or (h >> 19) & 3 != 3 or (h >> 17) & 3 != 1: return None
        bi, si = (h >> 12) & 15, (h >> 10) & 3
        if bi in (0, 15) or si == 3: return None
        return 144 * BR1[bi] * 1000 // SRS[si] + ((h >> 9) & 1), SRS[si]
    offs = []; sr = 44100
    while pos < len(d):
        r = hdr(pos)
        if r and (pos + r[0] >= len(d) or hdr(pos + r[0])): offs.append(pos); sr = r[1]; pos += r[0]
        else: pos += 1
        if len(offs) == 2 and b"Xing" not in d[offs[0]:offs[0] + 200]: return None, "no Xing TOC (CBR or none)"
    x = offs[0]; k = d[x:x + 200]; i = k.find(b"Xing")
    flags = int.from_bytes(k[i + 4:i + 8], "big"); p = i + 8; nfr = nby = toc = None
    if flags & 1: nfr = int.from_bytes(k[p:p + 4], "big"); p += 4
    if flags & 2: nby = int.from_bytes(k[p:p + 4], "big"); p += 4
    if flags & 4: toc = list(k[p:p + 100])
    if not toc or not nfr: return None, "Xing without TOC"
    base = offs[1]; size = nby or (len(d) - base); dur = nfr * 1152 / sr; audio = offs[1:]
    e = [round(int(np.searchsorted(audio, toc[j] * size // 256 + base)) * 1152 / sr - j * dur / 100, 3) for j in range(100)]
    e = [e[0]] + [round(x - 0.04, 3) for x in e[1:]]   # measured in Chrome: it lands ~40 ms before this model's frame
    return (e, round(dur / 100, 5)), "TOC"

