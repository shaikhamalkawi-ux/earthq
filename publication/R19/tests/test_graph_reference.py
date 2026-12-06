import unittest,random,sys
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from graph_reference import closure,target_diameter,worst_survivors,review_frontier
from checkshot_reference import design_two
class TestGraph(unittest.TestCase):
    def test_cycle(self):self.assertIsNone(closure([[0,1],[-2,0]]))
    def test_target_single(self):
        self.assertEqual(target_diameter([[0,10,20]],[0],1,{0:0},[],2),2)
        self.assertIsNone(target_diameter([[0,10,20]],[0],0,{0:0,1:12},[],2))
    def test_nested_targets(self):
        rng=random.Random(191)
        for _ in range(60):
            p=[]
            for k in range(3):
                x=[0]
                for j in range(4):x.append(x[-1]+rng.randint(1,10))
                p.append(x)
            ds=[F(1,10)]*3;e=F(3,2);a={0:0}
            w=[target_diameter(p,ds,e,a,S,4) for S in ([],[1],[1,2],[1,2,3])]
            self.assertTrue(all(x>=y for x,y in zip(w,w[1:])))
            ref=design_two(p,ds,e,a,[1,2,3]);
            for S in combinations([1,2,3],2):self.assertEqual(worst_survivors(p,ds,e,a,S),ref['fixed'][S])
    def test_review(self):
        r=review_frontier([[0,10]],[0],0,{0:0,1:14})
        self.assertIsNone(r[0]);self.assertEqual(r[1][0],4);self.assertEqual(r[2][0],2)
        p=review_frontier([[0,10]],[0],0,{0:0,1:14},[0]);self.assertEqual(p[-1][0],4)
if __name__=='__main__':unittest.main()
