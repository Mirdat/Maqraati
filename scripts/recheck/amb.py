"""How clear is the difference between a stop and no stop at the borders of the ayahs?"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
def table(rec, show=True):
    D=data(rec); F=files(D); R=[]; load_rule(rec); RU=RULES[rec]
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz"): continue
        h=Heard(rec,k,ay); O=occs(h); M=stops(h,O)
        for i in range(1,len(O)):
            gap,dd,q,hard,s,edge,nxt=M[i]
            if edge and nxt and h.W[O[i-1].w][1]: R.append((h.W[O[i-1].w][0],h.W[O[i-1].w][1],round(gap,2),dd,bool(hard),s,[x[0] for x in q],stopped(h,O[i-1],O[i],q)))
    R.sort(key=lambda r:r[3]); x=np.array([r[3] for r in R]); 
    print(rec,"borders",len(R),"joined",sum(1 for r in R if not r[5]),"| dB",np.histogram(x,bins=[-99,2,4,5,6,7,8,9,10,11,12,14,16,99])[0].tolist(),"(up to 2,4,5,6,7,8,9,10,11,12,14,16,…)")
    z=np.array([r[7] for r in R]); print("   score",np.histogram(z,bins=[-99,-3,-2,-1,-.5,0,.5,1,2,3,99])[0].tolist(),"(-3,-2,-1,-.5,0,.5,1,2,3)")
    if show: print("   unsure:"," ".join(f"{s}:{a}({g},{d:.0f}dB,{z:.1f})" for s,a,g,d,hd,st,q,z in sorted(R,key=lambda r:r[7]) if -.5<=z<=.5)[:1500])
    return R
if __name__=="__main__":
    for r in sys.argv[1:]: table(r)
