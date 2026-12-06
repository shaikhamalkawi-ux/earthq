"""Frozen new-mesh test; uses the original R24 ttcrpy ray solver unchanged.
No Devito run, no retuning of historical thresholds. No continuum-error claim.
"""
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
from collections import Counter
import argparse, csv, hashlib, json, traceback, sys
import numpy as np
import simulation as sim
from stability import allpair, classify, robust, relative, uniform, set_radius, q9, save_csv, put

ROOT=Path(__file__).resolve().parent
NEW=2.5

def load_vectors():
    a=json.loads((ROOT/'locked_vectors.json').read_text());assert a['source_run_sha256']=='ea609ae48f2a892d4e2ed28875d20f6d80294f1639d9810316ec8eec8bc7b388'
    return a

def freeze():
    a=load_vectors();rows=[]
    for c in sim.CASES:
        cid=c['id'];pp=sim.catalogue(c);T={h:[F(t) for t in a['arrivals_ms_exact'][cid][str(h)]] for h in (10,5)}
        designs,chosen=sim.plan(c)
        for noise,v in sim.NOISE.items():
            n=list(map(lambda x:F(str(x)),v))
            for design in designs:
                S=design['sites'];ids=(0,)+S;U=[allpair(p,sim.DELTA,sim.E,ids) for p in pp];y10=relative(T[10],ids,n);y5=relative(T[5],ids,n)
                r=max(abs(y10[i]-y5[i]) for i in ids);lo,hi=uniform(y5,r);g,p=robust(U,lo,hi);rad,closed,_=set_radius(U,y5);st=g==p
                assert st==(rad is None or r<rad or r==rad and closed)
                rows.append(dict(case=cid,noise=noise,sites_m=';'.join(str(int(sim.DEPTHS[i])) for i in S),selected=str(bool(chosen and S==chosen['sites'])),guard_exact=str(r),guard_ms=float(r),stable_in_guard=str(st),initial_survivors=';'.join(map(str,classify(U,y5))),guaranteed=';'.join(map(str,g)),possible=';'.join(map(str,p)),radius_exact='' if rad is None else str(rad),radius_boundary_stable=str(closed)))
    assert len(rows)==435 and len({(r['case'],r['noise'],r['sites_m']) for r in rows})==435
    return rows

def evaluate(new, frozen):
    """Only the caller determines whether `new` is actual solver output.
    This evaluator returns diagnostics, never a physical admission decision.
    """
    a=load_vectors();cmap={c['id']:c for c in sim.CASES};rows=[]
    for r in frozen:
        cid=r['case'];c=cmap[cid];pp=sim.catalogue(c);T5=list(map(F,a['arrivals_ms_exact'][cid]['5']));Tnew=list(map(q9,new[cid]));ids=(0,)+tuple(list(sim.DEPTHS).index(float(x)) for x in r['sites_m'].split(';') if x);n=[F(str(x)) for x in sim.NOISE[r['noise']]];y5=relative(T5,ids,n);yn=relative(Tnew,ids,n);U=[allpair(p,sim.DELTA,sim.E,ids) for p in pp];g0=classify(U,y5);gn=classify(U,yn);assert ';'.join(map(str,g0))==r['initial_survivors'];radius=F(r['guard_exact']);inside=max(abs(yn[i]-y5[i]) for i in ids)<=radius;st=r['stable_in_guard']=='True';changed=g0!=gn
        if inside and st:assert not changed
        rows.append({**r,'new_survivors':';'.join(map(str,gn)),'new_change_max_ms':float(max(abs(yn[i]-y5[i]) for i in ids)),'new_record_inside_guard':inside,'membership_changed':changed,'observed_false_stable':st and changed,'certified_and_inside':st and inside})
    def counts(a):return {'pairs':len(a),'stable_in_declared_guard':sum(r['stable_in_guard']=='True' for r in a),'inside_guard':sum(r['new_record_inside_guard'] for r in a),'stable_and_inside':sum(r['certified_and_inside'] for r in a),'observed_membership_changes':sum(r['membership_changed'] for r in a),'observed_false_stable':sum(r['observed_false_stable'] for r in a)}
    return rows,{'overall':counts(rows),'by_case':{c:counts([r for r in rows if r['case']==c]) for c in cmap},'selected_only':counts([r for r in rows if r['selected']=='True'])}

def main(out):
    from importlib.metadata import version
    assert version('ttcrpy')=='1.5.3';out.mkdir(parents=True,exist_ok=True)
    fixed=ROOT/'frozen_5_to_2p5_predictions.csv';assert hashlib.sha256(fixed.read_bytes()).hexdigest()==(ROOT/'FROZEN_PREDICTIONS_SHA256.txt').read_text().strip();frozen=list(csv.DictReader(fixed.open()));assert frozen==[{k:str(v) for k,v in r.items()} for r in freeze()]
    a=load_vectors();new={};gates=[];errors=[]
    put(out/'versions.json',{'python':sys.version,'numpy':version('numpy'),'ttcrpy':version('ttcrpy')})
    for c in sim.CASES:
        cid=c['id']
        try:
            t,x,z,s=sim.ray(c,NEW);new[cid]=t;np.savez_compressed(out/f'{cid}_ray_2p5m.npz',arrival_ms=t,x_m=x,z_m=z,slowness_s_per_m=s,source_m=sim.src(c),receiver_m=sim.RECV)
            # Reuse the original ray convergence thresholds; evaluate new adjacent meshes.
            old=np.array(a['arrivals_ms_binary64'][cid]['10'],dtype=float);base=np.array(a['arrivals_ms_binary64'][cid]['5'],dtype=float);prev=float(max(abs(old-base)));cur=float(max(abs(t-base)));rel=float(max(abs((t-t[0])-(base-base[0]))));an=sim.analytic(c);err=None if an is None else float(max(abs(t-an)));passed=cur<=1 and rel<=1 and (cur<=prev or cur<=.25) and (err is None or err<=.5)
            gates.append({'case':cid,'previous_10_to_5_max_ms':prev,'new_5_to_2p5_max_ms':cur,'new_relative_5_to_2p5_max_ms':rel,'new_analytic_max_ms':err,'ray_gate_pass':passed});print(cid,flush=True)
        except Exception as exc:errors.append({'case':cid,'error':str(exc),'trace':traceback.format_exc()})
    put(out/'engine_errors.json',errors);put(out/'numerical_gates.json',gates)
    if len(new)!=5:
        put(out/'summary.json',{'status':'HOLD_INCOMPLETE','cases_finished':len(new),'old_waveform_gate':'HOLD unchanged','physical_validation':False});return
    rows,summary=evaluate(new,frozen);save_csv(out/'new_mesh_decision_audit.csv',rows)
    save_csv(out/'new_mesh_arrivals.csv',[dict(case=cid,depth_m=float(z),arrival_ms=float(t)) for cid,v in new.items() for z,t in zip(sim.DEPTHS,v)])
    put(out/'summary.json',{**summary,'status':'REVIEW_REQUIRED','cases_finished':5,'ray_gates_pass':sum(g['ray_gate_pass'] for g in gates),'old_waveform_gate':'HOLD unchanged','physical_validation':False,'scope':'New solver resolution, same synthetic geometries; not a new independent field dataset or independent solver. Finite guard not continuum error enclosure.'})
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);main(a.parse_args().out)
