import json, os, re, subprocess, sys, time
from playwright.sync_api import sync_playwright
app, model, out, files = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]; os.makedirs(out, exist_ok=True); LANG=os.environ.get('LG','ar')
srv = subprocess.Popen(["python3", "-m", "http.server", "8796", "-d", app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
H = open(f"{app}/index.html", encoding="utf-8").read().replace("const APP_V=", "window.__g=k=>eval(k);const APP_V=", 1)
with sync_playwright() as p:
    kw = {"channel": "chrome"} if os.environ.get("CHROME") else {}
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"], **kw)
    c = b.new_context(**p.devices["Pixel 7"], service_workers="block"); er = []
    c.route("**/localhost:8796/", lambda r: r.fulfill(body=H, content_type="text/html"))
    c.route(re.compile(r"raw\.githubusercontent\.com.*model\.onnx\.0\d"), lambda r: r.fulfill(path=f"{model}/{r.request.url.rsplit('/', 1)[1]}", headers={"Access-Control-Allow-Origin": "*"}))
    c.route("**/asr/worker.js", lambda r: r.fulfill(body="self.DBG=1;" + open(f"{app}/asr/worker.js", encoding="utf-8").read(), content_type="text/javascript"))
    g = c.new_page(); g.on("pageerror", lambda e: er.append(str(e))); g.on("console", lambda m: er.append(m.text) if m.type == "error" and "ERR_" not in m.text and "Failed to load" not in m.text else None)
    g.goto("http://localhost:8796/"); g.wait_for_timeout(1500); g.get_by_role("button", name="العربية" if LANG=='ar' else "English").last.click(); g.wait_for_timeout(1200)
    g.evaluate("__g('tab(\"record\")')"); g.wait_for_timeout(600)
    for f in files:
        s, a = re.search(r"(\d+)_(\d+)[^/]*\.\w+$", f).groups()
        g.evaluate(f"__g('C.rec.s={int(s)};C.rec.surah={int(s)};C.rec.a={int(a)};recShow()')"); g.set_input_files("#pickIn", f); g.wait_for_function(f"__g('Store.has(\"me\",{int(s)},{int(a)})')", timeout=60000); g.wait_for_timeout(500)
    show = lambda s, a: (g.evaluate(f"__g('C.rec.s={s};C.rec.surah={s};C.rec.a={a};recShow()')"), g.wait_for_timeout(700))
    s0, a0 = map(int, re.search(r"(\d+)_(\d+)[^/]*\.\w+$", files[0]).groups()); show(s0, a0); g.locator("#asrBox").scroll_into_view_if_needed(); g.screenshot(path=f"{out}/1_ask.png")
    t = time.time(); g.locator("#asrBox button").click(); g.wait_for_timeout(400)
    g.wait_for_function("__g('ASRX.have')", timeout=240000); print("ready after", round(time.time() - t, 1), "s", flush=True)
    g.wait_for_function("__g('!ASRX.cur&&!ASRX.q.length')", timeout=900000); print("all checked after", round(time.time() - t, 1), "s")
    M = g.evaluate("__g('ASRX.mem')")
    for i, f in enumerate(files):
        s, a = map(int, re.search(r"(\d+)_(\d+)[^/]*\.\w+$", f).groups()); r = M.get(f"{s}:{a}") or {}; print(f.rsplit('/',1)[1], "ms", r.get("ms"), "sec", round((r.get("T") or 0)/25, 1), "clear", r.get("clear"), "first", json.dumps(r.get("first"), ensure_ascii=False), "bad", json.dumps(r.get("bad"), ensure_ascii=False), "ev", (r.get("ev") or [])[:6])
        show(s, a); g.locator("#asrBox").scroll_into_view_if_needed(); print("   ", g.inner_text("#asrBox")[:300].replace("\n", " / "), "| red:", g.evaluate("document.querySelectorAll('#rText .bad').length")); g.screenshot(path=f"{out}/3_{s}_{a}.png")
    print("errors:", er); b.close()
srv.terminate()
