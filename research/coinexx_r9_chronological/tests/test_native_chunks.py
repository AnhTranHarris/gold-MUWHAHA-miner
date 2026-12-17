import unittest
import numpy as np
from coinexx_r9.engine import ChronologicalEngine

def quotes():
    return np.array([(1,100,102),(1,101,103),(2,98,100),(3,101,105)],dtype=[('t','i8'),('b','i4'),('a','i4')])

class NativeChunkTests(unittest.TestCase):
    def test_exact_ordinals_and_duplicate_milliseconds(self):
        for size in (1,2,100):
            e=ChronologicalEngine(None)
            q=quotes();received=[tuple(q[0])]
            for block in e.native_blocks(q,len(q),size):
                received.extend(map(tuple,block.quotes))
                e.commit_native_block(block)
            self.assertEqual(received,list(map(tuple,q)))
            self.assertEqual(e.ticks_processed,len(q))

    def test_not_acknowledged_fails(self):
        e=ChronologicalEngine(None)
        with self.assertRaises(RuntimeError):
            for block in e.native_blocks(quotes(),4,2):
                pass

    def test_reverse_fails_at_boundary(self):
        e=ChronologicalEngine(None);q=quotes();q[2]['t']=0
        with self.assertRaises(ValueError):
            for block in e.native_blocks(q,len(q),1):
                e.commit_native_block(block)

if __name__=='__main__':unittest.main()
