"""Stretches with a voice in which the listener wrote nothing: to be heard once more by themselves."""
import sys;sys.path.insert(0,"/tmp/rl")
from st import *
def level(dv, win=300, step=25, q=80):
    n = len(dv); g = np.arange(0, n, step); return np.interp(np.arange(n), g, [np.percentile(dv[max(0, t - win):t + win], q) for t in g])
def gaps(h, least=1.7, voiced=.9):
    t = h.rt; lv = level(h.dv); out = []
    for a, b in zip(t, t[1:]):
        if b - a < least: continue
        if any(x - .3 <= a and b <= y + .6 or x < (a + b) / 2 < y for _, _, x, y in h.names): continue
        i0, i1 = int((a + .25) * 50), int((b - .1) * 50); v = int((h.dv[i0:i1] >= lv[i0:i1] - 14).sum()) * .02
        if v >= voiced: out.append([round(float(a) + .06, 2), round(float(b) + .12, 2)])
    return out
if __name__ == "__main__":
    R = {}
    for rec in sys.argv[1:]:
        D = data(rec); F = files(D); n = 0; tot = 0; R[rec] = {}
        for k, (u, d, ay) in enumerate(F):
            if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz"): print("no", rec, k); continue
            g = gaps(Heard(rec, k, ay)); 
            if g: R[rec][str(k)] = g; n += len(g); tot += sum(b - a for a, b in g)
        print(rec, "stretches", n, round(tot / 60), "min")
    json.dump(R, open(os.environ.get("OUT") or "/tmp/rl/ask.json", "w"))
