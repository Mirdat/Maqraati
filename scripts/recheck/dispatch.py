import json,subprocess,sys
# dispatch.py '["rec",...]' '["0/2","1/2"]' key=value ...
b={"ref":"main","inputs":{"recs":sys.argv[1],"parts":sys.argv[2],**dict(x.split("=",1) for x in sys.argv[3:])}}
r=subprocess.run(["gh","api","-X","POST","repos/Mirdat/Maqraati/actions/workflows/relisten.yml/dispatches","--input","-"],input=json.dumps(b),text=True,capture_output=True); print(r.stdout,r.stderr)
