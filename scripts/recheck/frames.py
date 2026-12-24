import sys,glob,os,json,numpy as np
for d in sorted(glob.glob("/tmp/rl/lab2/*")):
    L=[]
    for f in glob.glob(d+"/[0-9]*.npz"):
        m=json.loads(str(np.load(f)["meta"]))
        if m["nf"]<=0 or not m["sr"]: continue
        t=m["nf"]*1152/m["sr"]; 
        if abs(t-m["dur"])>.35: L.append((os.path.basename(f)[:-4],m["ay"][0],round(m["dur"],2),round(t,2),m["sr"],{r:round(m["nf"]*1152/r,2) for r in (44100,48000,32000,22050,24000)}))
    if L: print(os.path.basename(d),len(L),L[:5])
