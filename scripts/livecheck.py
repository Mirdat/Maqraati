"""Plays recordings in the published app with real Chrome: does each ayah start, move on by itself, and do the words light up?
  livecheck.py <reciter id>:<surah>:<from>-<to>[:seconds] ...      (service worker on, phone-sized window)"""
import json, os, sys, time
from playwright.sync_api import sync_playwright
URL = os.environ.get("APP", "https://mirdat.github.io/Maqraati/")
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"]); c = b.new_context(viewport={"width": 393, "height": 860}, user_agent=None)
    c.add_init_script("if(!localStorage.getItem('maqrati2'))localStorage.setItem('maqrati2',JSON.stringify({lang:'ar'}))"); pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); reqs = []
    pg.on("requestfailed", lambda r: reqs.append((r.url[:110], r.failure)) if any(k in r.url for k in ("mp3", "json")) else None)
    pg.goto(URL); pg.wait_for_selector("#t-listen [data-r=rec] option", state="attached", timeout=60000); pg.wait_for_timeout(5000); pg.reload(); pg.wait_for_selector("#t-listen [data-r=rec] option", state="attached", timeout=60000); pg.wait_for_timeout(2500)
    print("version", pg.evaluate("()=>document.getElementById('appVer')?.textContent"), "service worker", pg.evaluate("()=>!!navigator.serviceWorker.controller"), "reciters", pg.evaluate("()=>document.querySelectorAll('#t-listen [data-r=rec] option').length"))
    for spec in sys.argv[1:]:
        q = spec.split(":"); rid, s = q[0], int(q[1]); f, t = map(int, q[2].split("-")); secs = float(q[3]) if len(q) > 3 else 40
        pg.evaluate("""([rid,s,f,t])=>{const T=document.getElementById('t-listen'),g=r=>T.querySelector(`[data-r="${r}"]`);if(!g('sess').classList.contains('hidden'))g('close').click();
          const set=(e,v)=>{e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}));if(e.onchange&&0)e.onchange({target:e})};set(g('rec'),rid);T.querySelector('[data-m=surah]').click();set(g('surah'),String(s));
          for(const[k,v]of[['to',t],['from',f],['to',t],['repAll',1],['repAyah',1],['pause',0]]){const i=T.querySelector(`.step[data-k="${k}"] input`);i.value=v;i.dispatchEvent(new Event('change',{bubbles:true}));i.dispatchEvent(new Event('blur'))}}""", [rid, s, f, t])
        pg.wait_for_timeout(400); t0 = time.time(); pg.evaluate("()=>document.querySelector('#t-listen [data-r=go]').click()")
        L = pg.evaluate("""async secs=>{const L=[],t0=performance.now(),T=document.getElementById('t-listen');while(performance.now()-t0<secs*1000){const a=document.getElementById('aud');const h=[...T.querySelectorAll('[data-r=verse] .hw')].length;
          L.push([+((performance.now()-t0)/1000).toFixed(2),+a.currentTime.toFixed(2),a.paused?1:0,a.seeking?1:0,h,T.querySelector('[data-r=pinfo]').textContent.split(' ')[0],a.error?a.error.code:0,a.readyState,(e=>e?+e.dataset.i:-1)(T.querySelector('.cw.on')),T.querySelectorAll('[data-r=cap]:not(.hidden) .cw').length,(e=>{if(!e)return-1;const r=e.getBoundingClientRect();return r.top>50&&r.bottom<innerHeight-70?1:0})(T.querySelector('.cw.on'))]);await new Promise(r=>setTimeout(r,120))}return L}""", secs)
        ay = {}
        for r in L:
            a = ay.setdefault(r[5], dict(first=r[0], sound=None, hl=0, n=0, end=0, en=[], ew=0, see=0)); moving = not r[2] and not r[3] and r[7] >= 3
            if moving and a["sound"] is None: a["sound"] = r[0]
            if moving:
                a["n"] += 1; a["hl"] += 1 if r[4] else 0; a["ew"] = max(a["ew"], r[9])
                if r[8] >= 0: a["en"].append(r[8]); a["see"] += r[10] > 0
            a["end"] = r[0]
        print(f"== {rid} {s}:{f}-{t}: src", pg.evaluate("()=>document.getElementById('aud').currentSrc")[:120]); 
        for k, a in ay.items(): print(f"   {k}: shown at {a['first']}s, sound after {None if a['sound'] is None else round(a['sound'] - a['first'], 2)}s, played till {a['end']}s, words lit {100 * a['hl'] // max(1, a['n'])}% of the time" + (f"; English: {a['ew']} words, lit {100 * len(a['en']) // max(1, a['n'])}% of the time, from {min(a['en'])} to {max(a['en'])}, backwards {sum(q < p for p, q in zip(a['en'], a['en'][1:]))}, on screen {100 * a['see'] // len(a['en'])}%" if a["en"] else f"; English: {a['ew']} words, none lit" if a["ew"] else ""))
        print("   toast:", pg.evaluate("()=>document.getElementById('toast')?.textContent"), "| errors", errs[-3:], "| failed", reqs[-3:]); reqs.clear()
        pg.screenshot(path=f"/tmp/live_{rid}.png")
    b.close()
