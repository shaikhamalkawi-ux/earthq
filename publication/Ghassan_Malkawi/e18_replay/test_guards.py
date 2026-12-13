"""Check fail-closed behavior without altering source originals."""
import sys, tempfile, subprocess, json, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
source=Path(sys.argv[1]).resolve()
rows=json.loads((ROOT/'source_access.json').read_text());n=rows[0]['filename']
checks={}
def cmd(inp,out,needle,optimized=False):
    args=[sys.executable]+(['-O'] if optimized else [])+[str(ROOT/'run_replay.py'),str(inp),str(out),'--validate-only']
    r=subprocess.run(args,capture_output=True,text=True);assert r.returncode!=0 and needle in r.stderr,(r.returncode,r.stderr);return True
with tempfile.TemporaryDirectory() as t:
    t=Path(t);missing=t/'missing';missing.mkdir();checks['missing_source_refused']=cmd(missing,t/'new1','Missing original:')
    corrupt=t/'corrupt';corrupt.mkdir();b=(source/n).read_bytes();(corrupt/n).write_bytes(bytes([b[0]^1])+b[1:]);checks['same_size_corrupt_source_refused']=cmd(corrupt,t/'new2','Original source changed:')
    exists=t/'existing';exists.mkdir();checks['existing_output_refused']=cmd(source,exists,'Output root already exists')
    checks['optimized_python_refused']=cmd(source,t/'new3','Run Python without -O',optimized=True)
    checks['output_inside_input_refused']=cmd(source,source/'not_created','Output must be outside source directory')
    assert not (source/'not_created').exists()
print(json.dumps(checks,indent=2))
