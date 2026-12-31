/* made mistakes: in the recitation of an ayah one word is replaced by another word of the same reciter that differs in one sound, or ("same") in none
     node splice.js <model.onnx> <fb.bin> "<reciter>:<how many of each kind>:<seed>" <out.jsonl> */
"use strict";
const fs=require("fs"),{ASR,Q,pcm,model}=require("./hear.js"),PH=ASR.PH,[,,,,SPEC,OUT]=process.argv,[REC,NN,SEED]=SPEC.split(":");
let seed=+SEED||1;const rnd=()=>(seed=seed*16807%2147483647)/2147483647,pick=l=>l[Math.floor(rnd()*l.length)],p3=x=>String(x).padStart(3,"0"),SHORT="َُِ",LONG="اۥۦ";
/* the words inside ayahs whose sounds do not depend on their neighbours */
const at=new Map();Q.forEach((S,s)=>S.forEach((t,a)=>{const A=PH.ayah(t,s+1,a+1);if(A.n>26||A.n<4)return;for(let k=1;k<A.n-1;k++){if(A.W[k][0]==="ٱ"||A.W[k+1][0]==="ٱ"||/[ۖۗۘۙۚۛ]/.test(A.W[k-1]+A.W[k]))continue;
  const g=A.word(k,false,false);if(g.length<3||g.length>14||g.some(u=>u[3]||u[2]))continue;const p=A.word(k-1,false,false);if(p.length&&(p[p.length-1][3]||p[p.length-1][2]))continue;const key=g.map(u=>u[0]+u[1]).join(" ");if(!at.has(key))at.set(key,[]);at.get(key).push([s+1,a+1,k])}}));
