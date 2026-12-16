#!/usr/bin/env python3
"""Reassemble and verify the study's data-only archive (Python standard library)."""
import argparse, hashlib, io, json, pathlib, urllib.request, zipfile
from urllib.parse import quote

def digest(b):
    return hashlib.sha256(b).hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ref", help="Pinned full GitHub commit SHA; fetch files rather than read local parts")
    p.add_argument("--output", type=pathlib.Path, default=pathlib.Path("South_Australia_Checkshot_Data_and_Derived_Results.zip"))
    a=p.parse_args()
    root=pathlib.Path(__file__).resolve().parent
    if a.ref:
        import re
        if not re.fullmatch(r"[0-9a-fA-F]{40}",a.ref): p.error("use full 40-character commit SHA")
        prefix="https://raw.githubusercontent.com/shaikhamalkawi-ux/earthq/"+a.ref+"/publication/Ghassan_Malkawi/south_australia_data/"
        def read(name):
            with urllib.request.urlopen(prefix+quote(name,safe="/"),timeout=60) as r: return r.read()
    else:
        def read(name): return (root/name).read_bytes()
    m=json.loads(read("manifest.json"))
    data=bytearray()
    for part in m["parts"]:
        b=read(part["path"])
        if len(b)!=part["bytes"] or digest(b)!=part["sha256"]: raise ValueError("part mismatch: "+part["path"])
        data.extend(b)
    if len(data)!=m["bytes"] or digest(data)!=m["sha256"]: raise ValueError("archive mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.testzip() is not None: raise ValueError("ZIP CRC mismatch")
        w=z.read(m["workbook"]["path"])
        if len(w)!=m["workbook"]["bytes"] or digest(w)!=m["workbook"]["sha256"]: raise ValueError("workbook mismatch")
        for line in z.read("SHA256SUMS.txt").decode().splitlines():
            h,name=line.split("  ",1)
            if digest(z.read(name))!=h: raise ValueError("internal hash mismatch: "+name)
    if a.output.exists() and digest(a.output.read_bytes())!=m["sha256"]: raise FileExistsError("refusing to overwrite different data")
    a.output.write_bytes(data)
    print("PASS:",a.output, m["sha256"])
if __name__=="__main__": main()
