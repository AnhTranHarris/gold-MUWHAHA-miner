"""WU20 diagnostic: measure authentic uninterrupted trade lifecycle by causal windows.

No artificial fill anchors, replay substitution, modified quote cadence, or
serialized partial state. Keep the approved original witness result; separately
time exact bounded witness at the SAME actual callback frontier. Stateful
observer is invoked only once. Profiling is not an execution promotion gate.
"""
import os,sys,time,json,hashlib,inspect,textwrap,cProfile,pstats
from pathlib import Path
from collections import Counter,defaultdict
W=Path(__file__).resolve().parent
WINDOW=int(os.getenv('TL_MATURE_WINDOW','30000'));assert WINDOW>=10000
WIN=defaultdict(Counter);PAIRS=defaultdict(Counter);PROFILES={};current=None
out=None;last_end=0;clock0=time.perf_counter();cpu0=time.process_time()
def begin(j,end,outdir):
    global current,out
    out=Path(outdir);bucket=(j-1)//WINDOW
    if current!=bucket:
        if current is not None:finish_window()
        current=bucket
        # Only the middle and last windows are sampled with cProfile. Per-block
        # semantic stage wall/CPU timings remain present across every window.
        if bucket in (0,2,3):
            PROFILES[bucket]=cProfile.Profile();PROFILES[bucket].enable()
    WIN[bucket]['quotes']+=end-j
    WIN[bucket]['blocks']+=1
    if 'first_ordinal' not in WIN[bucket]:WIN[bucket]['first_ordinal']=j
    WIN[bucket]['end_ordinal_exclusive']=end
def phase(name,fn,*args):
    t=time.perf_counter();c=time.process_time()
    try:return fn(*args)
    finally:
        a=WIN[current];a[name+'_calls']+=1;a[name+'_wall_s']+=time.perf_counter()-t;a[name+'_cpu_s']+=time.process_time()-c
def finish_window():
    if current in PROFILES:
        p=PROFILES[current];p.disable();p.dump_stats(str(out/f'wu20_window_{current}.pstats'))
    snapshot()
def snapshot():
    if out is None:return
    p=out/'mature_windows.json';tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(window_target=WINDOW,windows={str(k):dict(v) for k,v in WIN.items()},witness_pairs={str(k):dict(v) for k,v in PAIRS.items()},wall_s=time.perf_counter()-clock0,cpu_s=time.process_time()-cpu0),indent=2))
    os.replace(tmp,p)
def finish():
    finish_window()
def install():
    import h06r4b_event_connection as m
    from warm_lifecycle.incremental_grid import witness,exact,ptr,STATS
    base=m.HazardEvent;original=base.observe
    assert hashlib.sha256(Path(inspect.getfile(original)).read_bytes()).hexdigest()=='1c561a64e10cbd3098cb23106a0c9d507a0027e3566bd7cfdc706b62dddde027'
    src=textwrap.dedent(inspect.getsource(original))
    a="e=grid.make(ptr(self.q),j+1)\n   try:xx,oo,gg,*_=grid_scan(e,[f],[s],[j-f],False)\n   finally:grid.destroy(e)"
    assert src.count(a)==1
    def reference(self,f,s,j):
        e=m.grid.make(ptr(self.q),j+1);assert e
        try:return m.grid_scan(e,[f],[s],[j-f],False)[:3]
        finally:m.grid.destroy(e)
    def check(self,f,s,j):
        # Alternating measurement order to limit warm cache bias. Reference
        # always delivered to the original observer. Equality checks are
        # independent of the mutable observer state and outside pair timing.
        b=j//WINDOW;rec=PAIRS[b];before=STATS['bounded_prefix_quote_records_reconstructed']
        z=time.perf_counter()
        if rec['pairs']%2==0:
            t=time.perf_counter();r=reference(self,f,s,j);ref_s=time.perf_counter()-t
            t=time.perf_counter();c=witness(self.q,f,s,j,m.grid,m.grid_scan,False);cand_s=time.perf_counter()-t
        else:
            t=time.perf_counter();c=witness(self.q,f,s,j,m.grid,m.grid_scan,False);cand_s=time.perf_counter()-t
            t=time.perf_counter();r=reference(self,f,s,j);ref_s=time.perf_counter()-t
        exact(r,c)
        rec['pairs']+=1;rec['exact_coordinates']+=sum(x.size for x in r)
        rec['reference_wall_s']+=ref_s;rec['bounded_wall_s']+=cand_s
        rec['diagnostic_pair_wall_s']+=time.perf_counter()-z
        rec['reference_rows']+=j+1;rec['bounded_rows']+=STATS['bounded_prefix_quote_records_reconstructed']-before
        rec['max_frontier']=max(j,rec['max_frontier']);rec['bounded_faster']+=int(cand_s<ref_s)
        return r
    g=dict(original.__globals__,_wu20_check=check)
    exec(compile(src.replace(a,'xx,oo,gg=_wu20_check(self,f,s,j)'),'<WU20 actual paired witness>', 'exec'),g)
    base.observe=g['observe']
# Add only diagnostic instrumentation to existing source, no production flags.
p=W/'launch.py';source=p.read_text();anchor='sys.argv[0]=str(p)'
assert source.count(anchor)==1
source=source.replace(anchor, """
one('from downstream import Downstream','from downstream import Downstream\\nfrom __main__ import install as wu20_install,begin as wu20_begin,phase as wu20_phase,snapshot as wu20_snapshot,finish as wu20_finish\\nwu20_install()')
one('ns=dict(base.ns,','ns=dict(base.ns,wu20_begin=wu20_begin,wu20_phase=wu20_phase,wu20_snapshot=wu20_snapshot,wu20_finish=wu20_finish,')
one('   j,end=block.start,block.end',r'   j,end=block.start,block.end\\n   wu20_begin(j,end,OUT)')
one("assert B('hg_forward_protected_pair',[P,P,I])(corrective,h,end)", "assert wu20_phase('native_pair',B('hg_forward_protected_pair',[P,P,I]),corrective,h,end)")
one('replay.commit_native_block(block)',"wu20_phase('chronological_commit',replay.commit_native_block,block)")
one('   menus.advance(end)\\n   streaming.capture(end)', "   wu20_phase('menus',menus.advance,end)\\n   wu20_phase('research_capture',streaming.capture,end)\\n   wu20_snapshot()")
one('FLUSH(lib,h,end,bank.count)',"wu20_phase('trade_checkpoint',FLUSH,lib,h,end,bank.count)")
one("  lane_data={};proof={}", "  wu20_finish()\\n  lane_data={};proof={}")
sys.argv[0]=str(p)
""",1)
exec(compile(source,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
