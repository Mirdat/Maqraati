"""Where does Chrome really start playing after it is told to seek in an MP3?
For each file: decode it with ffmpeg (the timeline the ayah timings use), play it in Chromium from a local server
(with byte ranges), seek to many times T, record what comes out, find that sound in the decoded audio, and print
the real position minus T. Next to it, what a model of FFmpeg's fast MP3 seek (Xing table of contents, used by
Chrome for VBR files) predicts.   python3 scripts/seekcheck.py <rec> <surahs> [targets per file]"""
import json, os, subprocess, sys, tempfile, time, urllib.request, threading
import numpy as np
from playwright.sync_api import sync_playwright

rec, surahs = sys.argv[1], [int(x) for x in sys.argv[2].split(",")]
NT = int(sys.argv[3]) if len(sys.argv) > 3 else 24
R = 8000
WORK = tempfile.mkdtemp(); PORT = 8799
subprocess.Popen([sys.executable, "scripts/rangeserver.py", WORK, str(PORT)])
time.sleep(1)

BR1 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]; SRS = [44100, 48000, 32000]
def frames(d):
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
    return offs, sr

def model(d, offs, sr):
    """FFmpeg mp3dec with AVFMT_FLAG_FAST_SEEK (Chrome): VBR + Xing TOC -> jump to TOC entry i <= T; the timeline
    restarts at i * duration / 100, the sound at the first frame after the entry's byte offset."""
    if not offs: return None, "MPEG-2"
    x = offs[0]; k = d[x:x + 200]; i = k.find(b"Xing")
    if i < 0: return None, "no Xing (CBR Info or none)"
    flags = int.from_bytes(k[i + 4:i + 8], "big"); p = i + 8; nfr = nby = None; toc = None
    if flags & 1: nfr = int.from_bytes(k[p:p + 4], "big"); p += 4
    if flags & 2: nby = int.from_bytes(k[p:p + 4], "big"); p += 4
    if flags & 4: toc = list(k[p:p + 100])
    if not toc or not nfr: return None, "Xing without TOC"
    flen = offs[1] - offs[0]; base = x + flen; size = nby or (len(d) - base)
    dur = nfr * 1152 / sr; audio = offs[1:]
    e = []
    for j in range(100):
        pos = toc[j] * size // 256 + base
        n = int(np.searchsorted(audio, pos))   # first frame at or after the byte offset
        e.append(n * 1152 / sr - j * dur / 100)
    return (e, dur), "TOC"

def decode(path):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(R), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)

PAGE = """<html><body><audio id=a preload=auto></audio><script>
const A=null,active=null;
/*APP*/
window.measureB = async (url, b0, b1, st, secs) => {
  const r = await fetch(url, {headers: {Range: `bytes=${b0}-${b1 - 1}`}}); let b = await r.blob(); const status = r.status;
  if (status === 200) b = b.slice(b0, b1);
  const u = URL.createObjectURL(new Blob([b], {type: "audio/mpeg"})); const out = await measure(u, st, secs); out.status = status; out.size = b.size; return out; };
window.measureR = async (src, R, secs, seg) => { const a = await ready(); a.pause(); let n = 0; const ld = () => n++; a.addEventListener('loadstart', ld);
  await loadAt(a, src, R, Object.assign(seg, {u: src})); for (let i = 0; i < 400 && (a.readyState < 3 || a.seeking); i++) await new Promise(r => setTimeout(r, 25));
  const r = await record(a, secs, () => a.currentTime + (a._o || 0)); a.removeEventListener('loadstart', ld); r.t = R; r.reopened = n; return r; };
window.ready = async () => { const a = document.getElementById('a');
  if (!window.ctx) { window.ctx = new AudioContext(); const s = ctx.createMediaElementSource(a); window.sp = ctx.createScriptProcessor(1024, 1, 1); s.connect(sp); sp.connect(ctx.destination); } return a; };
window.record = async (a, secs, at) => { const out = [], ct = []; await ctx.resume(); await a.play();
  for (let i = 0; i < 800 && a._hold; i++) await new Promise(r => setTimeout(r, 25));
  sp.onaudioprocess = ev => { out.push(Array.from(ev.inputBuffer.getChannelData(0))); ct.push(at()); };
  await new Promise(r => setTimeout(r, secs * 1000)); a.pause(); sp.onaudioprocess = null; return {sr: ctx.sampleRate, blocks: out, ct}; };
window.measure = async (src, T, secs) => {
  const a = document.getElementById('a');
  if (!window.ctx) { window.ctx = new AudioContext(); const s = ctx.createMediaElementSource(a); window.sp = ctx.createScriptProcessor(1024, 1, 1); s.connect(sp); sp.connect(ctx.destination); }
  if (a.getAttribute('src') !== src) { a.src = src; await new Promise(r => a.addEventListener('loadedmetadata', r, {once: true})); }
  a.pause(); a.currentTime = T; await new Promise(r => a.addEventListener('seeked', r, {once: true}));
  const out = []; const ct = [];
  sp.onaudioprocess = ev => { const b = ev.inputBuffer.getChannelData(0); out.push(Array.from(b)); ct.push(a.currentTime); };
  await ctx.resume(); await a.play();
  await new Promise(r => setTimeout(r, secs * 1000));
  a.pause(); sp.onaudioprocess = null;
  return {sr: ctx.sampleRate, blocks: out, ct};
};
</script></body></html>"""
import re as _re
_h = open("index.html", encoding="utf-8").read(); _a = _h.index("function tocSeek("); _b = _h.index("\n", _h.index("async function loadAt("))   # the app's own seek code
open(os.path.join(WORK, "p.html"), "w").write(PAGE.replace("/*APP*/", _h[_a:_b]))

