/* Maqra'ati — the words of an ayah as the sounds that are heard when they are recited (Hafs), for the listener.
   word(k,b,e): word k when the reader begins with it (b) and stops after it (e). A sound: [sign, long, others that are as good, may be left out, where its letter stands in the word]
   signs: the consonants, َ ُ ِ, ا ۥ ۦ for the long vowels; long: 1 doubled (a shadda), 2 of any length. */
(function(root){"use strict";
const NAMES={"ا":"ءَلِف","ل":"لَام","م":"مِۦم","ص":"صَاد","ر":"رَا","ك":"كَاف","ه":"هَا","ي":"يَا","ى":"يَا","ع":"عَين","س":"سِۦن","ط":"طَا","ح":"حَا","ق":"قَاف","ن":"نُۥن"};
const CON="ءبتثجحخدذرزسشصضطظعغفقكلمنهوي",HAMZA={"أ":1,"إ":1,"ؤ":1,"ئ":1,"ء":1,"ٔ":1,"ٕ":1};
const HAR={"ٜ":"ِ","َ":"َ","ُ":"ُ","ِ":"ِ","ً":"َ","ٌ":"ُ","ٍ":"ِ","ٗ":"َ","ٞ":"ُ","ٖ":"ِ"},TAN="ًٌٍٖٗٞ",OPEN="ٖٗٞ";
const PAUSE=/[\u06D6-\u06DB\u06DD\u06DE\u06E9\u2009\u200A]/g,LETTER=/[\u0621-\u063A\u0641-\u064A\u0671]/;
/* a word taken apart: letters with their marks */
function parse(w){const o=[],C=w.replace(/ـ([^\u0621-\u064A\u0671ۥۦ]*?)[ٕٔ]/g,"\ue000$1\ue001");for(let p=0;p<C.length;p++){const c=C[p];if(c==="\ue001"||c.match(PAUSE))continue;
    if(c==="ـ")continue;
    if(c==="\ue000"){o.push({c:"ء",m:"",used:1,p});continue}
    if(c==="ٔ"||c==="ٕ"){const l=o[o.length-1];if(l&&!l.m&&(l.c==="ى"||l.c==="و"||l.c==="ا"||l.c==="ي")&&!l.used){l.c="ء";l.used=1;continue}o.push({c:"ء",m:"",used:1,p});continue}      /* a hamza above the line, or on its seat */
    if(LETTER.test(c)||c==="ۥ"||c==="ۦ"||c==="ۧ"||c==="ۨ"){o.push({c:HAMZA[c]?"ء":c,m:"",p});continue}
    if(c==="ٰ"&&o.length>1&&o[o.length-1].c==="ى"&&o[o.length-2].m.includes("ٜ")){o[o.length-1]={c:"ۦ",m:"ـ",p};continue}
    if(c==="ٰ"){const l=o[o.length-1];if(l&&(l.c==="ى"||l.c==="و")&&!l.m.replace(/[ٰٓ]/g,"")&&o.length>1&&/َ$/.test(o[o.length-2].m.replace(/[ّٓ]/g,""))){l.c="ا";continue}o.push({c:"ا",m:"",d:1,p});continue}      /* the small alif */
    if(o.length)o[o.length-1].m+=c}
  /* a hamza with the sign of a long vowel alone: it is read with a long a */
  for(let i=0;i<o.length;i++)if(o[i].c==="ء"&&o[i].m.replace(/[ٓۤ]/g,"")===""&&/[ٓۤ]/.test(o[i].m)&&!(o[i+1]&&o[i+1].c==="ا")){o[i].m="َ";o.splice(i+1,0,{c:"ا",m:"",p:o[i].p})}
  return o}
/* the name of Allah has a long a that is not written */
const ALLAH=/(?:[ٱا]ٓ?ل|(?:^|^[وف]َ|^أَ)لِ)لَه[َُِ](?:مَ)?$/;
const x2=c=>c==="و"?"ۥ":"ۦ";
const har=l=>{for(const c of l.m)if(HAR[c])return c;return ""},has=(l,c)=>!!l&&l.m.includes(c);
/* a word is only the names of letters */
const open_=(w,s,a,k)=>k===0&&a===1&&/^(?:الٓمٓ|الٓمٓصٓ|الٓر|الٓمٓر|كٓهيعٓصٓ|طه|طسٓمٓ|طسٓ|يسٓ|صٓ|حمٓ|قٓ|نٓ)$/.test(w.replace(PAUSE,""))||s===42&&a===2&&k===0;
/* text: the ayah in the spelling of the King Fahd Complex */
function ayah(text,s,a){const W=text.split(/\s+/).filter(t=>/[\u0621-\u064A\u0671]/.test(t)),P=W.map(parse),n=W.length;
  P.forEach(p=>{for(let i=0;i+1<p.length;i++)if(p[i].c==="س"&&p[i+1].c==="ء"&&/^لِيَسُ/.test(W[P.indexOf(p)]))p.splice(i+1,0,{c:"ۥ",m:"",p:p[i+1].p})});      /* 17:7: the long vowel before the hamza is not written in this text */
  const first=k=>{const p=P[k];return p&&p[0]};
  function word(k,b,e){const o=[];let i=0;const put=(x,l,alt,opt)=>o.push([x,l||0,alt||"",opt?1:0,at()]);let at=()=>P[k][Math.min(i,P[k].length-1)].p;
    if(open_(W[k],s,a,k)){const L=[],Z=[];[...W[k]].forEach((c,z)=>{if(NAMES[c]){L.push(c);Z.push(z)}});L.forEach((c,i)=>{at=()=>Z[i];const N=NAMES[c];for(let j=0;j<N.length;j++){const x=N[j],last=j===N.length-1,nx=L[i+1];
          /* names that run into each other: لام ميم, سين ميم; the last letter otherwise as it is */
          if(last&&(x==="م"&&nx==="م"||x==="ن"&&nx==="م")){put("م",2,"ن");continue}if(j===0&&i&&x==="م"&&/[مس]/.test(L[i-1]==="ل"||L[i-1]==="س"?"م":"")){continue}
          if(last&&x==="ن"&&nx){put("ن",0,"ں");continue}put(x,"اۥۦ".includes(x)?2:0)}});
      if(a===1&&s===3&&!e)put("َ",0,"",1);return o}
    const p=P[k],nx=!e&&k+1<n?first(k+1):null,allah=ALLAH.test(W[k].replace(PAUSE,"").replace(/[ّۤ]/g,""));
    const alone=l=>!har(l)&&!has(l,"ۡ")&&!has(l,"ْ")&&!has(l,"ّ");      /* a letter without any mark */
    /* the joining hamza */
    if(p[0].c==="ٱ"){if(b){let v="َ";if(!(p[1]&&p[1].c==="ل"&&(has(p[1],"ۡ")||alone(p[1])||has(p[1],"ّ")))||/^ٱلۡتَ|^ٱلۡتَقَ/.test(W[k])){let j=1,v3="";/* verbs and a few nouns: by the vowel of the third letter */const q=p.slice(1).filter(l=>l.c!=="ا"||l.m);let seen=0;for(const l of q){if(has(l,"ّ"))seen++;seen++;if(seen>=2&&har(l)){v3=HAR[har(l)];break}}v=v3==="ُ"&&!/^ٱ(?:مۡشُوا|قۡضُو|بۡنُوا|ئۡتُ|مۡضُوا|سۡمُ|مۡرُؤ|بۡنُ)/.test(W[k])?"ُ":"ِ"}
        put("ء");o[0].push(1);put(v,0,"");o[1].push(1);if(p[1]&&p[1].c==="ء"&&has(p[1],"ۡ")){i=1;put(v==="ُ"?"ۥ":"ۦ",2)}}      /* ٱئۡتُونِي, begun with: إيتوني */
      i=b&&o.length>2?2:1}      /* the last sign: not written, only said when beginning here */
    for(;i<p.length;i++){const l=p[i],c=l.c,h=har(l),nl=p[i+1],lastL=i===p.length-1,pv=o[o.length-1];
      if(has(l,"ْ")||has(l,"۠")&&!(e&&lastL))continue;      /* written, not read */
      if(has(l,"۠")&&e&&lastL){put("ا",2);continue}
      if(c==="ٱ"){/* inside a word after a prefix: nothing */continue}
      if(c==="ۥ"||c==="ۦ"||c==="ۧ"){const x=c==="ۥ"?"ۥ":"ۦ";
        if(h||has(l,"ّ")){put(x==="ۥ"?"و":"ي",has(l,"ّ")?1:0);if(h&&!(e&&lastL))put(HAR[h]);continue}
        if(lastL&&e&&P[k][i-1]&&P[k][i-1].c==="ه")  {continue}      /* the pronoun's vowel is not drawn out, and not read, when stopping */
        put(x,2,has(l,"ـ")?"ـا":"");continue}
      if(c==="ۨ"){put("ن",2,"ں");continue}
      if(c==="ا"||c==="ى"&&!h&&!has(l,"ۡ")&&!has(l,"ّ")&&pv&&(pv[0]==="َ")){      /* a long a; after an open tanween it is only its seat */
        if(pv&&pv.tan){if(e){o.pop();const t=o[o.length-1];if(t[0]==="ن")o.pop();put("ا",2)}continue}
        if(!pv||pv[0]!=="َ"){continue}
        put("ا",2);continue}
      if((c==="و"&&pv&&pv[0]==="ُ"||(c==="ي"||c==="ى")&&pv&&pv[0]==="ِ")&&!h&&!has(l,"ۡ")&&!has(l,"ّ")){put(c==="و"?"ۥ":"ۦ",2);continue}
      let x=c==="ى"?"ي":c==="ة"?(e&&lastL||e&&nl&&!p[i+2]&&nl.c==="ا"&&TAN.includes(h||"-")?"ه":"ت"):c;
      if(c==="ة"&&e&&lastL){put("ه");continue}
      if(!CON.includes(x))continue;
      const dbl=has(l,"ّ"),as=i===0&&dbl&&!b||false;let alt="";
      if((x==="ص")&&has(l,"ۜ"))alt="س";
      /* what is assimilated to the next letter */
      if(alone(l)&&!(lastL&&e)){let q=nl;if(q&&has(q,"ْ")&&i+2===p.length)q=null;if(!q&&nx)q=nx;      /* a silent alif between the two: عصوا وكانوا */
        if(x==="ن"){if(has(l,"ۢ")){put("م",2,"ن۾ں");continue}if(q&&"يو".includes(q.c==="ى"?"ي":q.c)){put(q.c==="ى"?"ي":q.c,2,"نں",1);continue}if(q&&has(q,"ّ")){put("ن",0,"ں",1);continue}put("ن",2,"ںم۾");continue}
        if(x==="م"&&q&&q.c==="ب"){put("م",2,"۾ںن");continue}
        if(q&&has(q,"ّ")&&q.c!=="ٱ"){if(q.c!==c&&!(x==="ل"&&p[i-1]&&p[i-1].c==="ٱ"||x==="ل"&&nl))put(x,0,"",1);continue}      /* it goes over into the doubled letter that follows; it may also be said as it is written, but not the lam of the article */
        if(!nl&&!nx){put(x);continue}
        if(x==="ط"||x==="ق"){put(x,0,x==="ق"?"ك":"ت",1);continue}
        put(x,0,"",0);continue}
      if(i===0&&dbl&&b){put(x,0,"",0);o[o.length-1].m=1}else put(x,dbl?1:0,alt);
      if(dbl&&(x==="ن"||x==="م"))o[o.length-1][2]="";
      if(!h)continue;
      if("َُِ".includes(h)&&(has(l,"ۢ")||has(l,"ۭ"))){const z=e&&(lastL||nl.c==="ا"&&p.length===i+2);if(z){if(h==="َ"&&c!=="ة"){put("َ");put("ا",2)}break}put(h);put("م",2,"ن۾ں");if(nl&&(nl.c==="ا"||nl.c==="ى"))i++;continue}
      const stop=e&&(lastL||!p.slice(i+1).some(y=>!(y.c==="ا"&&TAN.includes(h))&&!has(y,"ْ")&&!(y.c==="ى"&&TAN.includes(h))));
      if(TAN.includes(h)){const v=HAR[h];if(stop){if(v==="َ"&&c!=="ة"){put("َ");put("ا",2)}break}
        put(v);const f=nx;let t;
        if(has(l,"ۢ")||has(l,"ۭ")){put("م",2,"ن۾ں")}
        else if(f&&f.c==="ٱ"){put("ن");put("ِ",0,"",1)}
        else if(OPEN.includes(h)&&f){const y=f.c==="ى"?"ي":f.c;if("يو".includes(y))put(y,2,"نں",1);else if(has(f,"ّ"))put("ن",0,"ں",1);else put("ن",2,"ںم۾")}
        else put("ن",0,"ں");
        o[o.length-1].tan=1;if(nl&&(nl.c==="ا"||nl.c==="ى"))i++;continue}
      if(stop&&lastL)break;
      if(e){const r=p.slice(i+1);if(r.length&&(r.every(y=>has(y,"ْ"))||x==="ه"&&r.length===1&&(r[0].c==="ۥ"||r[0].c==="ۦ")))break}      /* a silent alif, or the drawn out vowel of the pronoun: not read when stopping */
      put(HAR[h],0,"");if(allah&&dbl&&c==="ل"&&h==="َ")put("ا",2)}
    /* stopping: و and ي after a fatha are held before the last letter (خير، قوم); after their own vowel they are the long vowel (هو، هي) */
    if(e){const n=o.length,u=o[n-2],z=o[n-1];if(n>2&&(u[0]==="و"||u[0]==="ي")&&!u[1]&&o[n-3][0]==="َ"&&CON.includes(z[0]))u[1]=2;
      if(n>1&&(z[0]==="و"&&u[0]==="ُ"||z[0]==="ي"&&u[0]==="ِ")){if(z[1]!==1){const x=z[0];z[0]=x==="و"?"ۥ":"ۦ";z[2]=x;z[1]=2}else z[2]+=x2(z[0])}}
    /* a long vowel before a joining hamza is short: في الأرض */
    if(nx&&nx.c==="ٱ"&&o.length>1&&"اۥۦ".includes(o[o.length-1][0])&&o[o.length-1][1]===2)o.pop();
    return o}
  /* names: only the names of letters; the one a that leans towards i, and the softened hamza: these are not checked */
  return{n,W,word:(k,b,e)=>also(word(k,b,e),W[k],s,a),names:k=>!!open_(W[k],s,a,k)||/ٜ|ا۬/.test(W[k])}}
/* what Hafs may also read: ضُعف in 30:54, and آلذكرين، آلله، آلآن with a softened hamza instead of the long vowel */
const also=(o,w,s,a)=>{if(s===30&&a===54&&/^ضَعۡف/.test(w)&&o[1])o[1][2]="ُ";if(/^ءَآل/.test(w)&&o[2]&&o[2][0]==="ا")o[2][3]=1;return o};
root.PH={ayah,parse,CON};
})(typeof self!=="undefined"?self:globalThis);
if(typeof module!=="undefined")module.exports=(typeof self!=="undefined"?self:globalThis).PH;
