import unittest, random, itertools, tempfile, json, hashlib
from pathlib import Path
from fractions import Fraction as Q
from exact_review import review, threshold, load

class Checks(unittest.TestCase):
 def test_constructed_random(self):
  rng=random.Random(1256)
  for _ in range(200):
   n=rng.randint(2,9);s=[Q(i*10) for i in range(n)];d=Q(rng.randrange(0,5),10); E=Q(rng.randrange(0,5),2);a=[s[i]+Q(rng.randrange(-8,9),2) for i in range(n)];b=[v+Q(rng.randrange(0,7),2) for v in a]; A,C,L,F,order,P=review(s,a,b,d,E)
   feasible=[]
   for mask in range(1<<n):
    I=[i for i in range(n) if mask>>i&1];ok=not I or threshold([s[i] for i in I],[a[i] for i in I],[b[i] for i in I],d)<=E
    if ok:feasible.append(set(I))
   k=max(map(len,feasible));opt=[I for I in feasible if len(I)==k];self.assertEqual(len(A),k); self.assertEqual(F,set(range(n))-set.union(*opt));p=[I for I in feasible if {0,n-1}<=I];self.assertEqual(None if P is None else len(P[0]),max(map(len,p)) if p else None)
 def test_closed_boundary(self):
  A,*_=review([Q(0),Q(10)],[Q(0),Q(10)],[Q(2),Q(10)],Q(0),Q(1)); self.assertEqual(len(A),2)
 def test_empty_intervals(self):
  A,C,L,F,order,P=review([Q(0),Q(10)],[Q(0),Q(10)],[Q(3),Q(10)],Q(0),Q(1));self.assertEqual(L,{0});self.assertEqual(F,{0});self.assertIsNone(P)
 def test_hash_guard(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);(p/'x').write_bytes(b'123'); m=[dict(filename='x',bytes=3,sha256=hashlib.sha256(b'124').hexdigest())];self.assertRaises(ValueError,load,p,m)
 def test_missing_guard(self):
  with tempfile.TemporaryDirectory() as t:self.assertRaises(FileNotFoundError,load,Path(t),[dict(filename='x',bytes=3,sha256='0'*64)])
if __name__=='__main__':unittest.main(verbosity=2)
