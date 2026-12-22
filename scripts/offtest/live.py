"""The published app in real Chrome: save a surah of each reciter, cut the internet, play it."""
import json, time
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"]); c = b.new_context(**p.devices["Pixel 7"]); g = c.new_page(); er = []
    g.on("pageerror", lambda e: er.append(str(e))); g.goto("https://mirdat.github.io/Maqraati/"); g.wait_for_timeout(6000); g.get_by_role("button", name="العربية").last.click(); g.wait_for_timeout(5000)
    print("version", g.evaluate("document.getElementById('appVer').textContent"), "controlled", g.evaluate("!!navigator.serviceWorker.controller"))
    opts = g.evaluate("[...document.querySelectorAll('select[data-r=rec] option')].map(o=>[o.value,o.textContent])"); S = 103; res = {}
    def pick(r):
        g.locator("select[data-r=rec]").first.select_option(r); g.locator("select[data-r=surah]").first.select_option(str(S)); g.wait_for_timeout(900)
    for r, n in opts:
        pick(r); bt = g.locator("[data-r=offl] button")
        if bt.count():
            bt.first.click()
            try: g.wait_for_function("(()=>{const e=document.querySelector('[data-r=offl]');return !e.querySelector('.lp')})()", timeout=240000)
            except Exception: pass
        res[r] = g.evaluate("document.querySelector('[data-r=offl]').innerText")
    c.set_offline(True)
    for r, n in opts:
        pick(r); g.locator("[data-r=go]").first.click(); g.wait_for_timeout(3500)
        t = g.evaluate("(()=>{const a=document.getElementById('aud');return [a.paused,+a.currentTime.toFixed(1),a.error&&a.error.code,[...document.querySelectorAll('[data-r=verse] .w')].findIndex(x=>x.classList.contains('hw'))]})()")
        print("OK " if not t[0] and t[1] > .5 and not t[2] else "BAD", r, "|", res[r], "| paused,time,error,word:", t, flush=True)
        g.locator("[data-r=close]").first.click(); g.wait_for_timeout(300)
    c.set_offline(False); g.evaluate("document.querySelector('[data-tab=progress]').click()"); g.wait_for_timeout(6000); print(g.inner_text("#pStor")); print(er); b.close()