const NEAR=["حهخعء","سصثش","تطدض","ذزظضد","قكغخ","لنر","بمف"];
const near=new Map(),G={near:[],letter:[],vowel:[],end:[],long:[],short:[],shadda:[],drop:[],same:[]};
for(const k of at.keys()){const w=k.split(" ");w.forEach((u,i)=>{const z=w.slice(0,i).concat("*",w.slice(i+1)).join(" ");if(!near.has(z))near.set(z,[]);near.get(z).push([k,i])});if(at.get(k).length>1)G.same.push([k,k,-1])}
for(const l of near.values())for(const[x,i]of l)for(const[y,j]of l){if(x===y||i!==j)continue;const a=x.split(" ")[i],b=y.split(" ")[i],last=i===x.split(" ").length-1;if(a[0]===b[0])G.shadda.push([x,y,i]);else if(SHORT.includes(a[0])&&SHORT.includes(b[0]))G[last?"end":"vowel"].push([x,y,i]);else if(!(SHORT+LONG).includes(a[0])&&!(SHORT+LONG).includes(b[0]))G[NEAR.some(g=>g.includes(a[0])&&g.includes(b[0]))?"near":"letter"].push([x,y,i])}
for(const k of at.keys()){const w=k.split(" ");w.forEach((u,i)=>{const z=w.slice(0,i).concat(w.slice(i+1)).join(" ");if(!at.has(z))return;if(LONG.includes(u[0])){G.short.push([k,z,i]);G.long.push([z,k,i])}else if(!SHORT.includes(u[0]))G.drop.push([k,z,i])})}
console.log(Object.entries(G).map(([k,v])=>k+" "+v.length).join(", "));
(async()=>{const run=await model(),o=fs.openSync(OUT,"w"),mem=new Map(),C={};
  async function ayah(s,a){const id=s+":"+a;if(!mem.has(id))mem.set(id,(async()=>{const x=await pcm(`https://everyayah.com/data/${REC}/${p3(s)}${p3(a)}.mp3`);if(x.length>16000*45)return null;const r=await ASR.listen(x,Q[s-1][a-1],s,a,run,{dbg:true});if(Object.keys(r.first).length||r.R.length!==r.n||r.ev.length!==r.n||r.pre)return null;return{x,r}})().catch(()=>null));return mem.get(id)}
  /* where a word begins: the quietest place near the start that the app itself finds for it */
  const cut=(z,k)=>{const at0=z.r.ev[k][0]*16000,a=Math.max(0,Math.round(at0-1600)),b=Math.min(z.x.length,Math.round(at0+960)),W=40;let m=1/0,at=a;for(let i=a;i<b;i+=W){let e=0;for(let j=i-160;j<i+160;j++)e+=(z.x[j]||0)**2;e=Math.sqrt(e)*(1+.5*Math.abs(i-at0)/1600);if(e<m){m=e;at=i}}return at};
  for(const kind of Object.keys(G)){let n=0,t=0;while(n<+NN&&t++<+NN*12&&G[kind].length){const[x,y,i]=pick(G[kind]),A=pick(at.get(x)),B=pick(at.get(y));if(A.join()===B.join())continue;const p=await ayah(A[0],A[1]),q=await ayah(B[0],B[1]);if(!p||!q)continue;
      const a0=cut(p,A[2]),a1=cut(p,A[2]+1),b0=cut(q,B[2]),b1=cut(q,B[2]+1);if(b1-b0<2400||a1-a0<2400)continue;
      const rms=(z,a,b)=>{let e=0;for(let j=a;j<b;j++)e+=z[j]*z[j];return Math.sqrt(e/(b-a))},g=Math.min(3,Math.max(.3,rms(p.x,a0,a1)/rms(q.x,b0,b1))),F=160,w=new Float32Array(p.x.length-(a1-a0)+(b1-b0));
      w.set(p.x.subarray(0,a0));for(let j=0;j<b1-b0;j++)w[a0+j]=q.x[b0+j]*g;w.set(p.x.subarray(a1),a0+b1-b0);      /* joined with short cross-fades */
      for(let j=0;j<F;j++){const f=j/F;w[a0+j]=w[a0+j]*f+(p.x[a0+j]||0)*(1-f);const e=a0+b1-b0-F+j;w[e]=w[e]*(1-f)+(p.x[a1-F+j]||0)*f}
      if(process.env.SAVE){const h=Buffer.alloc(44+w.length*2);h.write("RIFF",0);h.writeUInt32LE(36+w.length*2,4);h.write("WAVEfmt ",8);h.writeUInt32LE(16,16);h.writeUInt16LE(1,20);h.writeUInt16LE(1,22);h.writeUInt32LE(16000,24);h.writeUInt32LE(32000,28);h.writeUInt16LE(2,32);h.writeUInt16LE(16,34);h.write("data",36);h.writeUInt32LE(w.length*2,40);for(let j=0;j<w.length;j++)h.writeInt16LE(Math.max(-32768,Math.min(32767,Math.round(w[j]*32767))),44+j*2);
        fs.writeFileSync(`${process.env.SAVE}/${p3(A[0])}_${p3(A[1])}_${kind}_${A[2]}.wav`,h)}
      const r=await ASR.listen(w,Q[A[0]-1][A[1]-1],A[0],A[1],run,{dbg:true}),k=A[2],z=r.all[k],T=z?Object.entries(z.out).sort((u,v)=>v[1]-u[1]).slice(0,5).map(([c,v])=>[c,+v.toFixed(2)]):null;
      const ag=r.again.map(([p,q,all,bad])=>all[k-p]?Object.entries(all[k-p].out).sort((u,v)=>v[1]-u[1]).slice(0,3).map(([c,v])=>[c,+v.toFixed(2)]):null).filter(Boolean);
      fs.writeSync(o,JSON.stringify({kind,rec:REC,s:A[0],a:A[1],k,i,want:x,put:y,from:B,top:T,ag,lc:z&&+z.lc.toFixed(1),first:r.first,bad:r.bad,n:r.n,clear:r.clear})+"\n");n++}
    C[kind]=n+"/"+t}
  fs.closeSync(o);console.log(REC,C)})();
