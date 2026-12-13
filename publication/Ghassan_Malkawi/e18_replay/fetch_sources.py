#!/usr/bin/env python3
"""Optional exact-source retrieval, with no authentication or access workaround.
Only matching bytes are saved. A failed attempt is not evidence of source loss.
"""
import argparse, concurrent.futures, datetime, hashlib, json, urllib.request, urllib.error, http.client, os, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def retrieve(row, directory, opener=urllib.request.urlopen, timeout=15):
    name=row['filename']; assert Path(name).name==name
    expected=row['size_bytes']; digest=row['sha256']; url=row['source_url']
    receipt={'filename':name,'source_url':url,'expected_bytes':expected,'expected_sha256':digest}
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Scientific reproducibility source retrieval','Accept-Encoding':'identity'})
        with opener(req,timeout=timeout) as response:
            receipt.update(http_status=response.status,final_url=response.url,content_type=response.headers.get('Content-Type'))
            data=response.read(expected+1)
        receipt['observed_bytes_read']=len(data)
        if len(data)>expected:
            receipt['status']='OVERSIZE_NOT_SAVED'; return receipt
        receipt['observed_sha256']=hashlib.sha256(data).hexdigest()
        if len(data)!=expected or receipt['observed_sha256']!=digest:
            receipt['status']='BYTE_MISMATCH_NOT_SAVED';return receipt
        # Write verified data to a temporary file, then publish without replacement.
        temp=None
        try:
            with tempfile.NamedTemporaryFile(dir=directory,prefix='.verified-',delete=False) as f:
                temp=Path(f.name);f.write(data);f.flush();os.fsync(f.fileno())
            os.link(temp,directory/name)
        finally:
            if temp is not None:temp.unlink(missing_ok=True)
        receipt['status']='BYTE_MATCH_SAVED'
    except urllib.error.HTTPError as e:
        receipt.update(status='HTTP_ERROR',http_status=e.code,error=str(e))
    except (OSError,ValueError,http.client.HTTPException) as e:
        receipt.update(status='UNAVAILABLE',error=f'{type(e).__name__}: {e}')
    return receipt

def main():
    if not __debug__:raise RuntimeError('Do not use optimized Python (-O).')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('new_source_directory',type=Path);p.add_argument('--timeout',type=int,default=15);a=p.parse_args()
    if not 1<=a.timeout<=120:raise ValueError('Timeout must be 1–120 seconds.')
    out=a.new_source_directory.resolve();out.mkdir(parents=True,exist_ok=False)
    rows=json.loads((ROOT/'source_access.json').read_text());assert len(rows)==len({r['filename'] for r in rows})==17
    # One bounded request per file. No repeated requests or bypasses on failure.
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        results=list(pool.map(lambda r:retrieve(r,out,timeout=a.timeout),rows))
    count=sum(r['status']=='BYTE_MATCH_SAVED' for r in results)
    receipt={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'expected':len(rows),'matched':count,'status':'PASS' if count==len(rows) else 'INCOMPLETE','results':results}
    (out/'PUBLIC_RETRIEVAL_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(f'{count}/{len(rows)} exact source objects saved. See PUBLIC_RETRIEVAL_RECEIPT.json.')
    if count!=len(rows):raise SystemExit(1)
if __name__=='__main__':main()
