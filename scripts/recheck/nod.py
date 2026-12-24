import sys;sys.path.insert(0,"/tmp/rl")
import rl, json
rec=sys.argv[1]; D0=json.load(open(rl.R0+f"data/{rec}.json"))
def nodata(r):
    D=json.loads(json.dumps(D0))
    for e in D.values():
        n=len(e["segs"]); e["segs"]=[None]*n; e["w"]=[None]*n; e["b"]=[None]*n; e.pop("r",None)
    return D
rl.data=nodata
import build as bld, make as mke
from make import *
bld.data=mke.data=nodata
if __name__=="__main__":
    only=[int(v) for v in sys.argv[2].split(",")]
    D,N,F,HH,OFF,LOG=bld.build(rec,only)
    for k,v in HH.items():
        if len(v)<3: continue
        h,(O,PH,U),Y,snd,_=v; s=F[k][2][0][0]; print(s,"names",h.names,"cuts",[round(float(c),2) for c in h.cut if c<14]); 
        for y in Y[:2]: print("  ",y["A"][:3],y["on"],y["te0"],y["t0"],y["te"])
        print("   dips",[tuple(round(float(q),2) for q in x) for x in dips(snd,0,h.names[0][1]+.5 if h.names else 10,5.0)]); print("   occ",[(h.W[o.w],round(o.t,2),round(o.te,2),o.good,o.n) for o in O[:7]]); t,kk,p=h.raw["a"]; print("   a",[(V[kk[i]],round(float(t[i]),1)) for i in range(len(t)) if t[i]<9]); print("   old",D0[str(s)]["segs"][:2])