with sync_playwright() as pw:
    b = pw.chromium.launch(channel=os.environ.get("CH") or None, args=["--autoplay-policy=no-user-gesture-required"]); pg = b.new_page()
    pg.goto(f"http://localhost:{PORT}/p.html")
    todo = []
    for s in surahs:   # a mushaf with one file per juz ("fs"): every file of the surah, with the ayahs it holds
        e0 = json.load(open(f"data/{rec}.json"))[str(s)]
        if "fs" not in e0: todo.append((s, e0)); continue
        for k, F in enumerate(e0["fs"]): todo.append((s, dict(F, segs=[g for g, f_ in zip(e0["segs"], e0["f"]) if f_ == k and g], plain=True)))
    for no, (s, ent) in enumerate(todo):
        u = ent["u"]
        d = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=600).read()
        ext = ".m4a" if d[4:8] == b"ftyp" else ".mp3"; name = f"f{s}_{no}{ext}"; open(os.path.join(WORK, name), "wb").write(d)
        ref = decode(os.path.join(WORK, name)); dur = len(ref) / R
        m, why = (None, "m4a") if ext == ".m4a" else model(d, *frames(d))
        print(f"\n== {rec} surah {s} ({ext}, {dur:.1f}s): model {why}", flush=True)
        errs = []
        VER = os.environ.get("VERIFY") == "1" and (ent.get("toc") or ent.get("k"))
        VB = os.environ.get("VERIFY") == "2" and ent.get("b")
        if VB:   # the app's byte-range way: each ayah fetched from the real server (CORS, redirects) and played alone
            idx = np.linspace(0, len(ent["segs"]) - 1, min(NT, len(ent["segs"]))).astype(int); print("  verifying byte-range ayahs from", ent["u"], flush=True)
            for a in idx:
                b0, b1, t0 = ent["b"][a]; st = ent["segs"][a][0]
                r = pg.evaluate("([u,b0,b1,st])=>measureB(u,b0,b1,st,3.2)", [ent["u"], b0, b1, max(0, st - t0)])
                sr = r["sr"]; blocks = r["blocks"]; ct = r["ct"]
                if len(blocks) < 60: print(f"  ayah {a + 1}: recorded too little (HTTP {r.get('status')})", flush=True); continue
                k0 = 20; snip = np.concatenate([np.array(x, np.float32) for x in blocks[k0:k0 + 120]])
                hop = sr // 100; env = lambda x, h: np.log(np.maximum(1e-6, np.sqrt(np.mean(x[: len(x) // h * h].reshape(-1, h) ** 2, 1))))
                se = env(snip, hop); c_at = t0 + ct[k0]
                lo = max(0, int((c_at - 20) * R)); hi = min(len(ref), int((c_at + 20) * R) + len(snip)); we = env(ref[lo:hi], R // 100)
                if len(we) <= len(se): continue
                a_ = (se - se.mean()) / (se.std() + 1e-9); L = len(a_)
                cc = np.array([np.dot(a_, (we[k:k + L] - we[k:k + L].mean()) / (we[k:k + L].std() + 1e-9)) / L for k in range(len(we) - L)])
                j = int(np.argmax(cc)); real = lo / R + j / 100
                print(f"  ayah {a + 1}: HTTP {r.get('status')}, {r.get('size')} bytes; real - expected {real - c_at:+.3f}s (match {cc[j]:.2f})", flush=True)
            continue
        if VER:   # seek the way the app does, to ayah starts, and check the sound lands where the app thinks
            st = [g[0] for g in ent["segs"] if g]; pick = np.linspace(0, len(st) - 1, min(NT, len(st))).astype(int)
            targets = [st[k] for k in pick]; targets = targets + targets[::-1][1:] + [st[k] for k in np.random.default_rng(1).integers(0, len(st), NT)]; print("  verifying the app's seek (tocSeek) at ayah starts", flush=True)
        elif ent.get("plain"): targets = [ent["segs"][k][0] for k in np.linspace(0, len(ent["segs"]) - 1, min(NT, len(ent["segs"]))).astype(int)]
        else: targets = [round(float(T), 2) for T in np.linspace(5, dur - 8, NT)]
        for T in targets:
            if VER: r = pg.evaluate("([s,T,g])=>measureR(s,T,3.2,g)", [f"http://localhost:{PORT}/{name}", T, {"u": name, "toc": ent.get("toc"), "td": ent.get("td", 0), "k": ent.get("k", 0)}])
            else: r = pg.evaluate("([s,T])=>measure(s,T,3.2)", [f"http://localhost:{PORT}/{name}", T])
            sr = r["sr"]; blocks = r["blocks"]; ct = r["ct"]
            if len(blocks) < 40: print(f"  T {T}: recorded too little ({len(blocks)} blocks)", flush=True); continue
            k0 = 20; snip = np.concatenate([np.array(x, np.float32) for x in blocks[k0:k0 + 120]])   # ~2.5 s, from ~0.4 s in
            hop = sr // 100; env = lambda x, h: np.log(np.maximum(1e-6, np.sqrt(np.mean(x[: len(x) // h * h].reshape(-1, h) ** 2, 1))))
            se = env(snip, hop)
            if np.mean(np.exp(se)) < 1e-4: print(f"  T {T}: silence", flush=True); continue
            c_at = ct[k0]                                     # element time when that block was handed to us
            lo = max(0, int((c_at - 30) * R)); hi = min(len(ref), int((c_at + 30) * R) + len(snip))
            we = env(ref[lo:hi], R // 100)
            if len(we) <= len(se): continue
            a = (se - se.mean()) / (se.std() + 1e-9); L = len(a)
            cc = np.array([np.dot(a, (we[k:k + L] - we[k:k + L].mean()) / (we[k:k + L].std() + 1e-9)) / L for k in range(len(we) - L)])
            j = int(np.argmax(cc)); real = lo / R + j / 100
            second = np.max(np.concatenate([cc[:max(0, j - 30)], cc[j + 30:]])) if len(cc) > 61 else 0
            off = real - c_at
            pred = None
            if m and not VER:
                e, D = m; i = min(99, int(T / (D / 100))); pred = e[i]
            if VER and r.get("reopened"): print("   (file opened again)", flush=True)
            errs.append(off)
            print(f"  T {T:8.2f}: real - element time {off:+.3f}s (match {cc[j]:.2f}, next best {second:.2f})" + (f"; model {pred:+.3f}s" if pred is not None else ""), flush=True)
        if errs: print(f"  -> offsets: median {np.median(errs):+.3f}, min {min(errs):+.3f}, max {max(errs):+.3f}", flush=True)
    b.close()
