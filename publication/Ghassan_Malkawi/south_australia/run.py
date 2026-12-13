from pathlib import Path
import argparse, hashlib, json, os, subprocess, sys

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def require(ok,message):
    if not ok: raise SystemExit(message)
def main():
    p=Path(__file__).resolve().parent
    a=argparse.ArgumentParser(description='Replay EP8 South Australian results using the exact workbook; no historical result CSVs needed.')
    a.add_argument('workbook',type=Path);a.add_argument('output',type=Path);args=a.parse_args()
    require(sys.flags.optimize==0,'Do not use python -O; scientific checks use assertions.')
    w,o=args.workbook.resolve(),args.output.resolve()
    require(not o.exists(),'Output must be a new directory.')
    require(not o.is_relative_to(p),'Output must be outside this code package.')
    for line in (p/'SHA256SUMS').read_text().splitlines():
        h,n=line.split(maxsplit=1); f=p/n
        require(f.is_file() and digest(f)==h,'Package integrity failure: '+n)
    m=json.loads((p/'source_manifest.json').read_text())
    require(w.is_file() and w.stat().st_size==m['bytes'] and digest(w)==m['sha256'],'Workbook missing or wrong exact snapshot (size/hash).')
    h=p/'historical'
    subprocess.run([sys.executable,'-B',str(p/'replay_sa.py'),str(w),*[str(h/n) for n in ('A3.1_UNCHANGED','A3.2_UNCHANGED','A4_UNCHANGED')],str(o)],check=True,env={**os.environ,'OPENBLAS_NUM_THREADS':'1','PYTHONHASHSEED':'0'})
    exp=json.loads((p/'expected_output_sha256.json').read_text())
    require(all((o/f).is_file() and digest(o/f)==s for f,s in exp.items()),'Output digest mismatch.')
    print(f'PASS: {len(exp)} regenerated scientific outputs match the locked EP8 SHA-256 commitments.')
if __name__=='__main__':main()
