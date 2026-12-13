#!/usr/bin/env python3
"""Exact represented-decimal E18 compatibility and station review, stdlib only.
No physical error calibration. Six exact input objects; no legacy result dependencies.
"""
import argparse,bisect,csv,hashlib,itertools,json
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path

def demand(ok, message):
    if not ok: raise ValueError(message)
def sha(b): return hashlib.sha256(b).hexdigest()
def load(root, manifest):
    out={}
    for r in manifest:
        b=(root/r['filename']).read_bytes()
        demand(len(b)==r['bytes'] and sha(b)==r['sha256'],'Source mismatch: '+r['filename'])
        out[r['filename']]=b
    return out

def curve(b):
    ls=b.decode('ascii').splitlines()
    demand(ls[4].split()[:2]==['DEPTH_WMSF','DTCO'] and ls[5].split()[:2]==['m','us/ft'],'Column/unit mismatch')
    a=[list(map(Q,l.split()[:2])) for l in ls[6:] if l.strip()]; z=[r[0] for r in a]; d=[r[1]/Q('304.8') for r in a]
    demand(len(z)>=2 and all(0<j-i<=1 for i,j in zip(z,z[1:])) and min(d)>0,'Invalid support')
    c=[Q(0)]
    for i in range(len(z)-1): c.append(c[-1]+(z[i+1]-z[i])*(d[i]+d[i+1])/2)
    def value(x):
        demand(z[0]<=x<=z[-1],'Extrapolation')
        i=min(bisect.bisect_right(z,x)-1,len(z)-2); h=x-z[i]
        return c[i]+h*d[i]+h*h*(d[i+1]-d[i])/(2*(z[i+1]-z[i]))
    return z[0],z[-1],value

def parse_s2(b):
    r={}
    for l in b.decode('ascii').splitlines()[1:]:
        if not l.strip():continue
        a=l.split(); demand(len(a)==14,'Unexpected S2 columns'); z=Q(a[0]); y=[1000*Q(t) for t in a[3:] if t!='99.9999']; m=1000*Q(a[2]); demand(z not in r and bool(y),'Duplicate/empty S2 row'); demand(abs(sum(y)/len(y)-m)<=Q('0.05'),'Published mean inconsistent'); r[z]=(m,min(y),max(y),len(y))
    demand(len(r)==48 and sum(x[3] for x in r.values())==292,'S2 cardinality mismatch'); return r

def maximum_antichain(vertices,order):
    """Kuhn augmenting paths; independent upper certificate = matching chain partition."""
    v=tuple(sorted(vertices)); vs=set(v); match_r={}
    def augment(i,seen):
        for j in sorted(order[i]&vs):
            if j in seen:continue
            seen.add(j)
            if j not in match_r or augment(match_r[j],seen):
                match_r[j]=i;return True
        return False
    for i in v: augment(i,set())
    match_l={i:j for j,i in match_r.items()}
    # Alternating reachability from unmatched left vertices.
    L=set(v)-set(match_l); R=set(); todo=list(sorted(L))
    while todo:
        i=todo.pop()
        for j in order[i]&vs:
            if match_l.get(i)==j or j in R:continue
            R.add(j)
            if j in match_r and match_r[j] not in L: L.add(match_r[j]); todo.append(match_r[j])
    A=L-R; chains=[]
    for i in sorted(vs-set(match_r)):
        ch=[i]
        while ch[-1] in match_l:
            demand(match_l[ch[-1]] not in ch,'Cycle in chain'); ch.append(match_l[ch[-1]])
        chains.append(ch)
    flat=[i for ch in chains for i in ch]
    demand(len(flat)==len(vs) and set(flat)==vs and len(chains)==len(A)==len(v)-len(match_r),'Invalid primal/dual cardinality')
    demand(all(not(order[i]&A) for i in A),'Non-antichain')
    demand(all(j in order[i] for ch in chains for i,j in zip(ch,ch[1:])),'Invalid chain')
    return A,chains

def review(s,a,b,d,E):
    n=len(s); p=[b[i]-E-s[i] for i in range(n)];q=[a[i]+E-s[i] for i in range(n)]
    valid={i for i in range(n) if p[i]<=q[i]}; local=set(range(n))-valid
    order=[{j for j in valid if p[i]>q[j]+d*abs(s[i]-s[j])} if i in valid else set() for i in range(n)]
    demand(all(order[j]<=order[i] for i in valid for j in order[i]) and all(i not in order[i] for i in valid),'Not a strict order')
    adj=[{j for j in valid if j in order[i] or i in order[j]} for i in range(n)]
    A,chains=maximum_antichain(valid,order); size=len(A)
    def protect(P):
        if not P<=valid or any(adj[i]&P for i in P):return None
        allowed=valid-P-set().union(*(adj[i] for i in P)); aa,cc=maximum_antichain(allowed,order); return aa|P,cc
    forced=set(local)
    for i in sorted(valid):
        aa,cc=protect({i})
        if len(aa)<size:forced.add(i)
    pp=protect({0,n-1})
    return A,chains,local,forced,order,pp

