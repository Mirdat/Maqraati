/* Runs the recitation listener off the main thread. The model is downloaded once (in parts, checked) and kept on the phone. */
importScripts("ort-1.24.2/ort.wasm.min.js","ph.js","core.js");
const CACHE="maqrati-asr",REV="73b29eb9dd5a4cce4d2f879edcddc4145d38ccac",SIZE=133349233,PART=45000000,N=Math.ceil(SIZE/PART),
  SHA="e69b0713f6047565821002587c1c82091fae76f196070b96aa2e61e81d1bd3c9",
  URLS=Array.from({length:N},(_,i)=>`https://raw.githubusercontent.com/Mirdat/Maqraati/${REV}/model.onnx.0${i}`),
  OWN=["ort-1.24.2/ort.wasm.min.js","ort-1.24.2/ort-wasm-simd-threaded.mjs","ort-1.24.2/ort-wasm-simd-threaded.wasm"];
let sess=null,fb=null;
async function model(dl){const c=await caches.open(CACHE);
  if(dl)for(const r of await c.keys())if(/model\.onnx\.0\d$/.test(r.url)&&!r.url.includes(REV))await c.delete(r);      /* the older model: its room first */
  const out=new Uint8Array(SIZE);let got=0;
  for(let i=0;i<N;i++){let r=await c.match(URLS[i]);
    if(!r){if(!dl)throw new Error("nomodel");
      const net=await fetch(self.ASR_BASE?self.ASR_BASE+i:URLS[i]);if(!net.ok)throw new Error("HTTP "+net.status);
      const want=Math.min(PART,SIZE-i*PART),buf=new Uint8Array(want),rd=net.body.getReader();let n=0,last=0;
      for(;;){const{done,value}=await rd.read();if(done)break;if(n+value.length>want)throw new Error("size");buf.set(value,n);n+=value.length;if(n-last>5e5){last=n;postMessage({t:"dl",p:(got+n)/SIZE})}}
      if(n!==want)throw new Error("size");
      await c.put(URLS[i],new Response(buf,{headers:{"Content-Type":"application/octet-stream"}}));out.set(buf,i*PART)}
    else out.set(new Uint8Array(await r.arrayBuffer()),i*PART);
    got=Math.min(SIZE,(i+1)*PART);if(dl)postMessage({t:"dl",p:got/SIZE})}
  if(dl){const h=[...new Uint8Array(await crypto.subtle.digest("SHA-256",out))].map(x=>x.toString(16).padStart(2,"0")).join("");
    if(h!==SHA){for(const u of URLS)await c.delete(u);throw new Error("checksum")}
    for(const f of OWN){const u=new URL(f,location.href).href;try{const r=await fetch(u);if(r.ok)await c.put(u,r)}catch(e){}}}
  return out}
async function load(dl){if(sess)return;const m=await model(dl);
  ort.env.wasm.numThreads=1;ort.env.wasm.wasmPaths=new URL("ort-1.24.2/",location.href).href;
  sess=await ort.InferenceSession.create(m,{executionProviders:["wasm"],graphOptimizationLevel:"all"});
  fb=new Float32Array(await(await fetch("fb.bin")).arrayBuffer())}
/* the model on a piece of sound: log-probabilities of its 44 sounds, 25 times a second */
const run=async x=>{const{M,T}=ASR.mel(x,fb),r=(await sess.run({features:new ort.Tensor("float32",M,[1,80,T]),lengths:new ort.Tensor("int64",BigInt64Array.from([BigInt(T)]),[1])})).log_probs;return{d:r.data,T:r.dims[1]}};
onmessage=async e=>{const m=e.data;try{
  if(m.t==="load"){await load(m.dl);return postMessage({t:"ready"})}
  if(m.t==="go"){await load(false);const t=Date.now(),r=await ASR.listen(m.x,m.text,m.s,m.a,run,self.DBG?{dbg:true}:{});if(self.DBG){r.ms=Date.now()-t;delete r.all;delete r.again}return postMessage({t:"res",id:m.id,r})}
}catch(err){postMessage({t:"err",id:m.id,m:String(err&&err.message||err)})}};
