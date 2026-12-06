#!/usr/bin/env python3
"""Offline verification of exact member bytes in independently obtained source ZIPs.
No acquisition, extraction, release clearance or scientific replay. Python >=3.11.
"""
import argparse,csv,hashlib,json,re,zipfile
from pathlib import Path,PurePosixPath
from collections import Counter
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--manifest',type=Path,default=Path(__file__).with_name('SOURCE_MEMBER_LINKS.csv'));a=p.parse_args()
root=a.root.resolve(); rows=list(csv.DictReader(a.manifest.open(encoding='utf-8'))); results=[]; cache={}
if not rows: raise SystemExit('Empty manifest rejected')
try:
 for r in rows:
  archive=r['archive'];member=r['remote_member']; status='ERROR'
  if Path(archive).name!=archive or '/' in archive or '\\' in archive or archive in ('','.','..') or not re.fullmatch(r'[0-9a-f]{64}',r['expected_member_sha256']): status='INVALID_MANIFEST'
  elif PurePosixPath(member).is_absolute() or '..' in PurePosixPath(member).parts or '\\' in member: status='INVALID_MEMBER_PATH'
  else:
   f=(root/archive).resolve()
   if not f.is_relative_to(root):status='UNSAFE_ARCHIVE_PATH'
   elif not f.is_file():status='MISSING_ARCHIVE'
   else:
    try:
     if archive not in cache:
      zz=zipfile.ZipFile(f);cache[archive]=(zz,Counter(zz.namelist()))
     zz,names=cache[archive]
     if not names[member]:status='MISSING_MEMBER'
     elif names[member]!=1:status='AMBIGUOUS_MEMBER'
     elif zz.getinfo(member).file_size!=int(r['bytes']):status='SIZE_MISMATCH'
     else:
      with zz.open(member) as fh: digest=hashlib.file_digest(fh,'sha256').hexdigest()
      status='PASS_MEMBER_BYTES' if digest==r['expected_member_sha256'] else 'HASH_MISMATCH'
    except (OSError,ValueError,RuntimeError,zipfile.BadZipFile,NotImplementedError):status='UNREADABLE_ARCHIVE_OR_MEMBER'
  results.append({'archive':archive,'member':member,'status':status})
finally:
 for zz,_ in cache.values():zz.close()
print(json.dumps({'scope':'member bytes only; not archive identity, rights clearance or scientific replay','counts':dict(Counter(r['status'] for r in results)),'results':results},indent=2))
raise SystemExit(0 if all(r['status']=='PASS_MEMBER_BYTES' for r in results) else 1)
