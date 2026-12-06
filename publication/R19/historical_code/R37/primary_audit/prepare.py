from pathlib import Path
import csv,hashlib,zipfile,io
R=Path(__file__).resolve().parent
expected={'1250F':('204','c287d49dabeaf3894c23750e6faae77d160a85f126ee6727d9017e1af29d3742'),'1265A':('208','4ee38abdde32a65e9721786de3a37009efc5d5ec325f678be261904dc62a1f56'),'U1337A':('321','692727cdaf485e081f8f23882bd813cf31acbee39cf7c156c7dca70e81c98ea6'),'U1437D':('350','cd4300b5f67dd7ca28ccff265f4b17ebb9aacfb3187cf72654048b022904da52'),'U1462C':('356','b97e39ed793fb71715752b41be28408df34eeec2e57b75058e60e8b6140eed04'),'U1467E':('359','529f834b5f4b2049c348a0a68de88a2fb7ad662a12d3ad97c380a97bf86d5386')}
rows=[]; parents=[];members=0
for w,(p,h) in expected.items():
 path=Path('/mnt/data')/f'114_earthQ_Independent_{w}.zip'; assert hashlib.sha256(path.read_bytes()).hexdigest()==h
 z=zipfile.ZipFile(path);assert z.testzip() is None;parents.append([w,path.name,h])
 for t in ['standard','vsp_ascii','documents']:
  n=f'{p}-{w}_{t}.zip';b=z.read(f'{w}/original_archives/{n}');(R/'archives'/n).write_bytes(b);a=zipfile.ZipFile(io.BytesIO(b));assert a.testzip() is None
  for m in a.namelist():
   if m.endswith('/'):continue
   name=f'{w}/extracted/{p}-{w}_{t}/{m}'
   assert a.read(m)==z.read(name),(w,m);members+=1
  rows.append([w,n,hashlib.sha256(b).hexdigest()])
for name,header,data in [('source_hashes.csv',['well','archive','sha256'],rows),('parent_hashes.csv',['well','archive','sha256'],parents)]:
 with open(R/name,'w',newline='') as f: writer=csv.writer(f);writer.writerow(header);writer.writerows(data)
print('Parent archive matches',len(parents),'inner archives',len(rows),'exact member parity',members)
