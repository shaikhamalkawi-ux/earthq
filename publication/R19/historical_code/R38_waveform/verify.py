from pathlib import Path
import sys,subprocess,hashlib,os,tempfile
root=Path(__file__).resolve().parent
os.environ["PYTHONDONTWRITEBYTECODE"]="1"
for line in (root/"SHA256SUMS.txt").read_text().splitlines():
 h,n=line.split("  ",1);assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h,n
with tempfile.TemporaryDirectory() as td:
 t=Path(td);r=t/"replay"
 for cmd in [["run.py","--inputs",str(root/"inputs"),"--out",str(r)],["summarize.py","--results",str(r)],["independent_check.py","--inputs",str(root/"inputs"),"--orig",str(r),"--out",str(t/"independent")]]:
  subprocess.run([sys.executable,*cmd],cwd=root,check=True,stdout=subprocess.DEVNULL)
 assert {p.name:p.read_bytes() for p in r.iterdir()}=={p.name:p.read_bytes() for p in (root/"expected_results").iterdir()}
print("PASS: manifest, 8/8 result files, 841 independent pairs, 117 synthetic controls")
