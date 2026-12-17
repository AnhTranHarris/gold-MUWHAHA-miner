"""Ordinary 4E driver using a separately optimized, equation-identical engine."""
import sys
import run_ordinary_h06r4e_runtime as atlas
assert atlas.src.count('engine_aovl_h06r4e_event.so') == 1
atlas.src = atlas.src.replace('engine_aovl_h06r4e_event.so','engine_aovl_h06r4e_optimized.so')
def run(month=2,quotes=30000,states=None):
    return atlas.run(month,quotes,states)
if __name__=='__main__':
    run(*(map(int,sys.argv[1:]) if len(sys.argv)>1 else (2,30000)))
