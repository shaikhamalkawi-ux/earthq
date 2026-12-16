#!/usr/bin/env python3
"""Replay E21--E22 from the published South Australian archive only."""
import argparse, hashlib, json, os, pathlib, shutil, subprocess, sys, zipfile
ROOT=pathlib.Path(__file__).resolve().parent
DATA_SHA='254d711b5bf8521e2a33595e175c0c09ad4a7028fb966b3725f2880d02d03806'
WB_SHA='932be378481ecf1dabb157b1c18577d0caa192d26a6f761e855daa11b4ce4ce7'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(cond,msg):
    if not cond:raise RuntimeError(msg)
def compare(got,ref,names):
    for name in names:check(sha(got/name)==sha(ref/name),f'Output mismatch: {name}')
    return len(names)
def run(script,*args,stdout=None):
    env={**os.environ,'OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
    subprocess.run([sys.executable,'-B',str(script),*map(str,args)],check=True,env=env,stdout=stdout)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('data_archive',type=pathlib.Path,help='Exact published data ZIP')
    p.add_argument('output',type=pathlib.Path,help='New output directory outside source tree')
    a=p.parse_args();archive=a.data_archive.resolve();out=a.output.resolve()
    check(sha(archive)==DATA_SHA,'Wrong study data archive')
    check(not out.is_relative_to(ROOT),'Choose an output directory outside the source directory')
    out.mkdir(parents=True,exist_ok=False)
    ref=out/'reference';ref.mkdir()
    with zipfile.ZipFile(archive) as z:
        check(z.testzip() is None,'ZIP CRC failure')
        for member in z.infolist():
            path=pathlib.PurePosixPath(member.filename)
            check(not path.is_absolute() and '..' not in path.parts,'Unsafe ZIP path')
        z.extractall(ref)
    for line in (ref/'SHA256SUMS.txt').read_text().splitlines():
        h,name=line.split('  ',1);check(sha(ref/name)==h,'Reference hash mismatch: '+name)
    wb=ref/'Checkshot_database.XLSX';check(sha(wb)==WB_SHA,'Wrong workbook')
    work=out/'work';shutil.copytree(ROOT,work,ignore=shutil.ignore_patterns('__pycache__','.git'))
    parent=work/'parent';placement=parent/'parent_research';pub=work/'public'
    run(placement/'robust_placement.py',wb,pub,placement/'results')
    a_n=compare(placement/'results',ref/'derived/placement',['case_critical_radii.csv','nominal_replay.csv','scenario_plans.csv','summary.csv','QA.json'])
    run(parent/'matched.py',wb,pub,placement,parent/'results')
    b_n=compare(parent/'results',ref/'derived/matched',['matched_plans.csv','matched_rows.csv','matched_summary.csv','worked_example.json','matched_QA.json'])
    run(work/'replay.py',wb,pub,parent,out/'hidden')
    c_n=compare(out/'hidden',ref/'derived/hidden',['paired_cases.csv','paired_summary.csv','paired_targets.csv','worked_example.json','QA.json'])
    for script,name in [(work/'oracle.py','oracle_QA.json'),(work/'selection_checks.py','selection_QA.json')]:
        with (out/name).open('w') as f:run(script,stdout=f)
    run(parent/'pair_oracle.py',out/'pair_QA.json')
    run(parent/'selection_oracle.py',out/'selection_oracle_QA.json')
    run(placement/'plot_placement.py',placement/'results',out/'Placement.pdf')
    run(work/'plot_hidden.py',out/'hidden/paired_summary.csv',out/'HiddenDepth.pdf')
    qa={'scope':'E21-E22 only; conditional historical data, not independent field calibration','data_sha256':DATA_SHA,'placement_outputs_byte_identical':a_n,'matched_outputs_byte_identical':b_n,'hidden_outputs_byte_identical':c_n,'oracles':'PASS','figures_generated':2}
    (out/'PUBLIC_REPLAY_QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
if __name__=='__main__':main()
