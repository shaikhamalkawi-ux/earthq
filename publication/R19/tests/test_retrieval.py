import unittest, tempfile, zipfile, io, hashlib, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source_links'))
from retrieve_members import RangeFile,Budget,extract

class Response:
    def __init__(self,data,status,lo,hi,total):
        self.data=data;self.status_code=status;self.headers={'Content-Range':f'bytes {lo}-{hi}/{total}'}
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def iter_content(self,n):
        for i in range(0,len(self.data),n):yield self.data[i:i+n]
class Session:
    def __init__(self,data,status=206):self.data=data;self.status=status
    def get(self,url,headers,**kwargs):
        lo,hi=map(int,headers['Range'].split('=')[1].split('-'));return Response(self.data[lo:hi+1],self.status,lo,hi,len(self.data))
class TestRetrieval(unittest.TestCase):
    def setUp(self):
        b=io.BytesIO();self.data=b'synthetic test only\n'*100
        with zipfile.ZipFile(b,'w',compression=zipfile.ZIP_DEFLATED) as z:z.writestr('sample/synthetic.txt',self.data)
        self.zipbytes=b.getvalue(); self.row={'archive':'synthetic.zip','remote_member':'sample/synthetic.txt','bytes':str(len(self.data)),'expected_member_sha256':hashlib.sha256(self.data).hexdigest()}
    def test_range_exact_and_existing(self):
        f=RangeFile(Session(self.zipbytes),'https://example.invalid',len(self.zipbytes),Budget(10000))
        with tempfile.TemporaryDirectory() as td,zipfile.ZipFile(f) as z:
            root=Path(td).resolve();self.assertEqual(extract(z,self.row,root),'PASS_MEMBER_BYTES');self.assertEqual(extract(z,self.row,root),'EXISTING_VERIFIED');self.assertEqual((root/'synthetic.zip/sample/synthetic.txt').read_bytes(),self.data)
    def test_refuse_full_archive(self):
        f=RangeFile(Session(self.zipbytes,200),'https://example.invalid',len(self.zipbytes),Budget(10000))
        with self.assertRaises(RuntimeError):f.read(2)
    def test_budget(self):
        f=RangeFile(Session(self.zipbytes),'https://example.invalid',len(self.zipbytes),Budget(1))
        with self.assertRaises(RuntimeError):f.read(2)
    def test_bad_hash(self):
        with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(io.BytesIO(self.zipbytes)) as z:
            root=Path(td).resolve()
            with self.assertRaises(ValueError):extract(z,{**self.row,'expected_member_sha256':'0'*64},root)
            self.assertFalse((root/'synthetic.zip/sample/synthetic.txt').exists())
    def test_duplicate(self):
        b=io.BytesIO()
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            with zipfile.ZipFile(b,'w') as z:
                z.writestr(self.row['remote_member'],self.data);z.writestr(self.row['remote_member'],self.data)
        with tempfile.TemporaryDirectory() as td,zipfile.ZipFile(b) as z:
            with self.assertRaises(ValueError):extract(z,self.row,Path(td).resolve())
if __name__=='__main__':unittest.main()
