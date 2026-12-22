from playwright.sync_api import sync_playwright
import subprocess,time,os,sys
s=subprocess.Popen(["python3","scripts/offtest/srv.py"]);time.sleep(1);K={"channel":"chrome"} if os.environ.get("CHROME") else {}
with sync_playwright() as p:
    b=p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"],**K);print(b.version)
    for mode in ("server","saved"):
        c=b.new_context();g=c.new_page();g.goto("http://127.0.0.1:8801/index.html")
        if mode=="saved": print("usage",g.evaluate("go()"),flush=True);open("/tmp/aud/off","w").write("")
        for f in ("v.mp3","v.m4a"):
            for T in (4801,1501):
                n=c.new_page();n.goto("http://127.0.0.1:8801/index.html");print(mode,f,T,n.evaluate(f"t({T},'{f}')"),flush=True);n.close()
    b.close()
s.terminate()
