"""Constructed transport fixtures, not scientific observations or actual retrieval."""
import hashlib, io, json, tempfile, urllib.error
from pathlib import Path
from fetch_sources import retrieve
b=b'test fixture'; row={'filename':'fixture.bin','source_url':'https://example.invalid/source','size_bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
class Response(io.BytesIO):
    status=200;url=row['source_url'];headers={'Content-Type':'application/octet-stream'}
def opener(payload):return lambda *args,**kwargs: Response(payload)
checks={}
with tempfile.TemporaryDirectory() as t:
    p=Path(t)
    for label,payload,expected in [('exact',b,'BYTE_MATCH_SAVED'),('short',b[:-1],'BYTE_MISMATCH_NOT_SAVED'),('wrong_same_length',b[:-1]+b'X','BYTE_MISMATCH_NOT_SAVED'),('oversize',b+b'X','OVERSIZE_NOT_SAVED')]:
        q=p/label;q.mkdir();result=retrieve(row,q,opener(payload));assert result['status']==expected
        assert (q/row['filename']).exists()==(label=='exact')
        if label=='exact':assert (q/row['filename']).read_bytes()==b
        checks[label]=True
    def blocked(*args,**kwargs):raise urllib.error.HTTPError(row['source_url'],403,'Forbidden',{},None)
    q=p/'blocked';q.mkdir();r=retrieve(row,q,blocked);assert r['status']=='HTTP_ERROR' and r['http_status']==403 and not list(q.iterdir());checks['blocked']=True
    def dns(*args,**kwargs):raise urllib.error.URLError('simulated DNS failure')
    q=p/'dns';q.mkdir();r=retrieve(row,q,dns);assert r['status']=='UNAVAILABLE' and not list(q.iterdir());checks['dns']=True
    q=p/'existing';q.mkdir();(q/row['filename']).write_bytes(b'protected');r=retrieve(row,q,opener(b));assert r['status']=='UNAVAILABLE' and (q/row['filename']).read_bytes()==b'protected';checks['no_overwrite']=True
print(json.dumps(checks,indent=2))
