import csv, json, argparse
from pathlib import Path

def main(p):
 rows=list(csv.DictReader((p/'waveform_pairs.csv').open()));out=[];station=[]
 for well in ['1247B','U1421A']:
  a=[r for r in rows if r['well']==well];b=[r for r in a if r['three_axis_pass']=='1' and r['lag_surface']!='']
  for c in (.8,.9,.95,.98):
   u=[r for r in b if min(float(r['correlation_'+x]) for x in ('x','y','z','surface'))>=c];large=[r for r in u if float(r['raw_z_discrepancy_ms'])>100]
   out.append(dict(well=well,min_correlation=c,eligible=len(a),admitted=len(u),large_gt100=len(large),stations_with_admitted=len({r['depth_m'] for r in u}),stations_with_large=len({r['depth_m'] for r in large}),max_abs_z_lag_ms=max([abs(int(r['lag_z'])) for r in u],default='')))
  for d in sorted({r['depth_m'] for r in a},key=float):
   c=[r for r in a if r['depth_m']==d];u=[r for r in b if r['depth_m']==d];large=[r for r in u if float(r['raw_z_discrepancy_ms'])>100];station.append(dict(well=well,depth_m=d,eligible_pairs=len(c),admitted_pairs=len(u),large_pairs=len(large),max_abs_raw_z_discrepancy_ms=max([float(r['raw_z_discrepancy_ms']) for r in u],default='')))
 for name,rr in [('sensitivity.csv',out),('station_summary.csv',station)]:
  with (p/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
 print(json.dumps(out,indent=2))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--results',type=Path,default=Path('results'));main(a.parse_args().results)
