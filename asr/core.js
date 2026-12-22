/* Maqra'ati — listens to a recitation of a known ayah: where each word is read (also when the reader goes back and repeats),
   and which words do not sound like the text. Shared by the worker in the browser and by the calibration tests in Node. */
(function(root){"use strict";
const FPS=25,BL=62;
/* ---------- sound -> log-mel features (same recipe as the model's NeMo front-end) ---------- */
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
  for(let m=0;m<80;m++){let s=0;for(let t=0;t<T;t++)s+=M[m*T+t];const mu=s/T;let v=0;for(let t=0;t<T;t++)v+=(M[m*T+t]-mu)**2;const sd=Math.sqrt(v/Math.max(1,T-1))+1e-5;for(let t=0;t<T;t++)M[m*T+t]=(M[m*T+t]-mu)/sd}
  return{M,T}}
/* loudness per output frame (40 ms) */
function energy(x){const n=Math.floor(x.length/640),e=new Float32Array(n);for(let f=0;f<n;f++){let s=0;for(let i=f*640;i<(f+1)*640;i++)s+=x[i]*x[i];e[f]=Math.sqrt(s/640)}return e}
/* ---------- the ayah's words in the model's letters ---------- */
const VOC=[" ","ء","أ","ؤ","إ","ئ","ا","ب","ة","ت","ث","ج","ح","خ","د","ذ","ر","ز","س","ش","ص","ض","ط","ظ","ع","غ","ـ","ف","ق","ك","ل","م","ن","ه","و","ى","ي","ً","ٌ","ٍ","َ","ُ","ِ","ّ","ْ","ٓ","ٔ","ٰ","ٱ","ۜ","۟","۠","ۢ","ۣ","ۥ","ۦ","ۧ","ۨ","۪","۫","۬","ۭ"];
const ID={};VOC.forEach((c,i)=>ID[c]=i);
const NOJOIN="اأإآٱدذرزوؤىءة",LET=/[\u0621-\u063A\u0641-\u064A\u0671]/;
/* the mushaf text (King Fahd Complex spelling) -> the spelling the model writes */
function spell(w){w=w.replace(/ۡ/g,"ْ").replace(/ٗ/g,"ً").replace(/ٞ/g,"ٌ").replace(/ٖ/g,"ٍ").replace(/اْ/g,"ا۟").replace(/ئٕ|يٕ|ىٕ/g,"ئ")
    .replace(/ُۢ/g,"ٌۢ").replace(/َۢ/g,"ًۢ").replace(/ِۭ/g,"ٍۭ").replace(/أٓ/g,"ـ\u0654\u064Eا").replace(/أُوْ(?=ل)/g,"أُو۟");
  let o="",L="";const c=[...w];
  for(let i=0;i<c.length;i++){let x=c[i];
    if(x==="ي"){let k=i+1;while(k<c.length&&!LET.test(c[k])&&c[k]!=="ـ")k++;if(k>=c.length||c[k]==="ء")x="ى"}
    if(x==="ٰ"&&L&&!NOJOIN.includes(L)&&o[o.length-1]!=="ـ")o+="ـ";
    if(LET.test(x))L=x;o+=x}
  return o}
function toks(w){const o=[];for(const c of spell(w))if(ID[c]!==undefined&&c!==" ")o.push(ID[c]);return o}
function words(text){return text.split(/\s+/).filter(t=>/[\u0621-\u064A\u0671]/.test(t)).map(toks)}
/* ---------- what counts as the same sound ---------- */
/* spelling the ear cannot tell apart is one class; marks with no sound of their own count as silence */
const SOFT=[..."ـْۣ۪ۭٓۜ۟۠ۢ۫۬ "].map(c=>ID[c]).filter(v=>v!==undefined).concat(BL);
const CLS=["ءأؤإئٔ","اٰٱ","ىيۦۧ","وۥ"].map(g=>[...g].map(c=>ID[c]));
const isSoft=new Uint8Array(63);SOFT.forEach(k=>isSoft[k]=1);
const same=[];for(let k=0;k<63;k++)same.push([k]);CLS.forEach(g=>g.forEach(k=>same[k]=g));same[ID["ة"]]=[ID["ة"],ID["ه"],ID["ت"]];
const VOW=new Uint8Array(63);[..."ًٌٍَُِ"].forEach(c=>VOW[ID[c]]=1);
/* probabilities -> per kind of sound; best = the most likely sound of each frame */
function reduce(lp,T){const em=new Array(63).fill(null),sil=new Float32Array(T),best=new Float32Array(T).fill(-1e9),done={};
  const sum=g=>{const o=new Float32Array(T);for(let t=0;t<T;t++){let p=0;for(const k of g)p+=Math.exp(lp[t*63+k]);o[t]=Math.log(p+1e-9)}return o};
  sil.set(sum(SOFT));
  for(let k=0;k<63;k++){if(isSoft[k])continue;const g=CLS.find(c=>c.includes(k))||[k],n=g.join();const v=done[n]||(done[n]=sum(g));for(let t=0;t<T;t++)if(v[t]>best[t])best[t]=v[t];em[k]=same[k]===g||same[k].length===1?v:sum(same[k])}
  for(let t=0;t<T;t++)if(sil[t]>best[t])best[t]=sil[t];
  return{em,sil,best}}
/* ---------- best path of the sound through the ayah ---------- */
const DEF={REP:9,REP1:16,SKIP:7,SKIPC:1.1,FILL:.75,FILLIN:3,CUT:1.5};
function align(lp,T,W0,opt){const O=Object.assign({},DEF,opt||{}),nw=W0.length,W=W0.map(w=>{const r=w.filter(k=>!isSoft[k]);return r.length?r:w}),{em,sil,best}=reduce(lp,T);
  const C=[],own=[],first=new Int32Array(nw+1);W.forEach((w,i)=>{first[i]=C.length;w.forEach(c=>{C.push(c);own.push(i)})});first[nw]=C.length;
  const S=C.length,NI=-1e9,E1=nw+1,X=C.map(c=>em[c]||sil);
  /* states: char i; gap i (silence before char i, inside a word); edge w (between words); fill w (sound that is not the ayah) */
  let c0=new Float64Array(S).fill(NI),g0=new Float64Array(S).fill(NI),e0=new Float64Array(E1).fill(NI),f0=new Float64Array(E1).fill(NI);
  let c1=new Float64Array(S),g1=new Float64Array(S),e1=new Float64Array(E1),f1=new Float64Array(E1);
  const bc=new Uint8Array(T*S),bg=new Uint8Array(T*S),be=new Uint8Array(T*E1),bf=new Uint8Array(T*E1),bj=new Int16Array(T*E1).fill(-1);
  const tail=W.map(w=>{let n=0;while(n<2&&n<w.length-2&&(VOW[w[w.length-1-n]]||(n===0&&w[w.length-1]===ID["ا"]&&w[w.length-2]===ID["ً"])))n++;return n});   /* what a stop may leave out */
  const isF=new Uint8Array(S);for(let w=0;w<nw;w++)isF[first[w]]=1;
  const skip=W.map(w=>O.SKIP+O.SKIPC*w.length),src=new Float64Array(E1);
  const relax=(e,t)=>{ /* jumps between word edges: skip a word (forward) or go back and repeat */
    src.set(e);const at=t*E1;
    for(let w=1;w<=nw;w++)if(e[w-1]-skip[w-1]>e[w]){e[w]=e[w-1]-skip[w-1];bj[at+w]=bj[at+w-1]>=0?bj[at+w-1]:w-1}
    let m=NI,mi=-1;for(let w=nw;w>=0;w--){if(mi>=0){const r=m-(mi-w===1?O.REP1-(W[w].length>4?5:0):O.REP);if(r>e[w]){e[w]=r;bj[at+w]=mi}}if(src[w]>m){m=src[w];mi=w}}};
  for(let t=0;t<T;t++){const b=sil[t],fl=Math.max(best[t]-O.FILL,b-.02);
    if(t===0){e1.fill(NI);f1.fill(NI);c1.fill(NI);g1.fill(NI);e1[0]=b;f1[0]=fl-O.FILLIN;c1[0]=X[0][0];be[0]=9;bf[0]=9;bc[0]=9;relax(e1,0)}
    else{const r=t*S,q=t*E1;
      for(let i=0;i<S;i++){let v=c0[i],p=0;
        if(isF[i]){const w=own[i];if(e0[w]>v){v=e0[w];p=2}if(i&&c0[i-1]>v&&C[i-1]!==C[i]){v=c0[i-1];p=3}if(f0[w]>v){v=f0[w];p=4}g1[i]=NI}
        else{if(g0[i]>v){v=g0[i];p=1}if(C[i-1]!==C[i]&&c0[i-1]>v){v=c0[i-1];p=3}
          if(c0[i-1]>g0[i]){g1[i]=c0[i-1]+b;bg[r+i]=1}else g1[i]=g0[i]+b}
        c1[i]=v+X[i][t];bc[r+i]=p}
      for(let w=0;w<=nw;w++){const z=w?c0[first[w]-1]:NI;let v=e0[w],p=0;if(z>v){v=z;p=1}if(f0[w]>v){v=f0[w];p=2}if(w&&tail[w-1]&&O.pause&&O.pause[t]&&c0[first[w]-1-tail[w-1]]-O.CUT>v){v=c0[first[w]-1-tail[w-1]]-O.CUT;p=3}e1[w]=v+b;be[q+w]=p;
        v=f0[w];p=0;if(e0[w]-O.FILLIN>v){v=e0[w]-O.FILLIN;p=1}if(z-O.FILLIN>v){v=z-O.FILLIN;p=2}f1[w]=v+fl;bf[q+w]=p}
      relax(e1,t)}
    let x=c0;c0=c1;c1=x;x=g0;g0=g1;g1=x;x=e0;e0=e1;e1=x;x=f0;f0=f1;f1=x}
  /* the end: after the last word, or earlier with the unread words skipped */
  let s="e",i=nw,v=e0[nw];for(let n=0;n<=tail[nw-1];n++)if(c0[S-1-n]-n>v){s="c";i=S-1-n;v=c0[S-1-n]-n}if(f0[nw]>v){s="f";i=nw;v=f0[nw]}
  let sk=0;for(let w=nw-1;w>=0;w--){sk+=skip[w];if(f0[w]-sk>v){v=f0[w]-sk;s="f";i=w}if(w&&c0[first[w]-1]-sk>v){v=c0[first[w]-1]-sk;s="c";i=first[w]-1}}
  const st=new Int32Array(T),at=new Int32Array(T);   /* st: char index, -3 inside a word, -1 between words, -2 other sound */
  for(let t=T-1;t>=0;t--){
    if(s==="c"){st[t]=i;at[t]=i;const p=bc[t*S+i];if(p===9)break;if(p===1)s="g";else if(p===2){s="e";i=own[i]}else if(p===3)i--;else if(p===4){s="f";i=own[i]}}
    else if(s==="g"){st[t]=-3;at[t]=i;if(bg[t*S+i]){s="c";i--}}
    else if(s==="e"){const j=bj[t*E1+i];if(j>=0)i=j;st[t]=-1;at[t]=i;const p=be[t*E1+i];if(p===9)break;if(p===1){s="c";i=first[i]-1}else if(p===2)s="f";else if(p===3){s="c";i=first[i]-1-tail[i-1]}}
    else{st[t]=-2;at[t]=i;const p=bf[t*E1+i];if(p===9)break;if(p===1)s="e";else if(p===2){s="c";i=first[i]-1}}}
  /* readings of words, in time order; lc = how much better another sound fits, per letter */
  const R=[];let cur=null;
  for(let t=0;t<T;t++){if(st[t]===-1||st[t]===-2){cur=null;continue}
    const x=st[t]>=0?st[t]:at[t]-1,w=own[x],k=x-first[w];
    if(!cur||cur.w!==w||k<cur.k){cur={w,a:t,b:t+1,k,lc:new Float32Array(W[w].length),tc:new Int32Array(W[w].length).fill(-1)};R.push(cur)}
    cur.b=t+1;cur.k=k;if(cur.tc[k]<0)cur.tc[k]=t;cur.lc[k]+=Math.max(0,best[t]-(st[t]>=0?X[x][t]:sil[t]))}
  const fills=[];for(let t=0,a=-1;t<=T;t++){if(t<T&&st[t]===-2){if(a<0)a=t}else if(a>=0){let h=0;for(let u=a;u<t;u++)if(best[u]>sil[u]+.5)h++;if(h>2)fills.push([a,t,at[a],h]);a=-1}}
  return{R,W,score:v/T,fills}}
/* when each reading of a word starts, in seconds: letters are recognised ~0.2 s after they begin, so go back to where the sound
   rises - never before the previous word's last letter */
function quiet(e){const so=Float32Array.from(e).sort(),q=p=>so[Math.min(so.length-1,Math.floor(p*so.length))]||0;return Math.max(Math.min(q(.08)*2.2,q(.75)*.3),q(.75)*.09)}
/* frames where the voice stops for a moment */
function pauses(e){const thr=quiet(e),n=e.length,o=new Uint8Array(n);let q=0;for(let t=n-1;t>=0;t--){q=e[t]<thr?q+1:0;if(q>=5)for(let u=t;u>=0&&u>t-3;u--)o[u]=1}return o}
function starts(R,e){const thr=quiet(e);
  return R.map((r,i)=>{const f=r.tc.find(t=>t>=0)??r.a,pv=i?Math.max(...R[i-1].tc,R[i-1].a):-1,lo=Math.max(pv+1,f-14);
    let quiet=-1;for(let t=f-1;t>=lo;t--)if(e[t]<thr){quiet=t;break}
    if(quiet>=0)return Math.max(0,quiet+1)/FPS;               /* after a silence: where the voice comes back */
    let b=Math.max(lo,f-5),m=1/0;for(let t=Math.max(lo,f-8);t<=f-2;t++){const c=e[t]*(1+.05*Math.abs(t-(f-5)));if(c<m){m=c;b=t}}
    return Math.max(0,(Math.max(lo,f-5)*.5+b*.5))/FPS})}
/* the verdict: word events for the highlight, and the words to listen to again (1: sounds different, 2: not heard) */
const LIMIT=6;
function judge(r,e,T,nw){const st=starts(r.R,e),ev=[],last=new Array(nw).fill(null);
  r.R.forEach((q,i)=>{const k=q.w-r.np;if(k<0)return;ev.push([Math.round(st[i]*100)/100,k]);
    const nx=r.R[i+1],pause=!nx||nx.a-q.b>=6,w=r.W[q.w];let n=q.lc.length;if(pause)while(n>1&&VOW[w[n-1]])n--;   /* the last vowel is dropped when stopping */
    let c=0;for(let j=0;j<n;j++)c+=q.lc[j];last[k]=c});
  const bad={};let nb=0;for(let k=0;k<nw;k++){const voc=r.W[k+r.np].some(t=>VOW[t]),v=!voc?0:last[k]===null?2:last[k]>LIMIT?1:0;   /* الم، يس: letter names, not checked */
    if(v){bad[k]=v;nb++}}
  const c=[];for(const v of ev)if(!c.length||c[c.length-1][1]!==v[1]||v[0]-c[c.length-1][0]>.3)c.push(v);
  return{v:1,n:nw,ev:c,bad,clear:nb<=Math.max(1,nw*.6)&&c.length>0,extra:r.fills.filter(f=>f[3]>8).length,pre:r.np}}
function greedy(lp,a,b){let o=[],pr=-1;for(let t=a;t<b;t++){let k=0,m=-1e9;for(let j=0;j<63;j++)if(lp[t*63+j]>m){m=lp[t*63+j];k=j}if(k!==pr&&k!==BL)o.push(k);pr=k}return o}
root.ASR={FPS,spell,VOW,reduce,mel,energy,words,toks,align,quiet,pauses,starts,judge,greedy,VOC,ID,str:a=>a.map(i=>VOC[i]).join("")};
})(typeof self!=="undefined"?self:globalThis);
if(typeof module!=="undefined")module.exports=(typeof self!=="undefined"?self:globalThis).ASR;
