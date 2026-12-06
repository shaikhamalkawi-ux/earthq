"""R24 pilot. Synthetic engineering simulation only; R23 manuscript unchanged."""
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
import argparse, csv, json, traceback, sys, platform, importlib.metadata as im
import numpy as np
sys.path.insert(0,str(Path(__file__).parent/'src'))
from checkshot_reference import q, project
from graph_reference import target_diameter, worst_survivors, pair_deficits

# Prespecified before external simulations. Coordinates metres; time milliseconds.
DEPTHS=np.arange(200.,1001.,100.); BX=800.; SZ=100.; DOMAIN=(1600.,1200.)
STEPS=(20.,10.,5.); DELTA=F('0.02'); E=F(1); GOAL_W=F(10); GOAL_G=1
ANCHOR=0; TARGET=len(DEPTHS)-1; CAND=tuple(range(1,TARGET)); BUDGET=2
NOISE={'none':[0]*9,'bounded':[0.5,-0.5,0.25,-0.75,0,0.75,-0.25,0.5,-0.5],
       'timing_fault_900m':[0,0,0,0,0,0,0,25,0]}
CASES=[dict(id='H_vertical',medium='homogeneous',offset=0,analytic=True),
       dict(id='L_vertical',medium='layered',offset=0,analytic=True),
       dict(id='H_offset',medium='homogeneous',offset=300,analytic=True),
       dict(id='L_offset',medium='layered',offset=300,analytic=False),
       dict(id='L_lens',medium='lens',offset=0,analytic=False)]
# Smooth transition slowness (s/m), piecewise linear in z.
ZK=np.array([0,380,420,780,820,1200.]); SK=np.array([1/2000,1/2000,1/2600,1/2600,1/3200,1/3200])
RECV=np.c_[np.full(len(DEPTHS),BX),DEPTHS]
CONFIG={'scope':'constructed 2-D isotropic acoustic medium; no field validation', 'domain_m':DOMAIN,'source_depth_m':SZ,'borehole_x_m':BX,'receiver_depths_m':DEPTHS.tolist(),'cases':CASES,'grid_m':STEPS,'slowness_fraction':str(DELTA),'reading_allowance_ms':str(E),'minimum_exclusion':GOAL_G,'maximum_full_diameter_ms':str(GOAL_W),'max_additional_sites':BUDGET,'catalogue_factors':['1','0.94','1.06'],'noise_ms':NOISE,'slowness_knots_z_m':ZK.tolist(),'slowness_knots_s_m':SK.tolist(),'lens':'multiply slowness by 1-0.30 exp(-((x-735)/125)^2-((z-650)/175)^2)','ray_gates':{'analytic_absolute_max_ms':0.5,'fine_medium_absolute_max_ms':1.0,'fine_medium_relative_max_ms':1.0,'must_improve_or_within_0.25_ms':True},'waveform_diagnostic':{'frequency_kHz':0.025,'end_ms':1000,'space_order':8,'nbl_m':200,'peak_window':'distance/global_vmax to distance/global_vmin plus source peak +/-20 ms','fine_medium_relative_max_ms':2.0,'fine_vs_ray_relative_max_ms':5.0,'not_first_arrival_truth':True}}

