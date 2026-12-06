"""Independent correlation evaluator using scipy's direct convolution and prefix sums."""
from pathlib import Path
import argparse, csv, json, hashlib, numpy as np
from scipy.signal import correlate
import run

def corr(a,b,start,end,maxlag):
 a=np.asarray(a[start:end],float);a=a-a.mean();v=np.sqrt(np.dot(a,a));b=np.asarray(b[start-maxlag:end+maxlag],float)
 sums=np.r_[0.,np.cumsum(b)];s2=np.r_[0.,np.cumsum(b*b)];n=len(a)
 variances=np.maximum(0,s2[n:]-s2[:-n]-(sums[n:]-sums[:-n])**2/n)
 denom=v*np.sqrt(variances);cc=np.divide(correlate(b,a,mode='valid',method='direct'),denom,out=np.full(2*maxlag+1,-np.inf),where=denom>0)
 i=int(np.argmax(cc));c=float(cc[i]);l=i-maxlag
 if not np.isfinite(c) or np.count_nonzero(abs(cc-c)<=1e-12)!=1 or abs(l)==maxlag or c<.8:return None,c
 return l,c

def main(inputs,orig,output):
 # Known shift / sign and reverse controls, independent of field data.
 rng=np.random.default_rng(10101);a=rng.normal(size=256)
 checks=0
 for k in range(-19,20):
  b=np.roll(a,k)
  assert corr(a,b,70,170,20)[0]==k
  assert corr(b,a,70,170,20)[0]==-k
  assert run.corr(a,b,70,170,20)[0]==k
  checks+=3
 run.corr=corr;run.main(inputs,output)
 a=list(csv.DictReader((orig/'waveform_pairs.csv').open()));b=list(csv.DictReader((output/'waveform_pairs.csv').open()));assert len(a)==len(b)
 fields=[x for x in a[0] if not x.startswith('correlation_')];maxdiff=0.
 for x,y in zip(a,b):
  assert all(x[k]==y[k] for k in fields)
  for k in ['correlation_x','correlation_y','correlation_z','correlation_surface']:
   xx=float(x[k]);yy=float(y[k]);assert np.isfinite(xx)==np.isfinite(yy)
   if np.isfinite(xx):maxdiff=max(maxdiff,abs(xx-yy));assert abs(xx-yy)<=1.01e-8
 for name in ['summary.csv','member_inventory.csv','shot_crosswalk.csv','stack_crosswalk.csv','QA.json']:assert (orig/name).read_bytes()==(output/name).read_bytes(),name
 print(json.dumps({'independent_pairs':len(a),'independent_comparisons':len(a)*len(fields),'synthetic_shift_checks':checks,'max_rounded_corr_difference':maxdiff,'other_files_byte_identical':5},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,default=Path('/mnt/data'));p.add_argument('--orig',type=Path,default=Path('results'));p.add_argument('--out',type=Path,default=Path('independent_results'));a=p.parse_args();main(a.inputs,a.orig,a.out)
