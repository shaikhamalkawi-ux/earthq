#!/usr/bin/env python3
"""Bounded source retrieval. Writes verified members locally, never uploads them.
Requires requests; exact archive metadata is rechecked; whole archive identity is not claimed.
"""
import argparse, csv, hashlib, io, json, os, re, tempfile, zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse
import requests

BLOCK = 256 * 1024
HERE = Path(__file__).resolve().parent

class Budget:
    def __init__(self, limit, max_requests=900):
        self.limit, self.max_requests, self.used, self.calls = limit, max_requests, 0, 0

class RangeFile(io.RawIOBase):
    def __init__(self, session, url, size, budget, per_record=48*1024**2):
        super().__init__()
        self.session, self.url, self.size, self.budget = session, url, size, budget
        self.pos, self.cache, self.used, self.per_record = 0, {}, 0, per_record
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, offset, whence=0):
        if whence not in (0,1,2): raise ValueError('invalid whence')
        p = offset if whence==0 else self.pos+offset if whence==1 else self.size+offset
        if p < 0: raise ValueError('negative seek')
        self.pos=p; return p
    def block(self, i):
        if i in self.cache: return self.cache[i]
        lo=i*BLOCK; hi=min(self.size-1,lo+BLOCK-1); n=hi-lo+1
        if n<=0: return b''
        b=self.budget
        if b.used+n>b.limit or self.used+n>self.per_record or b.calls>=b.max_requests:
            raise RuntimeError('transfer budget exhausted')
        b.calls+=1
        with self.session.get(self.url,headers={'Range':f'bytes={lo}-{hi}','Accept-Encoding':'identity'},stream=True,timeout=(15,60)) as r:
            if r.status_code!=206: raise RuntimeError(f'HTTP {r.status_code}: range unavailable, full archive refused')
            if r.headers.get('Content-Range')!=f'bytes {lo}-{hi}/{self.size}': raise RuntimeError('unexpected Content-Range')
            data=bytearray()
            for chunk in r.iter_content(65536):
                b.used+=len(chunk); self.used+=len(chunk); data.extend(chunk)
                if len(data)>n or b.used>b.limit or self.used>self.per_record: raise RuntimeError('range response exceeds budget')
            if len(data)!=n: raise RuntimeError('truncated range')
        self.cache[i]=bytes(data); return self.cache[i]
    def read(self,n=-1):
        if self.pos>=self.size: return b''
        if n is None or n<0: n=self.size-self.pos
        n=min(n,self.size-self.pos); parts=[]
        while n:
            i,off=divmod(self.pos,BLOCK); b=self.block(i); take=min(n,len(b)-off)
            if take<=0: raise IOError('short block')
            parts.append(b[off:off+take]); self.pos+=take; n-=take
        return b''.join(parts)

def safe_member(root, archive, member):
    if Path(archive).name!=archive or archive in ('','.','..') or '\\' in archive: raise ValueError('unsafe archive name')
    p=PurePosixPath(member)
    if p.is_absolute() or '..' in p.parts or '\\' in member or not p.parts: raise ValueError('unsafe member name')
    out=(root/archive).joinpath(*p.parts).resolve()
    if not out.is_relative_to(root): raise ValueError('unsafe destination')
    return out

def extract(z,row,root):
    name=row['remote_member']; n=int(row['bytes']); expected=row['expected_member_sha256']
    if not re.fullmatch('[0-9a-f]{64}',expected) or n<0: raise ValueError('invalid manifest')
    matches=[i for i in z.infolist() if i.filename==name and not i.is_dir()]
    if len(matches)!=1 or matches[0].file_size!=n: raise ValueError('missing/ambiguous member or size mismatch')
    out=safe_member(root,row['archive'],name); out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists():
        if out.is_file() and out.stat().st_size==n:
            with out.open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()==expected: return 'EXISTING_VERIFIED'
        raise ValueError('different destination exists; not overwritten')
    h=hashlib.sha256(); size=0; tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=out.parent,prefix='.part-',delete=False) as f:
            tmp=Path(f.name)
            with z.open(matches[0]) as g:
                for chunk in iter(lambda:g.read(65536),b''):
                    size+=len(chunk)
                    if size>n: raise ValueError('member exceeds expected size')
                    h.update(chunk);f.write(chunk)
        if size!=n or h.hexdigest()!=expected: raise ValueError('member hash/size mismatch')
        # Do not silently overwrite an existing member.
        os.link(tmp,out)
        return 'PASS_MEMBER_BYTES'
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--well',required=True,help='one registered well, e.g. U1467E')
    p.add_argument('--member-contains',default='',help='optional substring of deposited member path')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--budget-mib',type=int,default=48,choices=range(1,161),metavar='1..160')
    p.add_argument('--local-archive',type=Path,help='verify/extract from a separately obtained archive; no network')
    a=p.parse_args(); root=a.out.resolve();root.mkdir(parents=True,exist_ok=True)
    registers=json.loads((HERE/'DEPOSIT_REGISTER.json').read_text()); reg=next((r for r in registers if r['well']==a.well),None)
    if reg is None: p.error('unknown well')
    rows=[r for r in csv.DictReader((HERE/'SOURCE_MEMBER_LINKS.csv').open()) if r['well']==a.well and a.member_contains in r['remote_member']]
    if not rows: p.error('no registered matching members')
    if any(r['archive']!=reg['archive'] or r['doi']!=reg['doi'] for r in rows): raise ValueError('manifest/deposit mismatch')
    budget=Budget(a.budget_mib*1024**2); results=[]
    with requests.Session() as s:
        s.headers.update({'User-Agent':'earthq-research-retrieval/1.0','Accept-Encoding':'identity'})
        if a.local_archive:
            f=a.local_archive
            if f.stat().st_size!=reg['size']: raise ValueError('archive size differs from deposited metadata')
            with f.open('rb') as fh: digest='md5:'+hashlib.file_digest(fh,'md5').hexdigest()
            if digest!=reg['checksum']: raise ValueError('local archive checksum mismatch')
            source=f
        else:
            rid=reg['doi'].rsplit('.',1)[-1]
            if not rid.isdigit(): raise ValueError('invalid record id')
            r=s.get('https://zenodo.org/api/records/'+rid,timeout=(15,45));r.raise_for_status(); rec=r.json()
            if str(rec['id'])!=rid or rec.get('doi','').lower()!=reg['doi'].lower(): raise ValueError('record identity changed')
            if (rec['metadata'].get('license') or {}).get('id')!='cc-zero': raise ValueError('source record licence differs; review required')
            f=next(x for x in rec['files'] if x['key']==reg['archive'])
            if f['size']!=reg['size'] or f['checksum']!=reg['checksum']: raise ValueError('archive metadata changed')
            url=f['links'].get('self') or f['links'].get('content')
            if not url or urlparse(url).scheme!='https' or urlparse(url).hostname!='zenodo.org': raise ValueError('unexpected source URL')
            source=RangeFile(s,url,reg['size'],budget,per_record=a.budget_mib*1024**2)
        with zipfile.ZipFile(source) as z:
            for row in rows:
                try: status=extract(z,row,root); error=''
                except Exception as e: status='HOLD';error=str(e)
                results.append({'member':row['remote_member'],'sha256':row['expected_member_sha256'],'status':status,'error':error})
    print(json.dumps({'well':a.well,'scope':'exact selected member bytes, not complete historical replay or permission','transfer_bytes':budget.used,'requests':budget.calls,'counts':dict(Counter(r['status'] for r in results)),'results':results},indent=2))
    return 1 if any(r['status']=='HOLD' for r in results) else 0
if __name__=='__main__': raise SystemExit(main())
