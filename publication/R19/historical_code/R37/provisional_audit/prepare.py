from pathlib import Path
import csv,hashlib,zipfile,io
R=Path(__file__).resolve().parent
expected={'1244E':('204','f58f3c9694c7a196ef00cc61a02a8cca54e828f8c6439c094061ffed172eb551'),'U1338B':('321','a1de91f79060ef315cb43b30fcffb97197d75f10816376697e1b4073345d5d70'),'U1386C':('339','0bce1e380426606c82b188ef0bc495ced39fb6c3e6164fc0a539f40ffc84fd6b'),'U1387C':('339','b4c0b59f8f08134b758fd6077c21883ed8208c0b74e69a98254b97aa0fb7c2ca')}
rows=[]; parents=[];members=0
for w,(p,h) in expected.items():
 path=Path('/mnt/data')/f'114_earthQ_Independent_{w}.zip'; assert hashlib.sha256(path.read_bytes()).hexdigest()==h
 z=zipfile.ZipFile(path);assert z.testzip() is None;parents.append([w,path.name,h])
 for t in ['standard']:
  n=f'{p}-{w}_{t}.zip';b=z.read(f'{w}/original_archives/{n}');(R/'archives'/n).write_bytes(b);a=zipfile.ZipFile(io.BytesIO(b));assert a.testzip() is None
  for m in a.namelist():
   if m.endswith('/'):continue
   name=f'{w}/extracted/{p}-{w}_{t}/{m}'
   assert a.read(m)==z.read(name),(w,m);members+=1
  rows.append([w,n,hashlib.sha256(b).hexdigest()])
for name,header,data in [('source_hashes.csv',['well','archive','sha256'],rows),('parent_hashes.csv',['well','archive','sha256'],parents)]:
 with open(R/name,'w',newline='') as f: writer=csv.writer(f);writer.writerow(header);writer.writerows(data)
print('Parent archive matches',len(parents),'inner archives',len(rows),'exact member parity',members)
