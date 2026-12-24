"""Joined ayahs in the app: played without a cut, shown together, highlight right, from any place of the list."""
import json, sys, os, subprocess, time
sys.path.insert(0,"/tmp"); from rec_common import *
sys.path.insert(0,"/home/claude/maqraati/scripts")
os.system("rm -rf /tmp/new_app/data; bash /tmp/mk.sh"); D="/tmp/new_app/data"; R="/home/claude/maqraati/data/"
if os.path.islink(D): os.unlink(D)
os.makedirs(D,exist_ok=True)
RECS=sys.argv[1:] or ["masarawi","yasser_haram","kurdi","ranjdar"]; FAKE={r:1 for r in RECS}      # one recording whose ayahs are fetched as pieces of the file, one that is played from the whole file
for f in os.listdir(R):
    if f[:-5] not in FAKE and not os.path.exists(f"{D}/{f}"): os.symlink(R+f,f"{D}/{f}")
U="http://127.0.0.1:8788/001.mp3"; import importlib.util
src=open("/home/claude/maqraati/scripts/relisten.py").read(); a=src.index("def mp3_index"); b=src.index("def slower") if src.index("def slower")>a else src.index("W_ = "); ns={}; exec("import numpy as np\n"+src[a:b],ns)
raw=open("/tmp/seek/www/001.mp3","rb").read(); offs,sr=ns["mp3_index"](raw); import numpy as np
def br(g):
    fd=1152/sr; k0=max(0,min(int(g[0]/fd),len(offs)-1)-6); k1=min(len(offs),int(np.ceil(g[1]/fd))+2); return [int(offs[k0]),int(offs[k1]) if k1<len(offs) else len(raw),round(k0*fd,4)]
DATA={}
for r in FAKE:
    J=json.load(open(f"/tmp/rl/new_{r}.json"))
    for s,e in J.items():
        for f in (e["fs"] if "fs" in e else [e]): f["u"]=U
        if e.get("b"): e["b"]=[br(g) if g and g[1]<2990 else None for g in e["segs"]]
    json.dump(J,open(f"{D}/{r}.json","w"),ensure_ascii=False); DATA[r]=J
