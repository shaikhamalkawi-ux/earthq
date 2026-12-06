from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from checkshot_reference import design_two,precision_halfwidth
print('Synthetic scalar radius:', precision_halfwidth([(0,0,0)],10,[(9,'0.25')]))
print('Synthetic adaptivity example:', design_two([[0,14,25,26,40],[0,11,20,29,32],[0,12,18,32,46]],[0,0,0],'2.5',{0:0},[1,2,3,4]))
