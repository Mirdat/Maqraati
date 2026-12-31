/* the words of every ayah in the listener's letters: node tokens.js out.json */
const fs=require("fs"),A=require("../../asr/core.js"),Q=require("../../quran.json").t,SOFT=new Set([..."ـْۣ۪ۭٓۜ۟۠ۢ۫۬ "].map(c=>A.ID[c]).filter(v=>v!==undefined));
fs.writeFileSync(process.argv[2],JSON.stringify({Q,V:A.VOC,vow:[..."ًٌٍَُِ"].map(c=>A.ID[c]),K:Q.map(s=>s.map(t=>A.words(t).map(w=>{const r=w.filter(k=>!SOFT.has(k));return r.length?r:w})))}));