def threshold(s,a,b,d):
    return max(Q(0),max(b[j]-a[i]-(s[j]-s[i])-d*abs(s[j]-s[i]) for i in range(len(s)) for j in range(len(s)))/2)

def run(inputs,output):
    output.mkdir(parents=True,exist_ok=False); root=Path(__file__).parent
    config=json.loads((root/'protocol.json').read_text(),parse_float=Q); manifest=json.loads((root/'source_manifest.json').read_text()); raw=load(inputs,manifest)
    obs=parse_s2(raw.pop('ggge1419-sup-0003-ts02.txt')); curves={n:curve(b) for n,b in raw.items()}; out=[]; cert=[]; th=[]; caseout=[]
    for c in config['cases']:
        names=c['profiles']; shifts=config['depth_scenarios_m']; low=max(Q(269),max(curves[k][0] for k in names))-min(shifts); high=min(curves[k][1] for k in names)-max(shifts); z=[x for x in obs if low<=x<=high and (c['ceiling'] is None or x<=c['ceiling'])]; demand(z==sorted(z) and len(z)>=4,'Station order/support'); caseout.append({'case':c['name'],'common_depths':';'.join(str(float(x)) for x in z)})
        mu=[obs[x][0]-obs[z[0]][0] for x in z]; a=[obs[x][1]-obs[z[0]][0] for x in z]; b=[obs[x][2]-obs[z[0]][0] for x in z]; n=len(z)
        for h,name,d in itertools.product(shifts,names,config['delta']):
            s=[curves[name][2](x+h) for x in z]; s=[x-s[0] for x in s]; e=threshold(s,a,b,d); m=threshold(s,mu,mu,d); key={'case':c['name'],'profile':name,'depth_shift_m':float(h),'delta':float(d)}; th.append(dict(key,mean_required_E_ms=str(m),all_pick_required_E_ms=str(e)))
            for E in config['E_ms']:
                A,chains,local,forced,order,pp=review(s,a,b,d,E); demand((len(A)==n)==(E>=e),'Threshold and antichain disagree')
                idx=lambda S:';'.join(str(float(z[i])) for i in sorted(S))
                out.append(dict(key,E_ms=float(E),stations=n,mean_compatible=E>=m,full_pick_compatible=E>=e,local_infeasible=len(local),cross_edges_after_local=sum(map(len,order)),min_withheld=n-len(A),extra_withheld_beyond_local=n-len(A)-len(local),one_optimal_withheld_depths=idx(set(range(n))-A),forced_withheld_depths=idx(forced),local_infeasible_depths=idx(local),protected_anchor_target_min_withheld='' if pp is None else n-len(pp[0]),protected_feasible=pp is not None))
                cert.append(dict(key,E_ms=float(E),antichain_indices=sorted(A),chain_partition=chains,forced_local_indices=sorted(local),protected_antichain_indices=None if pp is None else sorted(pp[0]),protected_residual_chains=None if pp is None else pp[1]))
    demand(len(out)==486 and len(th)==81,'Unexpected scenario count')
    def write(name,rows):
        with (output/name).open('x',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    write('EXACT_THRESHOLDS.csv',th);write('EXACT_REVIEW.csv',out);write('CASE_CATALOGUE.csv',caseout);(output/'CHAIN_CERTIFICATES.json').write_text(json.dumps(cert,indent=2)+'\n')
    focus=[r for r in out if r['E_ms']==1 and r['delta']!=0];fail=[r for r in focus if not r['full_pick_compatible']]; summary={'inputs':len(manifest),'scenarios':len(out),'thresholds':len(th),'nonzero_delta_E1':{'settings':len(focus),'mean_compatible':sum(r['mean_compatible'] for r in focus),'all_pick_compatible':sum(r['full_pick_compatible'] for r in focus),'local_only':sum(r['local_infeasible']>0 and r['extra_withheld_beyond_local']==0 for r in fail),'cross_only':sum(r['local_infeasible']==0 for r in fail),'both':sum(r['local_infeasible']>0 and r['extra_withheld_beyond_local']>0 for r in fail),'omission_counts':dict(Counter(r['min_withheld'] for r in focus))},'scope':'Exact represented input decimal arithmetic only; no physical error or field validation.'};(output/'SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('inputs',type=Path);p.add_argument('output',type=Path);x=p.parse_args();run(x.inputs,x.output)
