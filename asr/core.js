/* Maqra'ati — listens to a recitation of a known ayah: where each word is read (also when the reader goes back and repeats),
   and which letters and vowels do not sound like the text. Shared by the worker in the browser and by the tests in Node.
   The model writes sounds, not spelling (asr/ph.js: the text as sounds). Everything here works on its probabilities: how much better
   would the same recitation fit if this letter were another one, or this vowel? Only where another reading fits clearly better is a word marked. */
(function(root){"use strict";
const PH=root.PH||(typeof require!=="undefined"?require("./ph.js"):null);
const FPS=25,OUT=44;
/* ---------- sound -> log-mel features (the recipe of the model's own front-end, without evening out) ---------- */
const COS=new Float64Array(256),SIN=new Float64Array(256),REV=new Uint16Array(512),WIN=new Float64Array(512);
for(let i=0;i<256;i++){COS[i]=Math.cos(2*Math.PI*i/512);SIN[i]=-Math.sin(2*Math.PI*i/512)}
for(let i=0;i<512;i++){let r=0;for(let b=0;b<9;b++)if(i&(1<<b))r|=1<<(8-b);REV[i]=r}
for(let i=0;i<400;i++)WIN[56+i]=.5-.5*Math.cos(2*Math.PI*i/399);
function fft(re,im){for(let i=0;i<512;i++){const j=REV[i];if(j>i){let t=re[i];re[i]=re[j];re[j]=t;t=im[i];im[i]=im[j];im[j]=t}}
  for(let len=2;len<=512;len<<=1){const h=len>>1,st=512/len;for(let i=0;i<512;i+=len)for(let k=0,w=0;k<h;k++,w+=st){
    const a=i+k,b=a+h,xr=re[b]*COS[w]-im[b]*SIN[w],xi=re[b]*SIN[w]+im[b]*COS[w];re[b]=re[a]-xr;im[b]=im[a]-xi;re[a]+=xr;im[a]+=xi}}}
function mel(x,fb){const T=Math.floor(x.length/160),M=new Float32Array(80*T),re=new Float64Array(512),im=new Float64Array(512),P=new Float64Array(257);
  const lo=[],hi=[];for(let m=0;m<80;m++){let a=257,b=0;for(let k=0;k<257;k++)if(fb[m*257+k]){a=Math.min(a,k);b=k+1}lo.push(a);hi.push(b)}
  for(let t=0;t<T;t++){const o=t*160-256;for(let i=0;i<512;i++){const j=o+i;re[i]=j<0||j>=x.length||!WIN[i]?0:(x[j]-(j?.97*x[j-1]:0))*WIN[i];im[i]=0}
    fft(re,im);for(let k=0;k<257;k++)P[k]=re[k]*re[k]+im[k]*im[k];
    for(let m=0;m<80;m++){let s=0;for(let k=lo[m];k<hi[m];k++)s+=P[k]*fb[m*257+k];M[m*T+t]=Math.log(s+5.960464477539063e-8)}}
  return{M,T}}
/* loudness per output frame (40 ms) */
function energy(x){const n=Math.floor(x.length/640),e=new Float32Array(n);for(let f=0;f<n;f++){let s=0;for(let i=f*640;i<(f+1)*640;i++)s+=x[i]*x[i];e[f]=Math.sqrt(s/640)}return e}
/* ---------- the model's 44 signs -> silence (0) and 36 sounds ---------- */
const CON=PH.CON,SHORT="َُِ",LONG="اۥۦ",SY=[...CON,...SHORT,...LONG,"ں","۾"],ID={};SY.forEach((c,i)=>ID[c]=i+1);const K=SY.length+1,LOF={"َ":"ا","ُ":"ۥ","ِ":"ۦ"};
const VOC=["","",..."ءبتثجحخدذرزسشصضطظعغفقكلمنهوي","ا","ۦ","ۥ","َ","ُ","ِ","۪","ـ","ٲ","ڇ","ں","۾","ۜ","ؙ"],MAP=VOC.map(c=>c&&ID[c]||0);
/* log-probabilities of the model -> probabilities per sound, each frame divided by its best: the best path has the weight 1 */
function probs(lp,T){const P=new Float32Array(T*K);for(let t=0;t<T;t++){const o=t*K;for(let k=0;k<OUT;k++)P[o+MAP[k]]+=Math.exp(lp[t*OUT+k]);let m=0;for(let k=0;k<K;k++)if(P[o+k]>m)m=P[o+k];for(let k=0;k<K;k++)P[o+k]=P[o+k]/m+1e-7}return P}
const heard=(P,a,b)=>{let o="",pr=0;for(let t=a;t<b;t++){let k=0;for(let j=1;j<K;j++)if(P[t*K+j]>P[t*K+k])k=j;if(k!==pr&&k)o+=SY[k-1];pr=k}return o};
/* ---------- the words as units: {s: sounds that are as good, l: 0 once, 1 at least twice (shadda), 2 any number, o: may be missing, x: the sign, j: its letter in the word} ---------- */
const unit=u=>({s:[ID[u[0]],...[...u[2]].map(c=>ID[c]).filter(Boolean)],l:u[1],o:u[3],x:u[0],j:u[4],b:u[5]});
const eq=(a,b)=>a.x===b.x&&a.l===b.l&&a.o===b.o;
/* for finding the place: all the forms of a word in one, what a start adds and a stop leaves out may be there or not */
function broad(A,k){const g=A.word(k,false,false).map(unit),s=A.word(k,false,true).map(unit),b=A.word(k,true,false).map(unit);let i=0;while(i<g.length&&i<s.length&&eq(g[i],s[i]))i++;
  const o=g.slice(0,i).map(u=>({...u})),r=g.slice(i),q=s.slice(i);
  if(r.length||q.length){if(r[0]&&q[0]&&"ته".includes(r[0].x)&&q[0].x==="ه"){o.push({...r[0],s:[ID["ت"],ID["ه"]]});r.shift();q.shift()}
    r.forEach((u,n)=>{const z=q[n];o.push({...u,o:1,s:z&&!u.s.includes(z.s[0])?[...u.s,z.s[0]]:u.s,l:z&&z.l>u.l?z.l:u.l})});q.slice(r.length).forEach(u=>o.push({...u,o:1}))}
  const add=b.length-g.length;if(add>0&&add<3&&b.slice(add).every((u,n)=>g[n]&&u.x===g[n].x))o.unshift(...b.slice(0,add).map(u=>({...u,o:1})));
  if(!o.some(u=>!u.o))o.forEach(u=>u.o=0);return o}
/* ---------- best path of the sound through the ayah ---------- */
const DEF={REP:9,REP1:14,SKIP:7,SKIPC:.9,FILL:.9,FILLIN:3,OPT:.4,WRONG:5};
function align(P,T,W,opt){const O=Object.assign({},DEF,opt||{}),nw=W.length,NI=-1e9,E1=nw+1,L=new Float32Array(T*K);for(let i=0;i<L.length;i++)L[i]=Math.max(-O.WRONG,Math.log(P[i]));      /* a wrong letter costs only so much: the word is still that word */
  const C=[],own=[],first=[],lastc=[];W.forEach((w,i)=>{first.push(C.length);w.forEach(u=>{C.push(u);own.push(i)});lastc.push(C.length-1)});const S=C.length;
  const X=C.map(u=>{const o=new Float32Array(T);for(let t=0;t<T;t++){if(u.s.length===1)o[t]=L[t*K+u.s[0]];else{let p=0;for(const k of u.s)p+=P[t*K+k];o[t]=Math.max(-O.WRONG,Math.min(0,Math.log(p)))}}return o});
  const clash=(i,j)=>C[i].s.some(k=>C[j].s.includes(k));
  /* before a sound: the sounds of its word it may follow (what lies between may be missing), and whether it can open the word; a word may end where the rest may be missing */
  const pre=C.map((u,i)=>{const w=own[i],l=[];let j=i-1,c=0;for(;j>=first[w];j--){l.push([j,c,clash(j,i)]);if(!C[j].o)break;c+=O.OPT}return{l,open:j<first[w]?c:-1}});
  const ends=W.map((w,k)=>{const l=[];let c=0;for(let j=lastc[k];j>=first[k];j--){l.push([j,c]);if(!C[j].o)break;c+=O.OPT}return l});
  let c0=new Float64Array(S).fill(NI),g0=new Float64Array(S).fill(NI),e0=new Float64Array(E1).fill(NI),f0=new Float64Array(E1).fill(NI),c1=new Float64Array(S),g1=new Float64Array(S),e1=new Float64Array(E1),f1=new Float64Array(E1);
  const bc=new Uint8Array(T*S),bg=new Uint8Array(T*S),be=new Uint8Array(T*E1),bf=new Uint8Array(T*E1),bj=new Int16Array(T*E1).fill(-1);
  const skip=W.map(w=>O.SKIP+O.SKIPC*w.filter(u=>!u.o).length),big=W.map(w=>w.filter(u=>!u.o).length>5),src=new Float64Array(E1),z=new Float64Array(E1),zp=new Uint8Array(E1);
  const relax=(e,t)=>{src.set(e);const at=t*E1;      /* jumps between word edges: a word left out (forward), or going back to repeat */
    for(let w=1;w<=nw;w++)if(e[w-1]-skip[w-1]>e[w]){e[w]=e[w-1]-skip[w-1];bj[at+w]=bj[at+w-1]>=0?bj[at+w-1]:w-1}
    let m=NI,mi=-1;for(let w=nw;w>=0;w--){if(mi>=0){const r=m-(mi-w===1?O.REP1-(big[w]?5:0):O.REP);if(r>e[w]){e[w]=r;bj[at+w]=mi}}if(src[w]>m){m=src[w];mi=w}}};
  /* back pointers: c 0 itself, 1 the silence after itself, 2 word edge, 3 other sound, 4+2n the n-th sound before, 5+2n the silence after that; e 0 itself, 1 other sound, 2+2n end n, 3+2n the silence after it */
  for(let t=0;t<T;t++){const b=L[t*K],fl=Math.max(-O.FILL,b-.02);
    if(t===0){e1.fill(NI);f1.fill(NI);c1.fill(NI);g1.fill(NI);e1[0]=b;f1[0]=fl-O.FILLIN;be[0]=99;bf[0]=99;for(let i=first[0];i<=lastc[0];i++)if(pre[i].open>=0){c1[i]=X[i][0]-pre[i].open;bc[i]=99}relax(e1,0)}
    else{const r=t*S,q=t*E1;
      for(let w=0;w<=nw;w++){let v=NI,p=0;if(w)for(let n=0;n<ends[w-1].length;n++){const[j,c]=ends[w-1][n];if(c0[j]-c>v){v=c0[j]-c;p=2+2*n}if(g0[j]-c>v){v=g0[j]-c;p=3+2*n}}z[w]=v;zp[w]=p}
      for(let i=0;i<S;i++){let v=c0[i],p=0;if(g0[i]>v){v=g0[i];p=1}const R=pre[i];
        for(let n=0;n<R.l.length;n++){const[j,c,x]=R.l[n];if(!x&&c0[j]-c>v){v=c0[j]-c;p=4+2*n}if(g0[j]-c>v){v=g0[j]-c;p=5+2*n}}
        if(R.open>=0){const w=own[i];if(e0[w]-R.open>v){v=e0[w]-R.open;p=2}if(f0[w]-R.open>v){v=f0[w]-R.open;p=3}if(w&&z[w]-R.open>v){const pj=ends[w-1][(zp[w]-2)>>1][0];if(zp[w]&1||!clash(pj,i)){v=z[w]-R.open;p=100+zp[w]}}}
        c1[i]=v+X[i][t];bc[r+i]=p;if(c0[i]>g0[i]){g1[i]=c0[i]+b;bg[r+i]=1}else g1[i]=g0[i]+b}
      for(let w=0;w<=nw;w++){let v=e0[w],p=0;if(z[w]>v){v=z[w];p=zp[w]}if(f0[w]>v){v=f0[w];p=1}e1[w]=v+b;be[q+w]=p;
        v=f0[w];p=0;if(e0[w]-O.FILLIN>v){v=e0[w]-O.FILLIN;p=1}if(z[w]-O.FILLIN>v){v=z[w]-O.FILLIN;p=zp[w]}f1[w]=v+fl;bf[q+w]=p}
      relax(e1,t)}
    let x=c0;c0=c1;c1=x;x=g0;g0=g1;g1=x;x=e0;e0=e1;e1=x;x=f0;f0=f1;f1=x}
  /* the end: after the last word, or earlier with the unread words skipped */
  let s="e",i=nw,v=NI,sk=0;for(let w=nw;w>=0;w--){if(w<nw)sk+=skip[w];if(e0[w]-sk>v){v=e0[w]-sk;s="e";i=w}if(f0[w]-sk>v){v=f0[w]-sk;s="f";i=w}if(w)for(const[j,c]of ends[w-1]){if(c0[j]-c-sk>v){v=c0[j]-c-sk;s="c";i=j}if(g0[j]-c-sk>v){v=g0[j]-c-sk;s="g";i=j}}}
  const st=new Int32Array(T),at=new Int32Array(T);   /* st: sound index, -3 inside a word, -1 between words, -2 other sound */
  const toEnd=(w,p)=>{i=ends[w-1][(p-2)>>1][0];s=p&1?"g":"c"};
  for(let t=T-1;t>=0;t--){
    if(s==="c"){st[t]=i;at[t]=i;const p=bc[t*S+i];if(p===99)break;if(p===1)s="g";else if(p===2){s="e";i=own[i]}else if(p===3){s="f";i=own[i]}else if(p>=100)toEnd(own[i],p-100);else if(p>=4){const n=(p-4)>>1;s=p&1?"g":"c";i=pre[i].l[n][0]}}
    else if(s==="g"){st[t]=-3;at[t]=i;if(bg[t*S+i])s="c"}
    else if(s==="e"){const j=bj[t*E1+i];if(j>=0)i=j;st[t]=-1;at[t]=i;const p=be[t*E1+i];if(p===99)break;if(p===1)s="f";else if(p>=2)toEnd(i,p)}
    else{st[t]=-2;at[t]=i;const p=bf[t*E1+i];if(p===99)break;if(p===1)s="e";else if(p>=2)toEnd(i,p)}}
  /* readings of words, in time order; lc: what the path loses in the word against the best sounds; tc: the first frame of its sounds */
  const R=[];let cur=null;
  for(let t=0;t<T;t++){if(st[t]===-1||st[t]===-2){cur=null;continue}const x=st[t]>=0?st[t]:at[t],w=own[x],k=x-first[w];
    if(!cur||cur.w!==w||k<cur.k){if(st[t]<0)continue;cur={w,a:t,b:t+1,k,lc:0,tc:[],x:C[x].x};R.push(cur)}
    if(st[t]>=0){cur.b=t+1;if(cur.k!==k||!cur.tc.length)cur.tc.push(t);cur.k=k}cur.lc-=st[t]>=0?X[x][t]:L[t*K]}
  const fills=[];for(let t=0,a=-1;t<=T;t++){if(t<T&&st[t]===-2){if(a<0)a=t}else if(a>=0){let h=0;for(let u=a;u<t;u++)if(P[u*K]<.6)h++;if(h>1)fills.push([a,t,at[a],h]);a=-1}}
  /* what does not fit, frame by frame */
  const ls=new Float32Array(T);for(let t=0;t<T;t++)ls[t]=st[t]===-2?0:st[t]>=0?-X[st[t]][t]:-L[t*K];
  return{R,W,score:v/T,tot:v,fills,ls}}
/* when each reading of a word starts, in seconds: this model writes a sound about 0.4 s after it begins, some later than others (LATE, in frames), so go
   back to where the voice rises - never before the previous word's last sound */
const LATE={"و":3,"ل":3,"ر":4,"م":4,"ض":6,"ف":6,"ذ":6,"ش":6,"ق":6,"ك":6,"س":6,"خ":6,"ص":6,"ح":6,"ج":6,"ز":6,"ت":7,"ث":7,"د":7,"ظ":7,"ط":7};
function quiet(e){const so=Float32Array.from(e).sort(),q=p=>so[Math.min(so.length-1,Math.floor(p*so.length))]||0;return Math.max(Math.min(q(.08)*2.2,q(.75)*.3),q(.75)*.09)}
function starts(R,e){const thr=quiet(e);
  return R.map((r,i)=>{const f=Math.max(0,r.a-(LATE[r.x]||5)),pv=i?R[i-1].b-1-4:-1,lo=Math.max(0,Math.min(f,Math.max(pv+1,f-14)));
    let quiet=-1;for(let t=f-1;t>=lo;t--)if(e[t]<thr){quiet=t;break}
    if(quiet>=0)return Math.max(0,quiet+1)/FPS;               /* after a silence: where the voice comes back */
    let b=Math.max(lo,f-5),m=1/0;for(let t=Math.max(lo,f-8);t<=f-2;t++){const c=e[t]*(1+.05*Math.abs(t-(f-5)));if(c<m){m=c;b=t}}
    return Math.max(0,(Math.max(lo,f-5)*.5+b*.5))/FPS})}
/* ---------- is another reading better? the text, and the text with one change, over all paths ---------- */
/* the graph of a stretch: before[i]: the states the unit i may follow; after[i]: the states that may follow the unit i-1 */
function graph(U){const S=[],n=U.length,add=(k,u,z)=>{S.push({k,u,p:[],z:z||0});return S.length-1},gap=new Array(n+1),ent=new Array(n),ex=new Array(n);
  for(let i=0;i<=n;i++){gap[i]=add(null,i,1);if(i<n){const u=U[i],a=add(u.s,i);ent[i]=a;S[a].p.push(a);ex[i]=a;
      if(u.l){const b=add(null,i,2),c=u.l===1?add(u.s,i):a;S[b].p.push(b,a);if(c!==a){S[c].p.push(c);S[b].p.push(c)}S[c].p.push(b);ex[i]=c}}}
  const before=[],after=[],clash=(a,b)=>a.s.some(x=>b.s.includes(x));
  for(let i=0;i<=n;i++){const l=[];for(let j=i;;j--){l.push([gap[j],-1]);if(!j)break;l.push([ex[j-1],j-1]);if(!U[j-1].o)break}before.push(l);
    const m=[[gap[i],-1]];for(let j=i;j<n;j++){m.push([ent[j],j]);if(!U[j].o)break}after.push(m)}
  for(let i=0;i<=n;i++){for(const[s,j]of before[i])if(j>=0)S[gap[i]].p.push(s);S[gap[i]].p.push(gap[i]);if(i<n)for(const[s,j]of before[i])if(j<0||!clash(U[j],U[i]))S[ent[i]].p.push(s)}
  return{S,gap,ent,before,after,n,U}}
/* i0: the stretch may begin inside the units before it; i1: from there on it may end */
function lattice(U,P,a,b,i0,i1){const G=graph(U),S=G.S,N=S.length,T=b-a,E=S.map(s=>{const o=new Float64Array(T);for(let t=0;t<T;t++){const q=(a+t)*K;if(!s.k)o[t]=P[q];else{let v=0;for(const k of s.k)v+=P[q+k];o[t]=v}}return o}),A=new Float64Array(T*N),B=new Float64Array(T*N);
  const nx=S.map(()=>[]);S.forEach((s,j)=>s.p.forEach(i=>nx[i].push(j)));
  const fr=S.map(s=>s.z===1?s.u<=i0:s.u<i0),to=S.map(s=>s.u>=i1);if(!i0){fr[G.gap[0]]=true;fr[G.ent[0]]=true;for(let i=0;i<U.length-1&&U[i].o;i++)fr[G.ent[i+1]]=true}if(i1===U.length)for(const[s]of G.before[i1])to[s]=true;
  const LA=new Float64Array(T),LB=new Float64Array(T);let c=0;
  for(let t=0;t<T;t++){let m=0;const o=t*N,q=o-N;for(let j=0;j<N;j++){let v=0;if(!t)v=fr[j]?1:0;else{const p=S[j].p;for(let i=0;i<p.length;i++)v+=A[q+p[i]]}v*=E[j][t];A[o+j]=v;if(v>m)m=v}m=m||1;c+=Math.log(m);LA[t]=c;for(let j=0;j<N;j++)A[o+j]/=m}
  for(let j=0;j<N;j++)B[(T-1)*N+j]=to[j]?1:0;c=0;
  for(let t=T-2;t>=0;t--){let m=0;const o=t*N,q=o+N;for(let j=0;j<N;j++){let v=0;const p=nx[j];for(let i=0;i<p.length;i++)v+=B[q+p[i]]*E[p[i]][t+1];B[o+j]=v;if(v>m)m=v}m=m||1;c+=Math.log(m);LB[t]=c;for(let j=0;j<N;j++)B[o+j]/=m}
  let z=0;for(let j=0;j<N;j++)if(to[j])z+=A[(T-1)*N+j];return{G,A,B,E,LA,LB,base:Math.log(z||1e-300)+LA[T-1],T,N,P,a,fr,to}}
/* one change at the unit i: "s" another sound in its place, "i" a sound before it, "I" two sounds before it, "d" without it, "D" without it and the next, "1" once, "2" twice, "p" a short and a long vowel, both others, "P" one short vowel in their place */
function change(L,i,kind,k){const{G,A,B,E,LA,LB,T,N,P,a}=L,U=G.U,In=G.before[i],two=kind==="p"||kind==="P"||kind==="I",nxt=kind==="i"||kind==="I"?i:two||kind==="D"?i+2:i+1,Out=G.after[nxt],ks=two?k[0]:k||[];
  const pk=(t,s)=>{let v=0;const q=(a+t)*K;for(const x of s)v+=P[q+x];return v},hit=(j,s)=>j>=0&&s.some(x=>U[j].s.includes(x));
  let m=-1/0,acc=0;const sum=v=>{if(v>m){acc=acc*Math.exp(m-v)+1;m=v}else acc+=Math.exp(v-m)},end=t=>nxt>=G.n||L.to[G.gap[nxt]]?1:0;
  if(kind==="d"||kind==="D"){for(let t=0;t+1<T;t++){let v=0;for(const[s,j]of In){const x=A[t*N+s];if(!x)continue;for(const[q,o]of Out){if(o<0||j>=0&&U[j].s.some(y=>U[o].s.includes(y)))continue;v+=x*B[(t+1)*N+q]*E[q][t+1]}}if(v>0)sum(Math.log(v)+LA[t]+LB[t+1])}
    if(L.to[G.gap[nxt]]&&nxt===G.n){let v=0;for(const[s]of In)v+=A[(T-1)*N+s];if(v>0)sum(Math.log(v)+LA[T-1])}}
  else{const last=kind==="p"||kind==="I"?k[1]:ks,sin=In.filter(x=>!hit(x[1],ks)).map(x=>x[0]),so=Out.filter(x=>!hit(x[1],last)).map(x=>x[0]);let f=0,g=0,h=0,u=0;
    for(let t=0;t<T;t++){const r=t?Math.exp(LA[t-1]-LA[t]):Math.exp(-LA[0]),b=P[(a+t)*K],p=pk(t,ks);let s=0;if(t){const q=(t-1)*N;for(const x of sin)s+=A[q+x]}else s=i===0||L.fr[G.ent[Math.min(i,G.n-1)]]?1:0;
      let w;
      if(kind==="p"||kind==="I"){const p2=pk(t,k[1]),nh=p2*(h+u+f+g)*r,nu=b*(u+h)*r,nf=p*(f+s)*r,ng=b*(g+f)*r;f=nf;g=ng;h=nh;u=nu;w=h}
      else if(kind==="2"){const nh=p*(g+h)*r,nf=p*(f+s)*r,ng=b*(g+f+h)*r;f=nf;g=ng;h=nh;w=h}
      else if(kind==="1"||kind==="P"){f=p*(f+s)*r;w=f}
      else{const nf=p*(f+g+s)*r,ng=b*(g+f)*r;f=nf;g=ng;w=f}
      if(w<=0)continue;let d=0;if(t+1<T){const q=(t+1)*N;for(const x of so)d+=B[q+x]*E[x][t+1]}else d=end(t);if(d>0)sum(Math.log(w*d)+LA[t]+(t+1<T?LB[t+1]:0))}}
  return acc?m+Math.log(acc):-1/0}
const lse=a=>{const m=Math.max(...a);return m===-1/0?m:m+Math.log(a.reduce((s,v)=>s+Math.exp(v-m),0))};
/* the forms a word can have between its neighbours: going on or after a silence, on its left and on its right */
function forms(wl,w,wr,before,after){const F=[],seen=new Set();for(const b of before)for(const e of after){const m=w(b,e);if(!m.length)continue;const p=wl?wl(b):[],n=wr?wr(e):[],U=[...p,...m,...n],k=U.map(u=>u.s.join()+":"+u.l+u.o).join(" ");if(!seen.has(k)){seen.add(k);F.push({U,i0:p.length,i1:p.length+m.length})}}return F}
const CK=[...CON].map(c=>ID[c]);
/* all single changes of a word: "kind|letter|sign|other" -> how much better than the text (natural log of the ratio) */
function changes(F,P,a,b,more,end){const Z=F.map(f=>lattice(f.U,P,a,b,f.i0,f.i1)),base=lse(Z.map(l=>l.base)),out={};
  let hc=[],hv=[];if(more){const mx=new Float32Array(K);for(let t=a;t<b;t++)for(let k=1;k<K;k++)if(P[t*K+k]>mx[k])mx[k]=P[t*K+k];hc=CK.filter(k=>mx[k]>.3);hv=[...SHORT].map(c=>ID[c]).filter(k=>mx[k]>.3)}
  const put=(kind,u,to,v)=>{const s=v-base,k=kind+"|"+u.j+"|"+u.x+"|"+to;if(!(out[k]>=s))out[k]=s};
  F.forEach((f,q)=>{const L=Z[q],U=f.U;
    /* only where the text does not fit: a sound more, alone or with a short vowel after it or before it */
    if(more)for(let i=f.i0;i<f.i1+(end?1:0);i++){const u=U[Math.max(f.i0,i-1)],w=i===f.i0?{j:-1,x:"<"}:{j:u.j,x:u.x},nx=U[i],pv=U[i-1],hit=(z,c)=>z&&z.s.includes(c);for(const c of hc){if(!hit(nx,c)&&!hit(pv,c))put("extra",w,SY[c-1],change(L,i,"i",[c]));for(const v of hv){if(!hit(nx,v)&&!hit(pv,c))put("extra",w,SY[c-1]+SY[v-1],change(L,i,"I",[[c],[v]]));if(i>f.i0&&!hit(pv,v)&&!hit(nx,c))put("extra",w,SY[v-1]+SY[c-1],change(L,i,"I",[[v],[c]]))}}}
    for(let i=f.i0;i<f.i1;i++){const u=U[i],x=u.x,nx=U[i+1],pv=U[i-1];if(u.b&&x==="ء")continue;
      if(CON.includes(x)){for(const c of CK)if(!u.s.includes(c)&&!(u.o&&nx&&nx.s.includes(c)))put("letter",u,SY[c-1],change(L,i,"s",[c]));
        if(!u.o){put("drop",u,"",change(L,i,"d"));if(nx&&i+1<f.i1&&SHORT.includes(nx.x)&&!nx.b&&!(U[i+2]&&U[i+2].x===LOF[nx.x]))put("drop",u,nx.x,change(L,i,"D"))}
        if(u.l===1)put("single",u,x,change(L,i,"1",u.s));else if(!u.l&&!u.o&&!(pv&&pv.s.some(k=>u.s.includes(k)))&&!(nx&&nx.s.some(k=>u.s.includes(k))))put("double",u,x+x,change(L,i,"2",u.s));
        if((!nx||CON.includes(nx.x))&&!(nx&&nx.s[0]===u.s[0])&&!u.o)for(const v of SHORT)put("vowel+",u,v,change(L,i+1,"i",[ID[v]]))}
      else if(SHORT.includes(x)){const lo=nx&&i+1<f.i1&&nx.x===LOF[x];
        for(const v of SHORT)if(v!==x){if(lo){put("vowel",u,v+LOF[v],change(L,i,"p",[[ID[v]],[ID[LOF[v]]]]));put("vowel",u,v,change(L,i,"P",[[ID[v]]]))}else put("vowel",u,v,change(L,i,"s",[ID[v]]))}
        if(!lo&&!u.b){put("vowel-",u,"",change(L,i,"d"));if(!(nx&&nx.j===u.j&&CON.includes(nx.x)))put("long",u,LOF[x],change(L,i+1,"i",[ID[LOF[x]]]))}}
      else if(!u.o)put("short",u,"",change(L,i,"d"))}});
  return{base,out}}
/* ---------- the whole hearing: a recording and the ayah it should be ---------- */
const PRE=["أَعُوذُ بِٱللَّهِ مِنَ ٱلشَّيۡطَٰنِ ٱلرَّجِيمِ","بِسۡمِ ٱللَّهِ ٱلرَّحۡمَٰنِ ٱلرَّحِيمِ"];
/* a row of words: word(k,b,e) as units, W: the broad forms, np: how many come before the ayah; names: words that are only names of letters */
function row(parts){const L=[];parts.forEach(([t,s,a])=>{const A=PH.ayah(t,s,a);for(let k=0;k<A.n;k++)L.push({A,k,names:A.names(k)})});
  return{n:L.length,W:L.map(x=>broad(x.A,x.k)),names:L.map(x=>x.names),word:(k,b,e)=>L[k].A.word(L[k].k,b,e).map(unit)}}
/* the last reading of a word against its changes; z: {row, P, T, r} */
function weigh(z,i){const{row:Y,T,P,r}=z,R=r.R,q=R[i],pv=R[i-1],nx=R[i+1],ps=pv?q.a-pv.b:99,ns=nx?nx.a-q.b:99;
  /* a sound that is not the text before or after: the word stands alone there; otherwise with its neighbours, a held vowel may go on for long */
  const fb=r.fills.filter(f=>f[0]<q.a&&f[1]>(pv?pv.b:0)).pop(),fa=r.fills.find(f=>f[0]<(nx?nx.a:T)&&f[1]>q.b),cb=pv&&!fb,ca=nx&&!fa;
  const t0=cb?Math.max(pv.a,q.a-60,0):Math.max(0,fb?Math.min(fb[1],q.a-3):0,q.a-25),t1=ca?Math.min(nx.b,q.b+70):Math.min(T,fa?Math.max(fa[0],q.b+3):T,q.b+70);
  const F=forms(cb?b=>Y.word(pv.w,false,b):null,(b,e)=>Y.word(q.w,b,e),ca?e=>Y.word(nx.w,e,false):null,ps>=6?[true,false]:[false],ns>=5?[true,false]:[false]);
  let ls=0;for(let t=pv&&cb?pv.a:t0;t<(nx?q.b:T);t++)ls+=r.ls[t]||0;
  const more=ls>2.5,last=!nx||!!fa,x=changes(F,P,t0,t1,more,last);return Object.assign(x,{F,P,t0,t1,more,last,stop:ns>=5,begin:ps>=6,lc:q.lc})}
/* from which weight on a change is a mark. On whole recitations of the Quran by imams these limits leave about one mark in a thousand words, and a letter or vowel that is
   plainly another one weighs far more (12 and up). Letters that readers do mix up are marked early; others, which only the listener mixes up, need more */
const LIM={letter:3.5,near:.5,soft:2,start:5,drop:2,single:.7,double:4,vowel:.5,"vowel-":2,"vowel+":2,echo:4.5,long:1,short:1.5,stop:5.5,extra:4},GROSS=14,ECHO="قطبجد";
const NEAR={"ح":"هخعغء","ه":"حخءع","خ":"حغقكه","غ":"خقكعح","ع":"ءحغهي","ء":"عهيو","ق":"كغخء","ك":"قخغ","س":"صثزش","ص":"سزثش","ث":"سصتذ","ش":"سصثج","ز":"ذسظج","ذ":"زدظث","ظ":"ذضزدلط","ض":"ظدذلتط","د":"ضتذط","ط":"تدض",
  "ت":"طدث","ج":"زشدغ","ل":"رن","ر":"لغ","ف":"بو","ب":"فد","و":"فب","ي":"جء","ن":"مل","م":"ن"},SOFT=["نم","من","نل","لن"],HISS="سصثشخحهعفذزظغ",STOPS="ءبتدطقكم";
/* x: the changes of a word; end, first: the letters after and before which the voice stops */
function limit(kind,x,to,j,z){if(kind==="letter"){const p=x+to,l=SOFT.includes(p)?LIM.soft:(NEAR[x]||"").includes(to)?LIM.near:LIM.letter;return z.begin&&j===z.first&&HISS.includes(x)&&STOPS.includes(to)?Math.max(l,LIM.start):l}      /* a hissing sound that starts out of silence begins like a stop */
  if((kind==="drop"||kind==="double")&&z.stop&&j===z.end)return LIM.stop;return kind==="vowel+"&&ECHO.includes(x)?LIM.echo:LIM[kind]}
/* the text with one change made in it, in all the forms of the word */
function apply(F,kind,j,x,to){return F.map(f=>{const U=f.U.map(u=>({...u})),n=U.length,sg=(c,l,o)=>({s:[ID[c]],l,o:0,x:c,j:o.j}),i=kind==="extra"&&j<0?f.i0-1:U.findIndex((u,i)=>i>=f.i0&&i<f.i1&&u.j===j&&u.x===x),u=U[i];if(!u&&!(kind==="extra"&&j<0))return f;const lo=u&&SHORT.includes(x)&&U[i+1]&&U[i+1].x===LOF[x];
    if(kind==="letter")U[i]=sg(to,u.l,u);else if(kind==="drop")U.splice(i,to?2:1);else if(kind==="single")u.l=0;else if(kind==="double")u.l=1;else if(kind==="vowel-"||kind==="short")U.splice(i,1);
    else if(kind==="vowel")U.splice(i,lo?2:1,...(to.length>1?[sg(to[0],0,u),sg(to[1],2,u)]:[sg(to,0,u)]));else if(kind==="vowel+")U.splice(i+1,0,sg(to,0,u));else if(kind==="long")U.splice(i+1,0,sg(to,2,u));
    else if(kind==="extra")U.splice(i+1,0,...[...to].map(c=>sg(c,0,u||{j:-1})));return{U,i0:f.i0,i1:f.i1+U.length-n}})}
/* the changes that are marks, the heaviest first, each weighed with the ones before it already made; three or more: it is another word */
function marks(z,low=0){const o=[];z.first=99;z.end=-1;for(const f of z.F)for(let i=f.i0;i<f.i1;i++){const j=f.U[i].j;if(j<z.first)z.first=j;if(j>z.end)z.end=j}
  for(let F=z.F,out=z.out;o.length<4;){let b=null,w=0;for(const k in out){const[kind,j,x,to]=k.split("|"),v=out[k];if(!(v>limit(kind,x,to,+j,z)-low)||o.some(c=>c[0]===+j&&c[1]===kind&&c[2]===x))continue;const g=v+(kind==="vowel"?.6:0);if(!b||g>w){b=[+j,kind,x,to,Math.round(v*10)/10];w=g}}
    if(!b)break;o.push(b);if(o.length>3)break;F=apply(F,...b.slice(1,2),...b.slice(0,1),b[2],b[3]);out=changes(F,z.P,z.t0,z.t1,z.more,z.last).out}
  if(!o.length&&z.lc>GROSS)o.push([-1,"other","","",Math.round(z.lc)]);return o.map(c=>c[1]==="extra"&&c[0]<0?[-1,"more","",c[3],c[4]]:c)}
/* what was heard, without the length of the long vowels */
const plain=t=>t.replace(/([اۥۦں۾])\1+/g,"$1");
/* is the sound t a repetition of a part of S (the text around it)? short pieces only when they are the end of what was read or the beginning of what comes */
const LIKE={"ا":"َ","ۥ":"ُ","ۦ":"ِ","ں":"ن","۾":"م"},flat=t=>[...t].map(c=>LIKE[c]||c).join("").replace(/(.)\1+/g,"$1");
function repeats(t,before,after){const x=flat(t);if(x.length<2)return true;if(x.length<4)return flat(before).endsWith(x)||flat(after).startsWith(x)||x.replace(/[ءه َُِ]/g,"")==="";
  const S=flat(before+after);let r=new Array(S.length+1).fill(0);for(let i=1;i<=x.length;i++){const n=[i];for(let j=1;j<=S.length;j++)n[j]=Math.min(r[j-1]+(x[i-1]===S[j-1]?0:1),r[j]+1,n[j-1]+1);r=n}
  return Math.min(...r)<=x.length*.34}
/* the verdict: word events for the highlight, and the words that sound different: [letter, kind, sign, heard, weight], or "miss": not heard (heard: what came in its place),
   "more": something that is not the text, before the word (or after the last one: sign ">") */
function judge(z,e,nw,np,low){const st=starts(z.r.R,e),ev=[],last=new Array(nw).fill(-1),bad={},all={},Y=z.row,snd=k=>k<0||k>=Y.n?"":Y.word(k,false,false).map(u=>u.x+(u.l===1?u.x:"")).join("");let nb=0;
  z.r.R.forEach((q,i)=>{const k=q.w-np;if(k<0||k>=nw)return;ev.push([Math.round(st[i]*100)/100,k]);last[k]=i});
  const F=z.r.fills.map(f=>({w:f[2]-np,h:f[3],a:f[0],b:f[1],t:plain(heard(z.P,f[0],f[1]))})).filter(f=>f.w>=0),R=z.r.R;
  for(let k=0;k<nw;k++){if(Y.names[k+np])continue;if(last[k]<0){let a=k;while(a>0&&last[a-1]<0)a--;let b=k;while(b<nw-1&&last[b+1]<0)b++;const f=F.find(f=>f.w>=a&&f.w<=b+1&&f.h>2);if(f)f.used=1;bad[k]=[[-1,"miss","",f&&b-a<2?f.t:"",0]];nb++;continue}
    const x=weigh(z,last[k]);let m=marks(x,low);if(z.dbg)all[k]=x;if(m.length>3||m.length&&m[0][1]==="other"){const q=z.r.R[last[k]];m=[[-1,"other","",plain(heard(z.P,q.a,q.b)),Math.round(m.reduce((a,c)=>a+c[4],0))]]}if(m.length){bad[k]=m;if(x.lc>12)nb++}}
  for(const f of F){if(f.used)continue;const w=f.w+np;      /* what is said before the ayah or after it, with a pause between, is not part of the reading; nor is آمين */
    if(f.w===0){const q=R.find(q=>q.w===np);if(!q||q.a-f.b>12||f.h>8)continue}if(f.w>=nw){const q=R[R.length-1];if(!q||f.a-q.b>8||f.h>12||/ءَا?مِ/.test(f.t))continue}
    if(repeats(f.t,[4,3,2,1].map(d=>snd(w-d)).join(""),snd(w)+snd(w+1)))continue;const k=Math.min(nw-1,f.w);if(!(bad[k]||[]).some(c=>c[1]==="more"))(bad[k]=bad[k]||[]).push([-1,"more",f.w>=nw?">":"",f.t,3+f.h])}
  const c=[];for(const v of ev)if(!c.length||c[c.length-1][1]!==v[1]||v[0]-c[c.length-1][0]>.3)c.push(v);
  return{v:2,n:nw,ev:c,bad,clear:nb<=Math.max(1,nw*.5)&&c.length>0,extra:z.r.fills.filter(f=>f[3]>10).length,pre:np,all}}
const PAD=8;      /* frames of faint noise before and after: a recording may begin and end with the voice */
function padded(x){const n=PAD*640,y=new Float32Array(x.length+2*n);let r=1;for(let i=0;i<y.length;i++){if(i===n)i+=x.length;if(i>=y.length)break;r=(r*16807)%2147483647;y[i]=(r/2147483647-.5)*4e-4}y.set(x,n);return y}
/* run(x): the model's log-probabilities {d,T} for up to 48 s; long recordings are heard in windows of 40 s that overlap by 8 s, joined where both
   hear nothing for a while: a sound at the seam would be written twice, or not at all */
async function hear(x,run){const T=Math.floor(x.length/640);if(x.length<=48*16000){const r=await run(x);return{lp:r.d,T:Math.min(T,r.T)}}
  const lp=new Float32Array(T*OUT).fill(-12);for(let f=0;f<T;f++)lp[f*OUT]=0;const HOP=32*FPS,CTX=4*FPS,Z=[];
  for(let a=0;a<T;a+=HOP){const s=Math.max(0,a-CTX),r=await run(x.subarray(s*640,Math.min(x.length,(a+HOP+CTX)*640)));Z.push({s,e:Math.min(T,s+r.T),d:r.d});if(s+HOP+2*CTX>=T)break}
  for(let i=0,at=0;i<Z.length;i++){const w=Z[i],n=Z[i+1];let to=w.e;
    if(n){let b=-1/0;for(let t=n.s+12;t<w.e-12;t++){let v=-.003*Math.abs(t-n.s-CTX);for(let j=-6;j<=6;j++)v+=Math.max(-3,w.d[(t+j-w.s)*OUT])+Math.max(-3,n.d[(t+j-n.s)*OUT]);if(v>b){b=v;to=t}}}
    lp.set(w.d.subarray((at-w.s)*OUT,(to-w.s)*OUT),at*OUT);at=to}
  return{lp,T}}
async function listen(x0,text,s,a,run,opt={}){const x=padded(x0),h=await hear(x,run),T=h.T,P=probs(h.lp,T),e=energy(x),at=[text,s,a],opts=[[]];
  if(a===1||T>75){const I=[PRE[0],0,0],B=[PRE[1],1,1];opts.push([I]);if(a>1||s!==1&&s!==9)opts.push([B],[I,B])}      /* the reader may open with these */
  let z=null,np=0;for(const p of opts){const Y=row([...p,at]),r=align(P,T,Y.W),n=Y.n-row([at]).n,tot=r.tot-(n?4:0);if(!z||tot>z.tot){z={row:Y,P,T,r,tot,dbg:opt.dbg};np=n}}
  const nw=z.row.n-np,j=judge(z,e,nw,np);j.heard=heard(P,0,T);const first=opt.dbg?JSON.parse(JSON.stringify(j.bad)):null,again=opt.dbg?[]:null;
  /* a mark stays only if the same letter also sounds different when its part of the recording is heard by itself */
  const ks=Object.keys(j.bad).map(Number),lastAt=k=>{for(let i=j.ev.length-1;i>=0;i--)if(j.ev[i][1]===k)return i;return -1};
  if(j.clear)for(let i=0,n=0;i<ks.length&&n<(opt.max||12);){let u=ks[i],v=u;while(i+1<ks.length&&ks[i+1]<=v+2)v=ks[++i];i++;
    let p=u-1,q=v+1;while(p>0&&j.bad[p]&&j.bad[p][0][1]==="miss")p--;while(q<nw-1&&j.bad[q]&&j.bad[q][0][1]==="miss")q++;p=Math.max(0,p-1);q=Math.min(nw-1,q+1);
    const ip=lastAt(p),iq=lastAt(q),t0=ip<0?0:Math.max(0,j.ev[ip][0]-.3);let t1=T/FPS;if(iq>=0&&iq+1<j.ev.length)t1=Math.min(t1,j.ev[iq+1][0]+.15);if(t1-t0<.8||t1-t0>32||iq>=0&&ip>iq)continue;
    const cx=padded(x.slice(Math.floor(t0*FPS)*640,Math.floor(t1*FPS)*640)),r=await run(cx),T2=Math.min(r.T,Math.floor(cx.length/640)),P2=probs(r.d,T2),W=z.row.W.slice(p+np,q+np+1),Y2={n:W.length,W,names:z.row.names.slice(p+np,q+np+1),word:(k,b,e)=>z.row.word(k+p+np,b,e)},
      z2={row:Y2,P:P2,T:T2,r:align(P2,T2,W),dbg:opt.dbg},j2=judge(z2,energy(cx),W.length,0,opt.low??.5);n++;if(again)again.push([p,q,j2.all,j2.bad]);
    for(let k=u;k<=v;k++){if(!j.bad[k])continue;const b=j2.bad[k-p];if(!b){delete j.bad[k];continue}
      const M=j.bad[k].filter(c=>c[1]==="more"),A=j.bad[k].filter(c=>c[1]!=="more"),B=b.filter(c=>c[1]!=="more"),o=[];
      if(A.length&&B.length){if(A[0][0]>=0&&B[0][0]>=0){const m=A.filter(c=>B.some(d=>d[0]===c[0]));o.push(...(m.length?m:[B[0]]))}else o.push(...(B[0][0]>=0||A[0][1]==="miss"?B:A))}
      if(M.length&&b.some(c=>c[1]==="more"))o.push(...M);if(o.length)j.bad[k]=o;else delete j.bad[k]}}
  /* the times: without the noise that was put before */
  j.ev=j.ev.map(([t,k])=>[Math.max(0,Math.round((t-PAD/FPS)*100)/100),k]);if(opt.dbg)Object.assign(j,{first,again,R:z.r.R,fills:z.r.fills,score:z.r.score,T});else delete j.all;return j}
root.ASR={FPS,OUT,K,SY,ID,VOC,MAP,PH,PAD,LIM,limit,mel,energy,probs,heard,plain,repeats,unit,broad,row,align,quiet,starts,graph,lattice,change,forms,changes,weigh,marks,judge,hear,listen};
})(typeof self!=="undefined"?self:globalThis);
if(typeof module!=="undefined")module.exports=(typeof self!=="undefined"?self:globalThis).ASR;
