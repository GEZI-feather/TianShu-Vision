"""Deterministic tests on artificial detection boxes, not accuracy tests."""
from types import SimpleNamespace as Obj
import unittest
from vision_worker import evidence, survey

def box(i, score=.85):
    return Obj(cls=Obj(item=lambda:i), conf=Obj(item=lambda:score),
               xyxy=[Obj(tolist=lambda:[2,3,30,60])])

names = ['S01_on','S01_open','S01_occluded','S01_off','S03_on','S04_on']

class TestVision(unittest.TestCase):
    def test_threshold_and_delay(self):
        for i in (0,1,3):
            t={}
            for j in range(3):
                t,h=evidence([box(i,.7)],names,t)
                self.assertEqual(len(h),int(j==2))
            self.assertEqual(h[0]['unit']+'_'+h[0]['label'],names[i])

    def test_ambiguity_resets_history(self):
        for values in ([],[box(0,.69)],[box(0),box(1)],[box(2)],[box(5)],
                       [box(0,float('nan'))],[box(0,1.1)]):
            self.assertEqual(evidence(values,names,{'S01':('on',2)}),({},[]))

    def test_switch(self):
        self.assertEqual(evidence([box(1)],names,{'S01':('on',4)}),({'S01':('open',1)},[]))

    def test_isolation(self):
        t,h=evidence([box(0),box(4)],names,{'S03':('on',2)})
        self.assertEqual([v['unit'] for v in h],['S03'])
        self.assertEqual(t['S01'],('on',1))

    def test_front(self):
        self.assertEqual(len(survey([box(0,.69)],names)),0)
        self.assertEqual(len(survey([box(1)]*9,names)),8)
        self.assertEqual(survey([box(0,.78),box(1,.91)],names)[0]['label'],names[1])

if __name__=='__main__':
    unittest.main()
