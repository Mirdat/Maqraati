/* The app's own listener (asr/core.js) in Node, on recitations from the net:  node hear.js <model.onnx> <fb.bin> <jobs.json> <out.jsonl>
   a job: {u: address or file, s, a, name, cut: [[from, to] seconds of u, or {u, from, to}] put together} */
"use strict";
const fs=require("fs"),path=require("path"),{spawnSync}=require("child_process"),ort=require("onnxruntime-node"),ASR=require("../../asr/core.js"),Q=require("../../quran.json").t;
const[,,MODEL,FB,JOBS,OUT]=process.argv,sleep=t=>new Promise(r=>setTimeout(r,t)),mem=new Map();
async function get(u){if(!/^http/.test(u))return fs.readFileSync(u);for(let i=0;;i++)try{const r=await fetch(u,{headers:{"User-Agent":"Mozilla/5.0"}});if(!r.ok)throw new Error("HTTP "+r.status);return Buffer.from(await r.arrayBuffer())}catch(e){if(i>4||/40[34]/.test(e.message))throw e;await sleep(2000*(i+1))}}
async function pcm(u){if(mem.has(u))return mem.get(u);const r=spawnSync("ffmpeg",["-loglevel","error","-i","-","-ac","1","-ar","16000","-f","f32le","-"],{input:await get(u),maxBuffer:1<<30});const b=r.stdout,x=new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+(b.length&~3)));mem.set(u,x);if(mem.size>40)mem.delete(mem.keys().next().value);return x}
async function model(){const f=fs.readFileSync(FB),fb=new Float32Array(f.buffer.slice(f.byteOffset,f.byteOffset+f.length)),sess=await ort.InferenceSession.create(MODEL,{intraOpNumThreads:+process.env.TH||4,extra:{session:{x64quantprecision:"1"}}})      /* without it, int8 sums overflow on processors without VNNI, and nothing is heard; the browser's code has no such limit */;
  const run=async x=>{const{M,T}=ASR.mel(x,fb),r=(await sess.run({features:new ort.Tensor("float32",M,[1,80,T]),lengths:new ort.Tensor("int64",BigInt64Array.from([BigInt(T)]),[1])})).log_probs;return{d:r.data,T:r.dims[1]}};
  return run}
const bare=t=>t.replace(/[^\u0621-\u064A\u0671]/g,"").replace(/[ٱأإآا\u0670]/g,"").replace(/ى/g,"ي").replace(/ئ|ؤ|ء/g,"").replace(/ة/g,"ه");let IX=null;
function where(t){if(!IX){IX={};Q.forEach((S,s)=>S.forEach((x,a)=>{const k=bare(x);if(!IX[k])IX[k]=[s+1,a+1]}))}return IX[bare(t)]}
module.exports={ASR,Q,pcm,model,get};
if(require.main===module)(async()=>{const run=await model();
  const J=JSON.parse(fs.readFileSync(JOBS)),o=fs.openSync(OUT,"w");let n=0,sec=0,t0=Date.now(),words=0,tm=0;
  for(const j of J)try{let x;if(!j.s){const w=where(j.aya);if(!w)throw new Error("no such ayah: "+j.aya);[j.s,j.a]=w}if(j.cut){const p=[];for(const c of j.cut){const y=await pcm(c.u||j.u);p.push(y.subarray(Math.round(c.from*16000),c.to==null?y.length:Math.round(c.to*16000)))}const N=p.reduce((a,b)=>a+b.length,0);x=new Float32Array(N);let i=0;p.forEach(y=>{x.set(y,i);i+=y.length})}else x=await pcm(j.u);
      if(x.length<3200)throw new Error("empty");sec+=x.length/16000;const t1=Date.now(),r=await ASR.listen(x,Q[j.s-1][j.a-1],j.s,j.a,run,{dbg:true});tm+=Date.now()-t1;
      const near=(all,lim)=>{const o={};for(const k in all){const L=Object.entries(all[k].out).filter(e=>e[1]>lim).sort((a,b)=>b[1]-a[1]).slice(0,8).map(([k,v])=>[k,Math.round(v*100)/100]);if(L.length||all[k].lc>10)o[k]=[Math.round(all[k].lc*10)/10,all[k].stop?1:0,L]}return o};words+=r.n;
      const top={};for(const k in r.all){const b={};for(const[c,v]of Object.entries(r.all[k].out)){const y=c.split("|")[0];if(!(b[y]>=v))b[y]=Math.round(v*10)/10}top[k]=b}
      fs.writeSync(o,JSON.stringify({name:j.name,s:j.s,a:j.a,w:j.w,kind:j.kind,put:j.put,lab:j.lab,n:r.n,T:r.T,score:Math.round(r.score*1000)/1000,clear:r.clear,ev:j.ev?r.ev:undefined,R:j.ev?r.R.map(q=>[q.w,q.a,q.b]):undefined,fills:r.fills.length?r.fills:undefined,first:r.first,again:r.again.map(([p,q,all,bad])=>[p,q,near(all,-1),bad]),near:near(r.all,-1),top:j.top?top:undefined,bad:r.bad,heard:Object.keys(r.first).length||j.top?r.heard:undefined})+"\n");
      if(++n%50===0)console.log(n,"of",J.length,(sec/3600).toFixed(2),"h of sound",((Date.now()-t0)/1000).toFixed(0),"s,",(sec*1000/tm).toFixed(1),"times as fast as it is read")}catch(e){console.log("bad",j.name,j.u,String(e&&e.message||e).slice(0,160))}
  fs.closeSync(o);console.log("done",n,"recordings",words,"words",(sec/3600).toFixed(2),"h in",((Date.now()-t0)/1000).toFixed(0),"s; hearing alone",(sec*1000/tm).toFixed(1),"x")})();
