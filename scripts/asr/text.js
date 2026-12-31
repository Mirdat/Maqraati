/* made mistakes without cutting sound: a right recitation is held against a text in which one letter or vowel is another one; the listener should find that place
     node text.js <model.onnx> <fb.bin> "<reciter>:<ayahs>:<changes per ayah>:<seed>" <out.jsonl> */
"use strict";
const fs=require("fs"),{ASR,Q,pcm,model}=require("./hear.js"),PH=ASR.PH,[,,,,SPEC,OUT]=process.argv,[REC,NA,NC,SEED]=SPEC.split(":");
let seed=+SEED||1;const rnd=()=>(seed=seed*16807%2147483647)/2147483647,pick=l=>l[Math.floor(rnd()*l.length)],p3=x=>String(x).padStart(3,"0"),SHORT="َُِ",LONG="اۥۦ",LOF={"َ":"ا","ُ":"ۥ","ِ":"ۦ"};
const NEAR={"ح":"هخع","ه":"حء","خ":"حغق","ع":"ءحغ","ء":"عه","س":"صثز","ص":"سز","ث":"سذ","ش":"س","ت":"طد","ط":"تد","د":"تض","ض":"دظ","ذ":"زظد","ز":"ذس","ظ":"ذضز","ق":"كغ","ك":"ق","غ":"خق","ل":"نر","ن":"لم","ر":"ل","ب":"مف","م":"بن","ف":"بث","ج":"د","و":"ف","ي":"ج"};
let chg=null;const orig=PH.ayah;PH.ayah=(t,s,a)=>{const A=orig(t,s,a);if(chg&&chg.s===s&&chg.a===a){const w=A.word;A.word=(k,b,e)=>{const o=w(k,b,e);return k===chg.k?chg.f(o):o}}return A};
/* the units of the letter j with the sign x; the same change in all the forms of the word */
const is=(u,c)=>u[4]===c.j&&u[0]===c.x;
const MAKE={near:(c,to)=>o=>o.map(u=>is(u,c)?[to,u[1],"",u[3],u[4],u[5]]:u),vowel:(c,to)=>o=>o.map(u=>is(u,c)?[to,u[1],"",u[3],u[4],u[5]]:u),
  shadda:c=>o=>o.map(u=>is(u,c)?[u[0],u[1]?0:1,u[2],u[3],u[4],u[5]]:u),
  /* the text has a long vowel where a short one is read, and the other way round */
  short:c=>o=>{const r=[];o.forEach(u=>{r.push(u);if(is(u,c))r.push([LOF[u[0]],2,"",0,u[4]])});return r},long:c=>o=>o.filter(u=>!is(u,c)),
  /* the text has one more letter with a vowel */
  drop:(c,to)=>o=>{const r=[];o.forEach(u=>{if(is(u,c))r.push([to,0,"",0,u[4]],["َ",0,"",0,u[4]]);r.push(u)});return r}};
(async()=>{const run=await model(),o=fs.openSync(OUT,"w");let n=0,done=0,t0=Date.now();const all=[];Q.forEach((S,s)=>S.forEach((t,a)=>{const w=t.split(" ").length;if(w>3&&w<22)all.push([s+1,a+1])}));
  while(n<+NA&&done++<+NA*3){const[s,a]=pick(all);let x;try{x=await pcm(`https://everyayah.com/data/${REC}/${p3(s)}${p3(a)}.mp3`)}catch(e){continue}if(x.length>16000*40)continue;
    let big=0,mem=null;const go=async y=>{if(y.length<big)return run(y);if(!mem){mem=await run(y);big=y.length}return mem};chg=null;
    const r0=await ASR.listen(x,Q[s-1][a-1],s,a,go,{dbg:true});if(Object.keys(r0.first).length||r0.pre)continue;n++;const A=orig(Q[s-1][a-1],s,a);
    for(let i=0;i<+NC;i++){const kind=pick(["near","near","vowel","vowel","shadda","short","long","drop"]),k=Math.floor(rnd()*A.n);if(A.names(k))continue;const ev=r0.R.filter(q=>q[0]===k||q.w===k),q=ev[ev.length-1],ix=r0.R.indexOf(q),nx=r0.R[ix+1],pv=r0.R[ix-1],stop=!nx||nx.a-q.b>=3,begin=!pv||q.a-pv.b>=4;
      const g=A.word(k,begin,stop),C=g.map((u,i)=>({u,i})).filter(({u,i})=>!u[3]&&!u[2]&&!u[5]&&(kind==="near"?NEAR[u[0]]&&!(g[i+1]&&u[0]===g[i+1][0]):kind==="vowel"?SHORT.includes(u[0])&&!(g[i+1]&&g[i+1][0]===LOF[u[0]]):kind==="shadda"?NEAR[u[0]]&&u[0]!=="ء"&&!(i===0&&begin&&!u[1])&&!(g[i+1]&&!SHORT.includes(g[i+1][0]))&&(u[1]||i>1&&SHORT.includes((g[i-1]||[""])[0])):
          kind==="short"?SHORT.includes(u[0])&&!(g[i+1]&&g[i+1][0]===LOF[u[0]])&&i<g.length-1:kind==="long"?LONG.includes(u[0])&&i<g.length-1:NEAR[u[0]]&&i>0&&!u[1]&&SHORT.includes((g[i-1]||[""])[0])));
      if(!C.length)continue;const{u,i:at}=pick(C),to=kind==="near"?pick([...NEAR[u[0]]]):kind==="vowel"?pick([...SHORT].filter(v=>v!==u[0])):kind==="drop"?pick([..."بتجدرسعفقكلمن"].filter(v=>v!==u[0]&&v!==(g[at-2]||[""])[0])):"";
      chg={s,a,k,f:MAKE[kind]({j:u[4],x:u[0]},to)};const r=await ASR.listen(x,Q[s-1][a-1],s,a,go,{dbg:true}),z=r.all[k],top=z?Object.entries(z.out).sort((p,q)=>q[1]-p[1]).slice(0,5).map(([c,v])=>[c,+v.toFixed(1)]):null;
      fs.writeSync(o,JSON.stringify({rec:REC,s,a,k,kind,x:u[0],to,pos:at===0?"first":at>=g.length-1?"last":"inner",stop,begin,g:g.map(u=>u[0]+(u[1]||"")).join(""),at,top,lc:z&&+z.lc.toFixed(1),first:!!r.first[k],bad:r.bad[k]||null,other:Object.keys(r.bad).filter(j=>+j!==k).map(j=>[+j-k,r.bad[j][0].slice(1)]),clear:r.clear})+"\n")}
    if(n%10===0)console.log(REC,n,"ayahs",((Date.now()-t0)/1000).toFixed(0),"s")}
  fs.closeSync(o)})();
