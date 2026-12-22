/* Runs the recitation listener off the main thread. The model is downloaded once (three parts, checked) and kept on the phone. */
importScripts("ort-1.24.2/ort.wasm.min.js","core.js");
const CACHE="maqrati-asr",REV="c5bac6e2f3c323f49d4fe27fe6c3cc6f89f1c3ae",SIZE=131639144,PART=45000000,
  SHA="f4c0951e9bbdd30d1b41e4c0a143f6a895d2207e7b82445144d6bd04e950e5c3",
  URLS=[0,1,2].map(i=>`https://raw.githubusercontent.com/Mirdat/Maqraati/${REV}/model.onnx.0${i}`),
  OWN=["ort-1.24.2/ort.wasm.min.js","ort-1.24.2/ort-wasm-simd-threaded.mjs","ort-1.24.2/ort-wasm-simd-threaded.wasm"];
let sess=null,fb=null;
async function model(dl){const c=await caches.open(CACHE),out=new Uint8Array(SIZE);let got=0;
  for(let i=0;i<3;i++){let r=await c.match(URLS[i]);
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
async function probs(x){const{M,T}=ASR.mel(x,fb);
  const r=await sess.run({features:new ort.Tensor("float32",M,[1,80,T]),lengths:new ort.Tensor("int64",BigInt64Array.from([BigInt(T)]),[1])});
  const o=r.log_probs,out={d:o.data,T:o.dims[1]};return out}
/* long recordings are heard in windows of 40 s that overlap by 4 s on each side */
async function hear(x){const SR=16000,T=Math.floor(x.length/640);if(x.length<=48*SR){const r=await probs(x);return{lp:r.d,T:Math.min(T,r.T)}}
  const lp=new Float32Array(T*63).fill(-12);for(let f=0;f<T;f++)lp[f*63+62]=0;const HOP=32*25,CTX=4*25;
  for(let a=0;a<T;a+=HOP){const s=Math.max(0,a-CTX),e=Math.min(T,a+HOP+CTX),r=await probs(x.subarray(s*640,Math.min(x.length,e*640))),b=Math.min(T,a+HOP,s+r.T);lp.set(r.d.subarray((a-s)*63,(b-s)*63),a*63)}
  return{lp,T}}
/* When a reader stops and goes back, the model tends to write the passage only once and stays silent over the other reading.
   So every stretch between two pauses that has a voice but (almost) no letters is heard again by itself. */
async function again(x,h){const e=ASR.energy(x),T=Math.min(h.T,e.length),thr=ASR.quiet(e),seg=[];let a=-1,q=0;
  for(let t=0;t<T;t++){if(e[t]>=thr){if(a<0)a=t;q=0}else if(a>=0&&++q>=7){seg.push([a,t-q+1]);a=-1;q=0}}if(a>=0)seg.push([a,T]);
  let n=0;for(const[s,b]of seg){let v=0;for(let t=s;t<b;t++)if(e[t]>=thr)v++;const have=ASR.greedy(h.lp,Math.max(0,s-3),Math.min(T,b+3)).length;
    if(v<20||have>=v/25*3.4||b-s>1100)continue;
    const p=Math.max(0,s-8),z=Math.min(T,b+8),r=await probs(x.slice(p*640,z*640)),m=Math.min(r.T,z-p);if(ASR.greedy(r.d,0,m).length<have+3)continue;
    const f=Math.max(p,s-4),g=Math.min(p+m,b+5);h.lp.set(r.d.subarray((f-p)*63,(g-p)*63),f*63);n++}
  return n}
const PRE={ist:"أَعُوذُ بِٱللَّهِ مِنَ ٱلشَّيۡطَٰنِ ٱلرَّجِيمِ",bas:"بِسۡمِ ٱللَّهِ ٱلرَّحۡمَٰنِ ٱلرَّحِيمِ"};
function check(lp,T,x,text,s,a){const W=ASR.words(text),opts=[[]],pause=ASR.pauses(ASR.energy(x));
  if(a===1||T>75){const I=ASR.words(PRE.ist),B=ASR.words(PRE.bas);opts.push(I);if(a===1&&s!==1&&s!==9)opts.push(B,I.concat(B))}   /* the reader may open with these */
  let best=null;for(const p of opts){const r=ASR.align(lp,T,p.concat(W),{pause});r.np=p.length;r.tot=r.score*T-(p.length?4:0);if(!best||r.tot>best.tot)best=r}
  const j=ASR.judge(best,ASR.energy(x),T,W.length);j.heard=ASR.str(ASR.greedy(lp,0,T)).trim();if(typeof self!=='undefined'&&self.DBG)j.dbg={T,fills:best.fills,R:best.R.slice(0,12).map(q=>[q.w,q.a,q.b]),bad:Object.keys(j.bad).map(k=>{const q=best.R.filter(q=>q.w===+k+best.np).pop();return q?[+k,ASR.str(best.W[q.w]),[...q.lc].map(v=>+v.toFixed(1)).join(" "),q.a,q.b,ASR.str(ASR.greedy(lp,Math.max(0,q.a-3),T>q.b+12?q.b+12:T))]:[+k,"-",ASR.str(ASR.greedy(lp,Math.max(0,T-60),T))]})};return j}
/* a word is only marked if it also sounds wrong when its part of the recording is heard by itself */
async function confirm(x,h,text,r){const W=ASR.words(text),nw=W.length,ks=Object.keys(r.bad).map(Number);if(!r.clear||!ks.length)return 0;let n=0;
  const lastAt=k=>{for(let i=r.ev.length-1;i>=0;i--)if(r.ev[i][1]===k)return i;return -1};
  for(let i=0;i<ks.length&&n<8;){let a=ks[i],b=a;while(i+1<ks.length&&ks[i+1]<=b+2)b=ks[++i];i++;
    let p=a-1,z=b+1;while(p>0&&r.bad[p])p--;while(z<nw-1&&r.bad[z])z++;p=Math.max(0,p-1);z=Math.min(nw-1,z+1);
    const ip=lastAt(p),iz=lastAt(z),t0=ip<0?0:Math.max(0,r.ev[ip][0]-.3);let t1=h.T/25;if(iz>=0&&iz+1<r.ev.length)t1=Math.min(t1,r.ev[iz+1][0]+.15);if(t1-t0<.8||t1-t0>32||iz>=0&&ip>iz)continue;
    const cx=x.slice(Math.floor(t0*25)*640,Math.floor(t1*25)*640),q=await probs(cx),e=ASR.energy(cx),T=Math.min(q.T,e.length),al=ASR.align(q.d,T,W.slice(p,z+1),{pause:ASR.pauses(e)});al.np=0;n++;
    const j=ASR.judge(al,e,T,z-p+1);for(let k=a;k<=b;k++)if(r.bad[k]&&!j.bad[k-p])delete r.bad[k]}
  return n}
onmessage=async e=>{const m=e.data;try{
  if(m.t==="has"){const c=await caches.open(CACHE);let n=0;for(const u of URLS)if(await c.match(u))n++;return postMessage({t:"has",n})}
  if(m.t==="load"){await load(m.dl);return postMessage({t:"ready"})}
  if(m.t==="go"){await load(false);const h=await hear(m.x);h.lp=Float32Array.from(h.lp);const n=await again(m.x,h),r=check(h.lp,h.T,m.x,m.text,m.s,m.a);if(self.DBG){r.dbg.again=n;r.dbg.first=Object.assign({},r.bad)}await confirm(m.x,h,m.text,r);return postMessage({t:"res",id:m.id,r})}
}catch(err){postMessage({t:"err",id:m.id,m:String(err&&err.message||err)})}};
