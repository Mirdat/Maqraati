import sys; sys.path.insert(0,"/tmp"); from rec_common import *
A=serve("/tmp/new_app",8803); time.sleep(1)
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=ARGS)
    for lang in ("ar","en"):
        c,pg=ctx(b,8803,lang); pg.goto("http://127.0.0.1:8803/index.html"); pg.wait_for_function("window.T_&&T_('Q&&Q.t')",timeout=20000); pg.wait_for_timeout(500)
        n=pg.evaluate("()=>[...document.querySelectorAll('#t-listen [data-r=rec] option')].map(o=>o.textContent)"); print(lang,len(n),[x for x in n if any(k in x for k in("المختصر","الكردي","المختصر","Mukhtasar","Ghamdi","Kurdi","Mukh"))])
        for rid,s,a in (("mukhtasar_ar",2,8),("mukhtasar_ar",37,37),("mukhtasar_ar",10,62),("mukhtasar_en",2,255),("sufi",2,255)):
            print("  ",rid,s,a,pg.evaluate("async([r,s,a])=>{const x=T_('reciters')().find(z=>z.id===r);const u=await T_('srcOf')(x,s,a);return u&&{u:u.u,st:u.st,en:u.en,b:u.b,w:u.w&&u.w.length,r:u.r&&u.r.length}}",[rid,s,a]))
        for t in ("record","voice","tafsir","progress","listen"): pg.evaluate("t=>T_('tab')(t)",t); pg.wait_for_timeout(250)
        pg.evaluate("()=>T_('openDrawer')()"); pg.wait_for_timeout(300); print("   errors",pg.errs); c.close()
    b.close()
finally: A.kill()