ID={"usama":"usama_w2q","talib":"talib_w2q","yasser_saudi":"ys_saudi","yasser_haram":"ys_haram","yasser_juz":"ys_juz","bandar":"mq_217","husary":"ea_Husary_128kbps","husary_mjw":"ea_Husary_128kbps_Mujawwad","husary_mlm":"ea_Husary_Muallim_128kbps","minshawi":"ea_Minshawy_Murattal_128kbps","minshawi_mjw":"ea_Minshawy_Mujawwad_192kbps","basit":"ea_Abdul_Basit_Murattal_192kbps","basit_mjw":"ea_Abdul_Basit_Mujawwad_128kbps","banna":"ea_mahmoud_ali_al_banna_32kbps","naina":"ea_Ahmed_Neana_128kbps","tunaiji":"ea_khalefa_al_tunaiji_64kbps","afasy":"ea_Alafasy_128kbps","sudais":"ea_Abdurrahmaan_As-Sudais_192kbps","shuraim":"ea_Saood_ash-Shuraym_128kbps","maher":"ea_Maher_AlMuaiqly_64kbps","ghamdi":"ea_Ghamadi_40kbps","dosari":"ea_Yasser_Ad-Dussary_128kbps","shatri":"ea_Abu_Bakr_Ash-Shaatree_128kbps","hudhaifi":"ea_Hudhaify_128kbps","ayyub_mrt":"ea_Muhammad_Ayyoub_128kbps","mustafa":"ea_Mustafa_Ismail_48kbps"}
A=serve("/tmp/new_app",8801); Rs=subprocess.Popen([sys.executable,"/home/claude/maqraati/scripts/rangeserver.py","/tmp/seek/www","8788"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1.5)
def font(route): route.fulfill(status=200, path="/tmp/qcf/package/fonts-woff2/"+route.request.url.split("/")[-1], headers={"Content-Type":"font/woff2","Access-Control-Allow-Origin":"*"})
LOOK="""()=>{const P=T_('players').listen,A=T_('A'),x=P.P&&P.P.list[Math.min(P.P.i,P.P.list.length-1)],v=[...document.querySelectorAll('#t-listen [data-r=verse] .w')],h=v.find(q=>q.classList.contains('hw')),sg=P.seg,t0=sg&&sg.orig?0:0;
 return {x:x?[x.s,x.a,x.z||0]:null,on:!!(P.P&&P.P.on),i:P.P?P.P.i:-1,n:P.P?P.P.list.length:0,p:+T_('pos')(A).toFixed(3),pa:A.paused||A.seeking?1:0,st:sg?sg.st:0,en:sg?sg.en:0,cur:P.hl?P.hl.cur:-1,g:h?+h.dataset.g||0:-1,hi:h?v.filter(q=>q.dataset.g===h.dataset.g).indexOf(h):-1,c1:document.querySelector('#t-listen [data-r=c1]').innerText.replace(/\\s+/g,' '),info:document.querySelector('#t-listen [data-r=pinfo]').textContent,jn:document.querySelector('#t-listen [data-r=jnt]').innerText,src:(A.getAttribute('src')||'').slice(0,30),pr:document.querySelector('#t-listen [data-r=prog] i').style.width}}"""
PLAY="([s,a,b,o])=>{const S=T_('C').listen;Object.assign(S,{surah:s,from:a,to:b,repAll:1,repAyah:1,pause:0,mode:'surah',next:false,speed:2,cumul:false,page:false},o||{});T_('players').listen.render();document.querySelector('#t-listen [data-r=go]').click()}"
REC="r=>{const s=document.querySelector('#t-listen [data-r=rec]');s.value=r;s.onchange({target:s})}"
def off(s): return sum(n for n in NA[:s-1])
NA=[len(x) for x in json.load(open("/tmp/rl/words.json"))]
def run(pg,ms=60000,stop=True):
    L=[]; t0=time.time()
    while time.time()-t0<ms/1000:
        o=pg.evaluate(LOOK); L.append(o)
        if L and not o["on"] and len(L)>5: break
        pg.wait_for_timeout(35)
    return L
def seq(L):
    out=[]
    for o in L:
        if o["x"] and (not out or out[-1]!=o["x"]): out.append(o["x"])
    return out
def right(L,J):
    """share of the looks in which the lit word is the one that the times say"""
    n=ok=0; bad=[]
    for o in L:
        if not o["on"] or o["pa"] or not o["x"]: continue
        s,a,z=o["x"]; e=J[str(s)]; z=z or a; W=[]; ev=[]; back=False
        jn=next((q for q in e.get("jn",[]) if q[0]==a and q[1]==z),None)
        for q in range(a,z+1):
            k=len(W); W+=[(q,i) for i in range(len(e["w"][q-1]))]; r=(e.get("r") or [None]*999)[q-1]; ev+=[[t,i+k if i>=0 else i] for t,i in (r or [[t,i] for i,t in enumerate(e["w"][q-1])])]
        if jn and len(jn)>2: ev=jn[2]
        base=e["segs"][a-1][0]-o["st"] if o["src"].startswith("blob") else 0
        t=o["p"]+base+.06; k=max([i for i,v in enumerate(ev) if v[0]<=t],default=0); w=ev[k][1]; n+=1
        good=o["cur"]==w or (o["cur"]>=0 and w>=0 and abs(o["cur"]-w)<=1); g=off(s)+W[w][0] if w>=0 else -1
        if z>a and good and o["g"]>0 and o["g"]!=g and abs(o["cur"]-w)==0: good=False
        ok+=good
        if not good and len(bad)<3: bad.append((o["x"],o["p"],o["cur"],w,o["g"],g))
    return f"{ok}/{n}",bad
try:
  import random
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=ARGS); random.seed(5)
    c,pg=ctx(b,8801,"ar"); c.route("**/cdn.jsdelivr.net/npm/quran-qcf4**",font); pg.goto("http://127.0.0.1:8801/index.html"); pg.wait_for_function("window.T_&&T_('Q&&Q.t')",timeout=20000); pg.wait_for_timeout(500)
    for r in FAKE:
        J=DATA[r]; pg.evaluate(REC,ID.get(r,r)); P=[(int(s),g) for s,e in J.items() if s.isdigit() for g in e.get("jn",[]) if e["segs"][g[1]-1][1]<2900]
        back=[x for x in P if len(x[1])>2]; big=sorted(P,key=lambda x:x[1][0]-x[1][1])[:2]; T=random.sample([x for x in P if len(x[1])==2],min(3,len([x for x in P if len(x[1])==2])))+random.sample(back,min(2,len(back)))+big
        for S,g in T:
            a0,z0=max(1,g[0]-1),min(NA[S-1],g[1]+1); e=J[str(S)]
            if e["segs"][z0-1] is None or e["segs"][z0-1][1]>2950 or e["segs"][a0-1] is None: continue
            pg.evaluate(PLAY,[S,a0,z0,{"speed":3 if e["segs"][z0-1][1]-e["segs"][a0-1][0]>40 else 2}]); pg.wait_for_timeout(400); L=run(pg,90000); q=[o for o in L if o["x"]==[S,g[0],g[1]] and o["on"]]
            print(r,f"{S}:{a0}-{z0}","piece",g[:2],"goes back" if len(g)>2 else "","| order",seq(L),"lit right",*right(L,J),"| played",round(max(o["p"]-o["st"] for o in q),1) if q else None,"of",round(e["segs"][g[1]-1][1]-e["segs"][g[0]-1][0],1),"paused looks",sum(o["pa"] for o in q[2:-2]),q[len(q)//2]["c1"] if q else "",q[len(q)//2]["jn"] if q else ""); pg.evaluate("()=>T_('players').listen.stop(true)")
        # ordinary ayahs with repeats
        R2=[(int(s),i+1) for s,e in J.items() if s.isdigit() and e.get("r") for i,x in enumerate(e["r"]) if x and e["segs"][i] and e["segs"][i][1]<2900 and e["segs"][i][1]-e["segs"][i][0]<45 and not any(g[0]<=i+1<=g[1] for g in e.get("jn",[]))]
        for S,a in random.sample(R2,min(3,len(R2))): pg.evaluate(PLAY,[S,a,a,None]); pg.wait_for_timeout(300); L=run(pg,60000); print(r,f"{S}:{a}","repeats",len(J[str(S)]["r"][a-1]),"events for",len(J[str(S)]["w"][a-1]),"words; lit right",*right(L,J)); pg.evaluate("()=>T_('players').listen.stop(true)")
    # the picture of a long piece
    S,g=max(((int(s),g) for s,e in DATA[RECS[0]].items() if s.isdigit() for g in e.get("jn",[]) if e["segs"][g[1]-1][1]<2900),key=lambda x:x[1][1]-x[1][0]); pg.evaluate(REC,ID.get(RECS[0],RECS[0])); pg.evaluate(PLAY,[S,g[0],g[1],{"speed":1}]); pg.wait_for_timeout(2500); pg.screenshot(path="/tmp/jn_real.png"); print("   errors",pg.errs); c.close(); b.close()
finally: A.kill(); Rs.kill()
