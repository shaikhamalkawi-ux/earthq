import struct,zipfile, numpy as np, re,datetime as dt
from pathlib import Path
root=Path('/mnt/data/earthQ_R37/evidence/raw')
def traces(a):
 ns=struct.unpack_from('>H',a,3220)[0]; assert struct.unpack_from('>H',a,3224)[0]==1
 assert (len(a)-3600)%(240+4*ns)==0
 hs=[];ts=[]
 for i in range(3600,len(a),240+4*ns):
  b=a[i:i+240]; h=lambda k:struct.unpack_from('>h',b,k-1)[0];j=lambda k:struct.unpack_from('>i',b,k-1)[0]
  v=np.frombuffer(a[i+240:i+240+4*ns],'>u4').astype(np.uint32);mant=v&0xffffff; exp=((v>>24)&127).astype(int)-64; x=mant.astype(float)*np.power(16.,exp)/2**24; x[(v>>31)>0]*=-1;assert np.isfinite(x).all()
  hs.append(dict(seq=j(1),id=j(9),depth=j(53),elev=j(41),pick=j(105),raw=j(233),delay=h(109),scale=h(69),clock=(h(157),h(159),h(161),h(163),h(165)),fold=h(31)));ts.append(x)
 return hs,np.array(ts)
if __name__=='__main__':
 for well in ['1247B','U1421A']:
  with zipfile.ZipFile('/mnt/data/'+('204-1247B' if well=='1247B' else '341-U1421A')+'_vsp_segy.zip') as z:
   print('\n',well)
   pat='vertical-shots-traces-z' if well=='1247B' else 'raw_shot_geo_z'; s='vertical-surface' if well=='1247B' else 'raw_shot_s1'; st='vertical-stacks-traces-z' if well=='1247B' else 'raw_stack_geo_z'
   H,X=traces(z.read(next(n for n in z.namelist() if pat in n)));S,Y=traces(z.read(next(n for n in z.namelist() if s in n)));K,Z=traces(z.read(next(n for n in z.namelist() if st in n)));
   print('shot counts',len(H),'station unique',sorted(set(h['depth'] for h in H)));print('matching clocks, id',sum(h['clock']==q['clock'] and h['id']==q['id'] for h,q in zip(H,S)))
   print('source picks',sorted(set(q['pick'] for q in S)));print('first 5 traces peak indices',[(np.argmax(abs(x[:1200])),np.argmax(abs(y[:200]))) for x,y in zip(X[:5],Y[:5])]); print('stack headers',K)
   print('counts groups',[(d,sum(h['depth']==d for h in H)) for d in sorted(set(h['depth'] for h in H))]);print('peak stack',[(h['depth'],h['pick'],h['delay'],np.argmax(abs(x[:1200]))) for h,x in zip(K,Z)])
