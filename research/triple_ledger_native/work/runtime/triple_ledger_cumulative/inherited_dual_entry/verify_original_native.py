"""Reproduce original native specialist trace from real quotes, original actual events.
This is source-specific behavioral equivalence, not a new full account backtest.
"""
from .source import W,ROOT,HERE,ptr,digest
import numpy as np,ctypes as C,zipfile,io,subprocess,json
from pathlib import Path
from r66_r68_connection import QT

def verify(data,archive,out):
    data=Path(data);out=Path(out);out.mkdir(parents=True,exist_ok=True);libpath=out/'verify_original_native.so'
    subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(HERE/'verify_original_native.cpp'),'-o',str(libpath)],check=True)
    lib=C.CDLL(str(libpath));fn=lib.replay_inherited;fn.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int]+[C.c_void_p]*5+[C.c_int,C.c_void_p,C.c_int,C.c_void_p];fn.restype=C.c_int
    q=np.memmap(ROOT/'tl_range05_scratch/raw/month04.bin',QT,'r');z=np.load(data,allow_pickle=False);reports=[]
    with zipfile.ZipFile(archive) as arc:
        for mode in (0,12,13,14,15,16):
            name=f'native_v12/2026-04-01/100/-2/0/{mode}/active.npz'
            with np.load(io.BytesIO(arc.read(name)),allow_pickle=False) as a:
                f=np.ascontiguousarray(a['f'][::2],'i4');ix=np.searchsorted(z['f'],f);np.testing.assert_array_equal(z['f'][ix],f)
                expected=a['specialist'];chosen=np.ascontiguousarray(z['decision'][ix],'i1');np.testing.assert_array_equal(chosen,expected[:,1]);rows=a['o'];ids=np.flatnonzero(rows[:,0]==1);events=[]
                for i in ids:
                    j=int(a['f'][i]);u=int(rows[i,16]);s=int(a['s'][i]);events.append([j,1,int(i),s,u,0]);e=int(rows[i,1]);
                    if e>=0:assert int(rows[i,5])%u==0;events.append([e,0,int(i),s,u,int(rows[i,5])//u])
                events=np.ascontiguousarray(sorted(events),'i8').reshape(-1,6);v=np.zeros_like(expected);args=[np.ascontiguousarray(z[k][ix]) for k in ('advice','original_state','group','legacy')]
                assert fn(ptr(q),int(f[-1])+1,ptr(f),len(f),ptr(chosen),*map(ptr,args),mode,ptr(events),len(events),ptr(v))==1
                report={'mode':mode,'offers':len(f),'actual_fills':len(ids),'mature_actual_visible_queries':int((v[:,3]>0).sum()),'mature_virtual_visible_queries':int((v[:,4]>0).sum()),'original_direction_matches':int((v[:,2]==expected[:,2]).sum()),'max_abs_trace_error_by_column':np.max(np.abs(v-expected),axis=0).tolist(),'exact_native_decisions':bool(np.array_equal(v[:,2],expected[:,2]))}
                reports.append(report);print(json.dumps(report),flush=True)
                np.savez_compressed(out/f'original_mode{mode}_trace.npz',actual=v,expected=expected,f=f)
    report={'reference_archive_sha256':digest(Path(archive)),'full_research_architecture_backtest':False,'native_source_replay':reports}
    (out/'original_native_verification.json').write_text(json.dumps(report,indent=2)+'\n');return report
if __name__=='__main__':
    import sys
    verify(*sys.argv[1:])