def dump(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def writecsv(p,rows):
    if not rows:return
    cols=list(dict.fromkeys(k for r in rows for k in r));
    with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
def scalar(v):return float(v) if v is not None else None
def frac(v):return F(format(float(v),'.9f'))
def src(c):return np.array([BX-c['offset'],SZ])
def slowness(c,x,z):
    X,Z=np.meshgrid(x,z,indexing='ij');s=np.full_like(X,1/2500.) if c['medium']=='homogeneous' else np.interp(Z,ZK,SK)
    if c['medium']=='lens':s=s*(1-.30*np.exp(-((X-735)/125)**2-((Z-650)/175)**2))
    return np.ascontiguousarray(s,dtype=np.float64)
def vertical(z):
    a=np.r_[SZ,ZK[(ZK>SZ)&(ZK<z)],z];v=np.interp(a,ZK,SK);return float(np.sum(np.diff(a)*(v[:-1]+v[1:])/2)*1000)
def nominal(c):return (DEPTHS-SZ)/2.5 if c['medium']=='homogeneous' else np.array([vertical(z) for z in DEPTHS])
def analytic(c):
    if not c['analytic']:return None
    return np.linalg.norm(RECV-src(c),axis=1)/2.5 if c['medium']=='homogeneous' else nominal(c)
def catalogue(c):
    return [[frac(t)*f for t in nominal(c)] for f in (F(1),F('.94'),F('1.06'))]
def plan(c):
    p=catalogue(c);ds=[DELTA]*len(p);rows=[]
    # Plan from catalogue, not simulated observations (origin invariant, anchor=0).
    for k in range(BUDGET+1):
        for S in combinations(CAND,k):
            W=target_diameter(p,ds,E,{ANCHOR:0},S,TARGET);G=len(p)-worst_survivors(p,ds,E,{ANCHOR:0},S)
            rows.append({'sites':S,'W':W,'G':G})
    choices=[r for r in rows if r['W']<=GOAL_W and r['G']>=GOAL_G]
    return rows,min(choices,key=lambda r:(len(r['sites']),r['W'],-r['G'],r['sites'])) if choices else None

def audit(c,t,engine,mesh,designs,chosen,gate):
    p=catalogue(c);ds=[DELTA]*len(p);n=len(t);T=list(map(frac,t));allrows=[]
    latent_compatible=[j for j,r in enumerate(p) if not any(pair_deficits(r,DELTA,0,dict(enumerate(T))).values())]
    for noise,err in NOISE.items():
        y={i:T[i]+frac(err[i]) for i in range(n)};bounded=all(abs(frac(v))<=E for v in err)
        for r in designs:
            ids=(ANCHOR,)+r['sites'];obs={i:y[i] for i in ids};survivors=project(p,ds,E,obs); intervals=[]
            for j,_,_ in survivors:
                a=p[j];B=lambda i,k:a[k]-a[i]+DELTA*abs(a[k]-a[i]);lo=max(y[i]-y[ANCHOR]-B(TARGET,i)-E for i in ids);hi=min(y[i]-y[ANCHOR]+B(i,TARGET)+E for i in ids);assert lo<=hi;intervals.append((j,lo,hi))
            width=max(v[2] for v in intervals)-min(v[1] for v in intervals) if intervals else None
            truth=T[TARGET]-y[ANCHOR];covered=any(lo<=truth<=hi for _,lo,hi in intervals) if intervals else False
            conditional=bool(latent_compatible) and bounded
            if conditional:assert intervals and covered and width<=r['W'] and len(p)-len(intervals)>=r['G'],(c,engine,mesh,noise,r)
            # Exclusion/width theorem applies to ANY nonempty recorded model union, even out of support.
            if intervals:assert width<=r['W'] and len(p)-len(intervals)>=r['G']
            allrows.append(dict(case=c['id'],engine=engine,grid_m=mesh,admission=gate,noise=noise,sites_m=';'.join(str(int(DEPTHS[i])) for i in r['sites']),count=len(r['sites']),selected=bool(chosen and r['sites']==chosen['sites']),guaranteed_G=r['G'],prospective_W_ms=scalar(r['W']),latent_compatible_labels=';'.join(map(str,latent_compatible)),all_errors_within_E=bounded,conditional_premises=conditional,realized_survivors=len(intervals),status='NONEMPTY' if intervals else 'REVIEW',realized_W_ms=scalar(width),target_truth_relative_ms=scalar(truth),truth_in_union=covered,intervals_json=json.dumps([[j,str(lo),str(hi)] for j,lo,hi in intervals]),max_pair_deficit_ms=float(max((max(pair_deficits(a,DELTA,E,obs).values(),default=F(0)) for a in p),default=F(0)))))
    return allrows

def ray(c,h):
    from ttcrpy import rgrid
    x=np.arange(0,DOMAIN[0]+h/2,h);z=np.arange(0,DOMAIN[1]+h/2,h);s=slowness(c,x,z)
    g=rgrid.Grid2d(x,z,cell_slowness=False,method='FSM',weno=True,eps=1e-9,maxit=500,n_threads=1,tt_from_rp=False)
    sources=np.tile(src(c),(len(RECV),1));t=np.asarray(g.raytrace(sources,RECV,slowness=s),dtype=float).reshape(-1)*1000
    assert t.shape==DEPTHS.shape and np.isfinite(t).all() and (t>0).all()
    return t,x,z,s

def wave(c,h):
    from examples.seismic import Model, AcquisitionGeometry
    from examples.seismic.acoustic import AcousticWaveSolver
    from devito import configuration
    configuration['log-level']='WARNING'
    x=np.arange(0,DOMAIN[0]+h/2,h);z=np.arange(0,DOMAIN[1]+h/2,h);s=slowness(c,x,z);vp=np.ascontiguousarray(1/(1000*s),dtype=np.float32)
    model=Model(vp=vp,origin=(0.,0.),shape=vp.shape,spacing=(h,h),space_order=8,nbl=int(np.ceil(200/h)),bcs='damp',dtype=np.float32)
    geo=AcquisitionGeometry(model,RECV.astype(np.float32),src(c)[None,:].astype(np.float32),0.,1000.,f0=.025,src_type='Ricker')
    solver=AcousticWaveSolver(model,geo,space_order=8);rec,_,_=solver.forward()
    data=np.array(rec.data,copy=True);times=np.asarray(rec.time_range.time_values,dtype=float) if hasattr(rec,'time_range') else np.asarray(geo.time_axis.time_values,dtype=float)
    times=times[:len(data)];assert data.shape==(len(times),len(DEPTHS)) and np.isfinite(data).all()
    # Windowed absolute pressure peak, not eikonal first arrival. Fixed physical window, independent of ray results.
    source_sig=np.asarray(geo.src.data).reshape(-1);source_axis=np.asarray(geo.time_axis.time_values);peak=float(source_axis[np.argmax(np.abs(source_sig))]);dist=np.linalg.norm(RECV-src(c),axis=1);lo=dist*np.min(s)*1000+peak-20;hi=dist*np.max(s)*1000+peak+20
    picks=[];edge=[]
    for j in range(len(RECV)):
        idx=np.where((times>=lo[j])&(times<=hi[j]))[0];assert len(idx)>2
        k=idx[np.argmax(abs(data[idx,j]))];assert abs(data[k,j])>0
        picks.append(float(times[k]-peak));edge.append(bool(k==idx[0] or k==idx[-1]))
    return np.array(picks),data,times,source_sig,source_axis,edge

def main(out,mode):
    out.mkdir(parents=True,exist_ok=True);dump(out/'protocol.json',CONFIG); allrows=[];arrivals=[];gates=[];plans=[];errors=[]; wave_rows=[]
    versions={'python':sys.version,'platform':platform.platform()}
    for pkg in ('numpy','scipy','devito','ttcrpy','matplotlib'):
        try:versions[pkg]=im.version(pkg)
        except im.PackageNotFoundError:versions[pkg]='not installed'
    dump(out/'versions.json',versions)
    for c in CASES:
        designs,chosen=plan(c)
        for r in designs:plans.append(dict(case=c['id'],sites_m=';'.join(str(int(DEPTHS[i])) for i in r['sites']),count=len(r['sites']),W_ms=scalar(r['W']),W_exact=str(r['W']),G=r['G'],selected=bool(chosen and r['sites']==chosen['sites'])))
        an=analytic(c)
        if an is not None:allrows+=audit(c,an,'analytic_control',None,designs,chosen,'ANALYTIC_ONLY')
        if mode=='analytic':continue
        rays={};waves={};edge={}
        for h in STEPS:
            try:
                t,x,z,s=ray(c,h);rays[h]=t
                np.savez_compressed(out/f'{c["id"]}_ray_{int(h)}m.npz',x_m=x,z_m=z,slowness_s_per_m=s,source_m=src(c),receiver_m=RECV,arrival_ms=t)
                for d,a in zip(DEPTHS,t):arrivals.append(dict(case=c['id'],grid_m=h,depth_m=d,ray_ms=a))
            except Exception as exc:errors.append(dict(case=c['id'],engine='ttcrpy',grid_m=h,error=str(exc),trace=traceback.format_exc()));print(errors[-1]['error'],flush=True)
            try:
                t,a,times,ss,st,ed=wave(c,h);waves[h]=t;edge[h]=ed
                np.savez_compressed(out/f'{c["id"]}_wave_{int(h)}m.npz',time_ms=times,traces=a,source_wavelet=ss,source_time_ms=st,peak_diagnostic_ms=t,edge_pick=ed,source_m=src(c),receiver_m=RECV)
                for d,p,e in zip(DEPTHS,t,ed):wave_rows.append(dict(case=c['id'],grid_m=h,depth_m=d,windowed_peak_minus_source_ms=p,edge_pick=e))
            except Exception as exc:errors.append(dict(case=c['id'],engine='Devito',grid_m=h,error=str(exc),trace=traceback.format_exc()));print(errors[-1]['error'],flush=True)
        if len(rays)==3:
            a,b,d=[rays[h] for h in STEPS];rel=lambda t:t-t[0];coarse=float(np.max(abs(a-b)));fine=float(np.max(abs(b-d)));rrel=float(np.max(abs(rel(b)-rel(d))));ana=float(np.max(abs(d-an))) if an is not None else None
            gate=fine<=1 and rrel<=1 and (fine<=coarse or fine<=.25) and (ana is None or ana<=.5)
            gs='PASS_NUMERICAL_GATE' if gate else 'HOLD_NUMERICAL_GATE';gates.append(dict(case=c['id'],engine='ttcrpy',coarse_medium_ms=coarse,medium_fine_ms=fine,relative_medium_fine_ms=rrel,analytic_max_ms=ana,status=gs))
            for h in STEPS[1:]:allrows+=audit(c,rays[h],'ttcrpy',h,designs,chosen,gs)
        else:gates.append(dict(case=c['id'],engine='ttcrpy',status='HOLD_INCOMPLETE'))
        if len(waves)==3:
            rel=lambda t:t-t[0];v=float(np.max(abs(rel(waves[10.])-rel(waves[5.]))));diff=float(np.max(abs(rel(waves[5.])-rel(rays[5.])))) if 5. in rays else None
            ok=v<=2 and diff is not None and diff<=5 and not any(edge[5.]);gates.append(dict(case=c['id'],engine='Devito_peak_diagnostic',relative_medium_fine_ms=v,relative_vs_ray_ms=diff,edge_pick=any(edge[5.]),status='PASS_DIAGNOSTIC_GATE' if ok else 'HOLD_DIAGNOSTIC_GATE'))
        else:gates.append(dict(case=c['id'],engine='Devito_peak_diagnostic',status='HOLD_INCOMPLETE'))
        print(c['id'],'finished',flush=True)
    writecsv(out/'plans.csv',plans);writecsv(out/'decision_audit.csv',allrows);writecsv(out/'ray_arrivals.csv',arrivals);writecsv(out/'wave_peak_diagnostics.csv',wave_rows);writecsv(out/'numerical_gates.csv',gates);dump(out/'engine_errors.json',errors)
    # Aggregate only selected decisions; include every case/variant and retain all-design ledger.
    selected=[r for r in allrows if r['selected']];writecsv(out/'selected_plan_outcomes.csv',selected)
    qualified=[r for r in allrows if r['conditional_premises']];summary={'run_mode':mode,'analytic_controls':sum(c['analytic'] for c in CASES),'audit_rows':len(allrows),'conditional_premise_rows':len(qualified),'conditional_violations':sum(not r['truth_in_union'] or r['status']=='REVIEW' for r in qualified),'engine_errors':len(errors),'external_ray_gates':sum(r.get('status')=='PASS_NUMERICAL_GATE' for r in gates),'waveform_diagnostic_gates':sum(r.get('status')=='PASS_DIAGNOSTIC_GATE' for r in gates),'admission':'PILOT_ONLY; no automatic manuscript change; physical validation not established'};dump(out/'summary.json',summary);print(summary,flush=True)
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    fig,axs=plt.subplots(1,5,figsize=(15,4),layout='constrained')
    for ax,c in zip(axs,CASES):
        x=np.arange(0,1601,10.);z=np.arange(0,1201,10.);v=1/slowness(c,x,z);im0=ax.imshow(v.T,extent=(0,1600,1200,0),vmin=1800,vmax=4600,cmap='viridis',aspect='auto');ax.scatter(*src(c),marker='*',c='orange',s=70);ax.scatter(RECV[:,0],RECV[:,1],c='white',s=10);ax.set_title(c['id']);ax.set_xlabel('x (m)')
    axs[0].set_ylabel('depth (m)');fig.colorbar(im0,ax=axs,label='velocity (m/s)');fig.savefig(out/'velocity_models.png',dpi=170);plt.close(fig)
    if arrivals:
        fig,axs=plt.subplots(1,5,figsize=(15,4),layout='constrained');
        for ax,c in zip(axs,CASES):
            for h in STEPS:
                a=[r for r in arrivals if r['case']==c['id'] and r['grid_m']==h]
                if a:ax.plot([r['ray_ms'] for r in a],[r['depth_m'] for r in a],'.-',label=f'{h:g} m')
            an=analytic(c)
            if an is not None:ax.plot(an,DEPTHS,'k--',label='analytic')
            ax.invert_yaxis();ax.set_title(c['id']);ax.set_xlabel('arrival (ms)');ax.legend(fontsize=7)
        axs[0].set_ylabel('depth (m)');fig.savefig(out/'ray_convergence.png',dpi=170);plt.close(fig)
    for c in CASES:
        p=out/f'{c["id"]}_wave_5m.npz'
        if not p.exists():continue
        v=np.load(p);a=v['traces'];a=a/np.maximum(np.max(abs(a),axis=0),1e-30);fig,ax=plt.subplots(figsize=(8,5),layout='constrained')
        for j,d in enumerate(DEPTHS):ax.plot(v['time_ms'],d+35*a[:,j],lw=.7)
        ax.invert_yaxis();ax.set(xlabel='Time (ms)',ylabel='Receiver depth (m)',title=c['id']+' — synthetic Devito pressure traces (normalized individually)');fig.savefig(out/f'{c["id"]}_waveforms.png',dpi=170);plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--mode',choices=['analytic','external'],default='external');a=p.parse_args();main(a.out,a.mode)
