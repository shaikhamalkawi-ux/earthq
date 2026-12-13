#!/usr/bin/env python3
"""EP5 supplemental replay (code-only release candidate). No archived intermediate tables required."""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from importlib.metadata import version
ROOT=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def validate_inputs(source):
    selected=[]
    for row in json.loads((ROOT/'source_access.json').read_text()):
        name=row['filename'];p=source/name
        if not p.is_file() and name.endswith('.htm'):p=source/(name+'.html')
        if not p.is_file():raise FileNotFoundError(f'Missing original: {name}. See source_access.json.')
        b=p.read_bytes()
        if len(b)!=row['size_bytes'] or sha(b)!=row['sha256']:raise ValueError(f'Original source changed: {name}; stop and review provenance.')
        if name.endswith('.zip'):
            with zipfile.ZipFile(p) as z:
                if z.testzip() is not None:raise ValueError(f'CRC failure: {name}')
        selected.append((name,p))
    return selected

def compare(stage,out,expected):
    observed={p.name for p in out.iterdir() if p.is_file()}
    if observed!=set(expected):raise RuntimeError(f'{stage}: missing/extra outputs {observed ^ set(expected)}')
    checks=[]
    for n,row in expected.items():
        b=(out/n).read_bytes();h=sha(b);mode='exact_bytes'
        if 'normalized_sha256' in row:
            j=json.loads(b);field='regenerated_predecessors' if stage=='G' else 'regenerated_parent';v=j.pop(field)
            if v!=({'E':'D','F':'E','G':2}[stage]):raise ValueError(f'{stage}: unexpected regenerated predecessor metadata')
            match=sha(json.dumps(j,sort_keys=True,separators=(',',':')).encode())==row['normalized_sha256'];mode='all_fields_except_explicit_parent_IO_metadata'
        else:match=(h==row['sha256'] and len(b)==row['bytes'])
        if not match:raise RuntimeError(f'{stage}/{n}: parity failed; do not promote or round away the mismatch')
        checks.append({'file':n,'mode':mode,'sha256':h,'match':True})
    return checks

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input_root',type=Path);p.add_argument('output_root',type=Path);p.add_argument('--validate-only',action='store_true');a=p.parse_args()
    if not __debug__:raise RuntimeError('Run Python without -O: frozen audit assertions must remain active.')
    source=a.input_root.resolve();out=a.output_root.resolve()
    if out.exists():raise FileExistsError('Output root already exists; choose a fresh location. No overwrite.')
    if source==out or source in out.parents:raise ValueError('Output must be outside source directory.')
    selected=validate_inputs(source);print(f'{len(selected)} original source checks passed',flush=True)
    if a.validate_only:return
    out.mkdir(parents=True,exist_ok=False);expected=json.loads((ROOT/'expected_results.json').read_text()); all_checks={}
    with tempfile.TemporaryDirectory(prefix='ep5-source-') as tmp:
        inp=Path(tmp)
        for n,p in selected:shutil.copyfile(p,inp/n)
        shutil.copyfile(ROOT/'source_receipts.json',inp/'SOURCE_VERIFICATION.json')
        cmds={'D':['D/audit.py',str(inp),str(out/'D')], 'E':['E/audit_e.py',str(inp),str(out/'D'),str(out/'E')], 'F':['F/audit_f.py',str(inp),str(out/'F'),str(out/'E')], 'G':['G/audit_g.py',str(inp),str(out/'G'),str(out/'E'),str(out/'F')]}
        for stage,cmd in cmds.items():
            subprocess.run([sys.executable,str(ROOT/cmd[0]),*cmd[1:]],check=True,stdout=subprocess.DEVNULL,cwd=ROOT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            all_checks[stage]=compare(stage,out/stage,expected[stage]);print(stage,len(all_checks[stage]),'outputs matched',flush=True)
    result={'scope':'EP5 E18 and associated D-G diagnostics only; not full historical manuscript reproduction or physical validation','source_files_verified':len(selected),'archived_parent_zips_needed':0,'python':sys.version.split()[0],'dependencies':{n:version(n) for n in ['numpy','scipy','beautifulsoup4']},'exact_byte_matches':sum(c['mode']=='exact_bytes' for v in all_checks.values() for c in v),'normalized_json_matches':sum(c['mode']!='exact_bytes' for v in all_checks.values() for c in v),'checks':all_checks,'status':'PASS'}
    (out/'REPLAY_VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS',result['exact_byte_matches'],result['normalized_json_matches'],flush=True)
if __name__=='__main__':main()
