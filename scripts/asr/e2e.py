"""The whole feature in a real browser: put recitations in as "my recordings", download the listener, check marks and highlight.
  python3 e2e.py <app dir> <model parts dir> <out dir> [audio files named sss_aaa.ext ...]"""
import json, os, re, subprocess, sys, time
from playwright.sync_api import sync_playwright
app, model, out, files = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]; os.makedirs(out, exist_ok=True)
srv = subprocess.Popen(["python3", "-m", "http.server", "8795", "-d", app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
H = open(f"{app}/index.html", encoding="utf-8").read().replace("const APP_V=", "window.__g=k=>eval(k);const APP_V=", 1)
with sync_playwright() as p:
    kw = {"channel": "chrome"} if os.environ.get("CHROME") else {}
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"], **kw)
    c = b.new_context(**p.devices["Pixel 7"], service_workers="block"); er = []
    c.route("**/localhost:8795/", lambda r: r.fulfill(body=H, content_type="text/html"))
    c.route(re.compile(r"raw\.githubusercontent\.com.*model\.onnx\.0\d"), lambda r: r.fulfill(path=f"{model}/{r.request.url.rsplit('/', 1)[1]}", headers={"Access-Control-Allow-Origin": "*"}))
    c.route("**/asr/worker.js", lambda r: r.fulfill(body="self.DBG=1;" + open(f"{app}/asr/worker.js", encoding="utf-8").read(), content_type="text/javascript"))
    g = c.new_page(); g.on("pageerror", lambda e: er.append(str(e))); g.on("console", lambda m: er.append(m.text) if m.type == "error" and "ERR_" not in m.text and "Failed to load" not in m.text else None)
    g.goto("http://localhost:8795/"); g.wait_for_timeout(1500); g.get_by_role("button", name="العربية").last.click(); g.wait_for_timeout(1200)
    g.evaluate("__g('tab(\"record\")')"); g.wait_for_timeout(600)
    for f in files:
        s, a = re.search(r"(\d+)_(\d+)[^/]*\.\w+$", f).groups()
        g.evaluate(f"__g('C.rec.s={int(s)};C.rec.surah={int(s)};C.rec.a={int(a)};recShow()')"); g.set_input_files("#pickIn", f); g.wait_for_function(f"__g('Store.has(\"me\",{int(s)},{int(a)})')", timeout=60000); g.wait_for_timeout(500)
    show = lambda s, a: (g.evaluate(f"__g('C.rec.s={s};C.rec.surah={s};C.rec.a={a};recShow()')"), g.wait_for_timeout(500))
    s0, a0 = map(int, re.search(r"(\d+)_(\d+)[^/]*\.\w+$", files[0]).groups()); show(s0, a0); g.screenshot(path=f"{out}/1_ask.png")
    t = time.time(); g.locator("#asrBox button").click(); g.wait_for_timeout(400); g.screenshot(path=f"{out}/2_dl.png")
    g.wait_for_function("__g('ASRX.have')", timeout=240000); print("ready after", round(time.time() - t, 1), "s", flush=True)
    g.wait_for_function("__g('!ASRX.cur&&!ASRX.q.length')", timeout=600000); print("all checked after", round(time.time() - t, 1), "s")
    for f in files:
        s, a = map(int, re.search(r"(\d+)_(\d+)[^/]*\.\w+$", f).groups())
        print("TRIM", s, a, g.evaluate("""async([s,a,u])=>{const D=__g('decode'),I=__g('IDB'),c=await D(await I.get(`meo:${s}:${a}`)),r=await D(new Blob([Uint8Array.from(atob(u),x=>x.charCodeAt(0))]));
          const W=441,en=(y,n)=>{const o=[];const F=Math.floor(y.length/W);for(let f=Math.max(0,F-n);f<F;f++){let e=0,z=0;for(let i=f*W;i<(f+1)*W;i++){e+=y[i]*y[i];if(i>f*W&&(y[i]>=0)!==(y[i-1]>=0))z++}o.push(Math.round(Math.sqrt(e/W)*1000)+"/"+Math.round(z/W*100))}return o.join(" ")};
          return "raw "+(r.y.length/r.SR).toFixed(2)+"s kept "+(c.y.length/c.SR).toFixed(2)+"s | raw end: "+en(r.y,90)}""", [s, a, __import__("base64").b64encode(open(f, "rb").read()).decode()]))
    print(json.dumps(g.evaluate("__g('ASRX.mem')"), ensure_ascii=False))
    for i, f in enumerate(files):
        s, a = map(int, re.search(r"(\d+)_(\d+)[^/]*\.\w+$", f).groups()); show(s, a); print(s, a, g.inner_text("#asrBox")[:120].replace("\n", " / "), "| red:", g.evaluate("[...document.querySelectorAll('#rText .bad')].length")); g.screenshot(path=f"{out}/3_{s}_{a}.png")
    show(s0, a0); g.locator("#rMine").click(); seen = []
    for _ in range(40):
        g.wait_for_timeout(200); seen.append(g.evaluate("(()=>{const e=[...document.querySelectorAll('#rText .w')];return [+document.getElementById('aud2').currentTime.toFixed(2),e.findIndex(x=>x.classList.contains('hw'))]})()"))
        if len(seen) == 15: g.screenshot(path=f"{out}/4_play.png")
    print("highlight (time, word):", seen); g.evaluate("document.getElementById('aud2').pause()")
    g.evaluate(f"__g('Object.assign(C.voice,{{mode:\"surah\",surah:{s0},from:{a0},to:{a0}}});tab(\"voice\");players.voice.render();players.voice.start()')"); g.wait_for_timeout(2500); g.screenshot(path=f"{out}/5_voice.png")
    print("errors:", er); b.close()
srv.terminate()
