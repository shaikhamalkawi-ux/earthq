"""Exact finite perturbation stability of named compatibility sets (R25).
No new solver run, no continuum error claim. Input: extracted R24C actual-run ZIP.
"""
from fractions import Fraction as F
from itertools import combinations, product
from pathlib import Path
from collections import defaultdict, Counter
import argparse, csv, hashlib, json, math, zipfile, random
import numpy as np


def load_json(p): return json.loads(p.read_text())
def read_csv(p):
    with p.open(newline='') as f: return list(csv.DictReader(f))
def save_csv(p, rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def put(p,v): p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def q9(x): return F(format(float(x),'.9f'))
def relative(t, ids, noise): return {i:t[i]+noise[i]-t[0]-noise[0] for i in ids}
def allpair(p,d,e,ids): return {(i,j):p[j]-p[i]+d*abs(p[j]-p[i])+2*e for i,j in product(ids,repeat=2) if i!=j}
def compatible(U,y): return all(y[j]-y[i]<=b for (i,j),b in U.items())
def limits(U,y,protected=(0,)):
    """Return (initial compatibility, boundary radius, boundary stable?).
    None radius: invariant for all finite radii. Radius is a supremum; a
    feasible pass remains universally compatible at its exit boundary, a
    rejected pass can enter exactly at its entry boundary.
    """
    terms=[(b-y[j]+y[i],int(i not in protected)+int(j not in protected)) for (i,j),b in U.items()]
    valid=all(s>=0 for s,k in terms)
    if valid:return True,min((s/k for s,k in terms if k),default=None),True
    if any(s<0 and k==0 for s,k in terms):return False,None,True
    return False,max((-s/k for s,k in terms if k and s<0)),False

def boxes(U,lo,hi):
    # U is already closed under shortest paths (triangle inequality). Include 0 diagonal.
    assert lo.keys()==hi.keys() and all(lo[i]<=hi[i] for i in lo)
    return (all(hi[j]-lo[i]<=b for (i,j),b in U.items()),
            all(lo[j]-hi[i]<=b for (i,j),b in U.items()))
def uniform(y,r):return ({i:v-(r if i else 0) for i,v in y.items()},{i:v+(r if i else 0) for i,v in y.items()})
def classify(bounds,y):return tuple(p for p,U in enumerate(bounds) if compatible(U,y))
def robust(bounds,lo,hi):
    a=[boxes(U,lo,hi) for U in bounds];return tuple(i for i,(al,po) in enumerate(a) if al),tuple(i for i,(al,po) in enumerate(a) if po)
def set_radius(bounds,y):
    v=[limits(U,y) for U in bounds];finite=[r for _,r,_ in v if r is not None]
    if not finite:return None,True,v
    r=min(finite);return r,all(closed for _,rr,closed in v if rr==r),v

def direct_chain(p,d,e,ids,lo,hi):
    """Independent full latent chain plus box records (Bellman-Ford).
    Returns feasibility, min/max latent target relative to protected anchor.
    Uses a separate origin variable fixed via box anchor equality.
    """
    n=len(p);ref=n+len(ids);N=ref+1;edges=[]
    for i in range(n-1):
        s=p[i+1]-p[i];edges.extend([(i,i+1,(1+d)*s),(i+1,i,-(1-d)*s)])
    for k,i in enumerate(ids):
        v=n+k;edges.extend([(i,v,e),(v,i,e),(ref,v,hi[i]),(v,ref,-lo[i])])
    def bf(s=None):
        D=[F(0)]*N if s is None else [None]*N
        if s is not None:D[s]=F(0)
        for _ in range(N):
            ch=False
            for i,j,b in edges:
                if D[i] is not None and (D[j] is None or D[i]+b<D[j]):D[j]=D[i]+b;ch=True
            if not ch:return D
        return None
    if bf() is None:return None
    return -bf(n-1)[ref],bf(ref)[n-1]

def validate_box(pp,d,e,ids,lo,hi):
    bounds=[allpair(p,d,e,ids) for p in pp];a,b=robust(bounds,lo,hi); intervals=[]
    for j,p in enumerate(pp):
        interval=direct_chain(p,d,e,ids,lo,hi)
        assert (interval is not None)==(j in b)
        # independently enumerate all box corners; convexity gives universal compatibility.
        corner=all(direct_chain(p,d,e,ids,dict(zip(ids,v)),dict(zip(ids,v))) is not None for v in product(*(sorted({lo[i],hi[i]}) for i in ids)))
        assert corner==(j in a)
        if interval is not None:intervals.append((j,*interval))
    return a,b,intervals

def synthetic_tests():
    rng=random.Random(2501); checks=Counter()
    # Closed endpoint entry and exit, protected conflicts, anchor only.
    U=allpair([F(0),F(10),F(20)],F(0),F(1),(0,1))
    for x,expected in [(12,(True,F(0),True)),(14,(False,F(2),False)),(10,(True,F(2),True))]:
        assert limits(U,{0:F(0),1:F(x)})==expected
    assert limits({}, {0:F(0)})==(True,None,True)
    assert limits(U,{0:F(0),1:F(14)},(0,1))==(False,None,True)
    # Two editable stations: touch is not rejection, two perturbations can add.
    U=allpair([F(0),F(10),F(20),F(30)],F(0),F(1),(0,1,2))
    y={0:F(0),1:F(9),2:F(21)};assert limits(U,y)==(True,F(0),True)
    y={0:F(0),1:F(8),2:F(22)};assert limits(U,y)==(False,F(1),False)
    for _ in range(180):
        n=rng.randint(3,6);ids=tuple(range(n-1));p=[F(0)]
        for i in range(1,n):p.append(p[-1]+rng.randint(1,15))
        d=F(rng.randint(0,3),10);e=F(rng.randint(0,6),2);y={0:F(0),**{i:p[i]+F(rng.randint(-20,20),2) for i in ids[1:]}};U=allpair(p,d,e,ids)
        valid,r,closed=limits(U,y);assert valid==compatible(U,y)
        radii={F(0),F(rng.randint(0,12),2)}
        if r is not None:radii|={r,max(0,r-F(1,1000)),r+F(1,1000)}
        for h in sorted(radii):
            lo,hi=uniform(y,h);a,b,_=validate_box([p],d,e,ids,lo,hi)
            stable=(a==b==(0,) if valid else a==b==())
            predicted=r is None or h<r or h==r and closed
            assert stable==predicted,(p,d,e,y,h,r,a,b);checks['radius_boundary_checks']+=1
        # Asymmetric independent coordinate box including anchor.
        lo={i:v-(F(rng.randint(0,10),3) if i else 0) for i,v in y.items()};hi={i:v+(F(rng.randint(0,10),3) if i else 0) for i,v in y.items()}
        validate_box([p],d,e,ids,lo,hi);checks['asymmetric_box_checks']+=1
    return dict(checks)

def main(root,out,prior):
    out.mkdir(exist_ok=True,parents=True);manifest=load_json(root/'MANIFEST.json')
    assert len(manifest)==65
    for a in manifest:
        b=(root/a['path']).read_bytes();assert len(b)==a['size'] and hashlib.sha256(b).hexdigest()==a['sha256'] and hashlib.md5(b).hexdigest()==a['md5']
    pr=load_json(root/'protocol.json');cases=pr['cases'];depth=list(map(int,pr['receiver_depths_m']));d=F(pr['slowness_fraction']);e=F(pr['reading_allowance_ms']);noises={k:[F(str(x)) for x in v] for k,v in pr['noise_ms'].items()}
    knots=[0,380,420,780,820,1200];sk=[F(1,2000),F(1,2000),F(1,2600),F(1,2600),F(1,3200),F(1,3200)]
    def sl(z):
        for a,b,u,v in zip(knots,knots[1:],sk,sk[1:]):
            if a<=z<=b:return u+(v-u)*F(z-a,b-a)
        raise ValueError(z)
    def vert(z):
        zz=[100]+[x for x in knots if 100<x<z]+[z];return 1000*sum((b-a)*(sl(a)+sl(b))/2 for a,b in zip(zz,zz[1:]))
    old=read_csv(root/'decision_audit.csv');old={(r['case'],int(float(r['grid_m'])),r['noise'],r['sites_m']):r for r in old if r['engine']=='ttcrpy'}
    prev={(r['case'],r['noise'],r['sites_m']):r for r in read_csv(prior/'posthoc_mesh_envelope.csv')};assert len(prev)==435
    rows=[];perpass=[];envelopes=[]
    for c in cases:
        cid=c['id'];pp=[[q9(F(z-100,1)*F(2,5) if c['medium']=='homogeneous' else vert(z))*F(f) for z in depth] for f in pr['catalogue_factors']]
        T={h:list(map(q9,np.load(root/f'{cid}_ray_{h}m.npz',allow_pickle=False)['arrival_ms'])) for h in (20,10,5)}
        for key in sorted(k for k in prev if k[0]==cid):
            _,noise,S=key;ids=(0,)+tuple(depth.index(int(s)) for s in S.split(';') if s);y={h:relative(T[h],ids,noises[noise]) for h in T};U=[allpair(p,d,e,ids) for p in pp]
            m={h:classify(U,y[h]) for h in T};r,closed,v=set_radius(U,y[10]);rf,cf,vf=set_radius(U,y[5]);
            for h in (10,5):assert m[h]==tuple(x[0] for x in json.loads(old[cid,h,noise,S]['intervals_json']))
            # A one-step-forward diagnostic: the guard is determined ONLY from 20m,10m inputs.
            # It is post-hoc in study design (5m results already existed), not prospective validation.
            rprev=max(abs(y[20][i]-y[10][i]) for i in ids);rnext=max(abs(y[10][i]-y[5][i]) for i in ids)
            lo,hi=uniform(y[10],rprev);a,b,iv=validate_box(pp,d,e,ids,lo,hi);stable=a==b;assert stable==(r is None or rprev<r or rprev==r and closed)
            contained=all(lo[i]<=y[5][i]<=hi[i] for i in ids)
            if stable and contained:assert m[10]==m[5]==a
            # Independent per-coordinate guard is more selective, without assuming that coarse errors enclose fine.
            rad={i:abs(y[20][i]-y[10][i]) for i in ids};cl={i:y[10][i]-rad[i] for i in ids};ch={i:y[10][i]+rad[i] for i in ids};ca,cb,_=validate_box(pp,d,e,ids,cl,ch);ccontained=all(cl[i]<=y[5][i]<=ch[i] for i in ids);cstable=ca==cb
            if cstable and ccontained:assert m[10]==m[5]==ca
            # Earlier two-mesh box is recovered independently. A new exact outer target union over this box.
            l={i:min(y[10][i],y[5][i]) for i in ids};h={i:max(y[10][i],y[5][i]) for i in ids};aa,bb,ii=validate_box(pp,d,e,ids,l,h)
            prior_row=prev[key];fmt=lambda s:';'.join(map(str,s));assert fmt(aa)==prior_row['guaranteed_through_box'] and fmt(bb)==prior_row['possible_in_box']
            for mesh in (10,5):
                for j,l0,h0 in json.loads(old[cid,mesh,noise,S]['intervals_json']):
                    x=next(t for t in ii if t[0]==j);assert x[1]<=F(l0)<=F(h0)<=x[2]
            def span(iv):return max(v[2] for v in iv)-min(v[1] for v in iv) if iv else None
            def s(x):return '' if x is None else str(x)
            def num(x):return '' if x is None else float(x)
            changed=m[10]!=m[5];status=old[cid,10,noise,S];rr=dict(case=cid,noise=noise,sites_m=S,selected=status['selected'],premises_10m=status['conditional_premises'],survivors_20m=fmt(m[20]),survivors_10m=fmt(m[10]),survivors_5m=fmt(m[5]),membership_changed=changed,stability_radius_10m_exact=s(r),stability_radius_10m_ms=num(r),boundary_stable_10m=closed,stability_radius_5m_exact=s(rf),stability_radius_5m_ms=num(rf),boundary_stable_5m=cf,coarse_uniform_guard_ms=float(rprev),fine_change_ms=float(rnext),fine_in_coarse_uniform_box=contained,uniform_guard_stable=stable,uniform_false_stable_prediction=stable and changed,fine_in_coarse_coordinate_box=ccontained,coordinate_guard_stable=cstable,coordinate_false_stable_prediction=cstable and changed,observed_pair_box_stable=aa==bb)
            rows.append(rr)
            for j,(valid,rp,cp) in enumerate(v):perpass.append(dict(case=cid,noise=noise,sites_m=S,pass_id=j,compatible_10m=valid,boundary='exit' if valid else 'entry',radius_exact=s(rp),radius_ms=num(rp),boundary_stable=cp))
            truth=T[5][-1]-T[5][0]-noises[noise][0];envelopes.append(dict(case=cid,noise=noise,sites_m=S,possible_passes=fmt(bb),guaranteed_passes=fmt(aa),all_box_hull_diameter_ms=num(span(ii)),intervals_exact=json.dumps([[j,str(l0),str(h0)] for j,l0,h0 in ii]),fine_comparator_in_box_union=any(l0<=truth<=h0 for j,l0,h0 in ii)))
    assert len(rows)==435;assert len(perpass)==1305
    def counts(a):
        return {'pairs':len(a),'membership_changes':sum(r['membership_changed'] for r in a),'uniform_guard_stable':sum(r['uniform_guard_stable'] for r in a),'uniform_guard_sensitive':sum(not r['uniform_guard_stable'] for r in a),'uniform_fine_inside':sum(r['fine_in_coarse_uniform_box'] for r in a),'uniform_false_stable':sum(r['uniform_false_stable_prediction'] for r in a),'uniform_sensitive_with_change':sum(not r['uniform_guard_stable'] and r['membership_changed'] for r in a),'coordinate_guard_stable':sum(r['coordinate_guard_stable'] for r in a),'coordinate_fine_inside':sum(r['fine_in_coarse_coordinate_box'] for r in a),'coordinate_false_stable':sum(r['coordinate_false_stable_prediction'] for r in a),'observed_pair_box_stable':sum(r['observed_pair_box_stable'] for r in a),'anchor_only':sum(r['sites_m']=='' for r in a)}
    summary={'scope':'Retrospective exact finite record-box stability, not discretization-error enclosure or physical validity. Coarse guard uses only 20/10m numbers, but protocol designed after R24C; 5m is not genuinely unseen.', 'verified_input_manifest':len(manifest),'synthetic_controls':synthetic_tests(),'graph_checks':'Each 435 x 3 box types x 3 named passes checked by direct latent-chain graph feasibility and corner enumeration; exact hull containment checked against both archived point intervals.','overall':counts(rows),'per_case':{c['id']:counts([r for r in rows if r['case']==c['id']]) for c in cases},'selected_only':counts([r for r in rows if r['selected']=='True']),'without_anchor_only':counts([r for r in rows if r['sites_m']!='']),'boundary_zero_count':sum(r['stability_radius_10m_ms']==0 for r in rows),'invariant_all_radii_count':sum(r['stability_radius_10m_ms']=='' for r in rows),'finite_radius_median_ms':float(np.median([r['stability_radius_10m_ms'] for r in rows if r['stability_radius_10m_ms']!=''])),'decision':'R25 separate numerical extension; R23 unchanged. Original waveform gate HOLD.'}
    save_csv(out/'stability_rows.csv',rows);save_csv(out/'pass_boundaries.csv',perpass);save_csv(out/'box_target_intervals.csv',envelopes);put(out/'summary.json',summary);print(json.dumps(summary,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('run',type=Path);a.add_argument('prior',type=Path);a.add_argument('out',type=Path);x=a.parse_args();main(x.run,x.out,x.prior)
