"""QC only: verify shared native identity views across all six lanes / 24 routes."""
import json
import numpy as np
def run(B,h,n):
    from ctypes import c_void_p as P,c_int as I,c_int64 as L
    receipt={}
    for v in (13,14,15,16):
        count=B(f'hg_aovl_v{v}_count',[P,I,I,I,I])
        read=B(f'hg_aovl_v{v}_read',[P,I,I,I,I,I,L]+[P]*6)
        lanes=[(r,s) for r in range(3) for s in range(2)]
        inputs=[(r,s,-2,0) for r,s in lanes];own=[(r,s,-1,0) for r,s in lanes]
        incoming=[(r,s,t,ts) for r,s in lanes for t in range(3) if t!=r for ts in range(2)]
        assert len(incoming)==24
        stats={}
        for name,endpoints in [('inputs',inputs),('teachers',own+incoming)]:
            N=count(h,*endpoints[0]);assert all(count(h,*p)==N for p in endpoints)
            checks=0;active=0;expired=0
            for k in sorted({0,max(0,N-1),max(0,N-2)}) if N else ():
                expected=None
                for endpoint in endpoints:
                    arrays=[np.zeros(16,'i8'),np.zeros(1024,'f8'),np.zeros(64,'i4'),np.zeros(32,'i4'),np.zeros(32,'i4'),np.zeros(128,'f8')]
                    status=read(h,*endpoint,k,n-1,*[a.ctypes.data for a in arrays])
                    got=(status,tuple(a.tobytes() for a in arrays) if status else ())
                    if expected is None:expected=got
                    else:assert got==expected,(v,name,k,endpoint)
                    checks+=1
                if expected[0]:active+=1
                else:expired+=1
                if k==0 and N>100:assert expected[0]==0,(v,name,'old record still available')
            if v==15 and name=='teachers' and N>100:assert active>0,'V15 mature teacher must survive causal delivery window'
            stats[name]=dict(total=N,endpoint_checks=checks,active_sample_ordinals=active,retired_sample_ordinals=expired)
        for r,s in lanes:assert count(h,r,s,r,0)==0
        receipt[f'V{v}']=stats
    # Source Frame and Probe APIs must not reconstruct expired history.
    pn=B('hg_aovl_r2_probe_count',[P])(h)
    pr=B('hg_aovl_r2_probe_read',[P,I,L,P,P,P,P])
    m=np.zeros(8,'i8');x=np.zeros(234,'f4');y=np.zeros(24,'f4');meta=np.zeros(8,'i4')
    probe=lambda k:pr(h,k,n-1,m.ctypes.data,x.ctypes.data,y.ctypes.data,meta.ctypes.data)
    if pn>20:
        assert probe(0)==0 and probe(pn-1)==1,'source Probe rolling identity'
    dr=B('hg_aovl_decision_read',[P,I,I,I,L,P,P,P])
    hist=np.zeros(1024,'f8');r1=np.zeros(134,'f4')
    if pn>100:
        assert all(dr(h,r,s,0,n-1,m.ctypes.data,hist.ctypes.data,r1.ctypes.data)==0 for r in range(3) for s in range(2))
    receipt['source_records']={'probe_identities':pn,'expired_probe_rejected':pn>20,'fresh_probe_read':pn>20,'expired_frame_lane_rejected':pn>100}
    print('NATIVE_LANE_QC',json.dumps(receipt),flush=True)
