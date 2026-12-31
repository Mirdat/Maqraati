/* job lists for hear.js:  node jobs.js "imam:<folder on everyayah>:<n>/<of>" out.json      all ayahs, every <of>-th from <n> */
"use strict";
const fs=require("fs"),Q=require("../../quran.json").t,[,,SPEC,OUT]=process.argv,[kind,rec,part]=SPEC.split(":"),[n,of]=part.split("/").map(Number),J=[],p3=x=>String(x).padStart(3,"0");let i=0;
if(kind==="imam")Q.forEach((S,s)=>S.forEach((t,a)=>{if(i++%of===n)J.push({u:`https://everyayah.com/data/${rec}/${p3(s+1)}${p3(a+1)}.mp3`,s:s+1,a:a+1,name:`${rec}_${s+1}_${a+1}`})}));
fs.writeFileSync(OUT,JSON.stringify(J));console.log(J.length,"jobs");
