import http.server,os,re,sys,threading
class H(http.server.SimpleHTTPRequestHandler):
    cors=False
    def log_message(s,*a): pass
    def do_GET(s):
        p=s.translate_path(s.path)
        if not os.path.isfile(p): return super().do_GET()
        open("/tmp/log","a").write(f"{s.server.server_port} {s.path} {s.headers.get('Range')} off={os.path.exists('/tmp/aud/off')}\n")
        if s.server.server_port==8802 and os.path.exists("/tmp/aud/off"): s.connection.close(); return
        n=os.path.getsize(p); r=s.headers.get("Range"); m=re.match(r"bytes=(\d+)-(\d*)",r or "")
        a,b=(int(m[1]),int(m[2]) if m[2] else n-1) if m else (0,n-1)
        s.send_response(206 if m else 200); s.send_header("Accept-Ranges","bytes"); s.send_header("Content-Length",str(b-a+1)); s.send_header("Content-Type",s.guess_type(p))
        if m: s.send_header("Content-Range",f"bytes {a}-{b}/{n}")
        s.end_headers()
        with open(p,"rb") as f:
            f.seek(a); k=b-a+1
            try:
                while k>0:
                    d=f.read(min(65536,k)); s.wfile.write(d); k-=len(d)
            except Exception: pass
def run(d,port):
    http.server.ThreadingHTTPServer(("127.0.0.1",port),lambda *a:H(*a,directory=d)).serve_forever()
threading.Thread(target=run,args=("scripts/offtest/app",8801),daemon=True).start(); run("/tmp/aud",8802)
