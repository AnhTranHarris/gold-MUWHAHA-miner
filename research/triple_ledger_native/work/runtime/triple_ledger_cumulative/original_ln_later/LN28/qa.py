"""Independently check pinned data, complete native admission replay and exact matched IDs."""
from role_policy import *
from fit import timing

def main():
 pins=json.loads((L/'results/source_pins.json').read_text());direct=[];root=P.parent;Q=root/'LN_FULL_RECONSTRUCTION'
 for k,v in pins.items():
  if k.startswith('target'):p=Q/k
  elif k.startswith('month'):p=Q/k
  elif k.startswith('full_best'):p=root/'LN26/results/full'/k
  else:p=root/k
  assert sha(p)==v,(k,'fingerprint');direct.append(k)
 ctx=json.loads((L/'results/context_source_pins.json').read_text());assert all(sha(root/k)==v for k,v in ctx.items())
 actual=json.loads((R/'source_pins.json').read_text());assert all(sha(root/k)==v for k,v in actual.items())
 c0=json.loads((R/'selected.json').read_text());c1=json.loads((R/'role_selected.json').read_text());native=[];gr=[];cohorts=[];reach=[];boundary=[];future=[]
 input_dtype=np.dtype([('t','<i8'),('v','<f4',(2,)),('sub','<f4',(2,)),('h','<f4'),('role','<f4')]);out_dtype=np.dtype([('i','<i4'),('side','i1'),('val','<f4')]);
 for m in range(5,10):
  a,r=data(m);b,ref,leg,base,counts=a;t=b['t'].copy();assert np.all(np.diff(t)>0);assert np.all(b['f']>=t)
  n=len(b);pool_hit=int(timing(b['f'],ref[:,2]));reach.append(dict(month=m,candidates=n,ledger=len(ref),timing_ceiling=pool_hit,baseline_union=int(base.any(0).sum())))
  c=Month(m);ix=c.keep;tt=c.t[ix];boundary.append(dict(month=m,fit_horizon_boundary_candidates=int((fitmask(tt,c.f[ix])&(tt%DAY>=DAY-8000)).sum()),calibration_boundary_candidates=int((calblock(tt)&calblock(c.f[ix])&(tt%DAY>=DAY-10000)).sum()),reference_boundary_candidates=int((calblock(ref[:,2])&(ref[:,2]%DAY>=DAY-10000)).sum())))
  # Verify past-only feature function against suffix-truncated context, including every upstream policy stream.
  k=2000;last=int(tt[k-1]);ii=ix[:k];x0=[c.x(ii,s) for s in (1,-1)];j=int(np.searchsorted(c.t,last,side='right'));jj=int(np.searchsorted(c.c.b['t'],last,side='right'));c.b=c.b[:j];c.t=c.t[:j];c.f=c.f[:j];c.flags=c.flags[:j];c.fullix=c.fullix[:j];c.c.b=c.c.b[:jj];c.c.f=c.c.f[:jj];jj=int(np.searchsorted(c.c.pt,last,side='right'));c.c.pt=c.c.pt[:jj];c.c.pd=c.c.pd[:jj];c.c.auth=c.c.auth[:jj];c.c.raw=[(bb[:np.searchsorted(bb['t'],last,side='right')],kk,hh,cc) for bb,kk,hh,cc in c.c.raw];c.baseage=[v[v<=last] for v in c.baseage];c.baseside=[d[:len(v)] for v,d in zip(c.baseage,c.baseside)];assert all(np.array_equal(x,c.x(ii,s)) for s,x in zip((1,-1),x0));future.append(dict(month=m,feature_prefix_side_rows=k*2,suffix_removed=True));del c
  for name,cfg in {**c0,**c1}.items():
   role=name in c1
   if role:
    v,sub,h=utility(a,r,*[cfg[k] for k in ('mix','protect','balanced','novel')]);args=[cfg[k] for k in ('threshold','wait','debt','boost','cd')];ix,ds,uv=admit_role(t,v,sub,h,tuple(cfg[k] for k in ('threshold','boost','wait','debt','cd')))
   else:
    v,h=score(b,*[cfg[k] for k in ('blend','novel','protect','anyprotect')]);sub=np.zeros_like(v);args=[cfg[k] for k in ('threshold','wait','debt','rearm','cd')];ix,ds,uv=admit(t,v,h,b['role'].copy(),tuple(cfg[k] for k in ('threshold','wait','debt','rearm','cd')))
   inp=np.empty(n,input_dtype);inp['t']=t;inp['v']=v;inp['sub']=sub;inp['h']=h;inp['role']=b['role'];raw_out=subprocess.check_output([str(W/'compete'),str(int(role)),*map(str,args)],input=inp.tobytes());out=np.frombuffer(raw_out,out_dtype);assert np.array_equal(out['i'],ix) and np.array_equal(out['side'],ds),(name,m,'native decision mismatch');err=float(np.max(abs(out['val']-uv))) if len(ix) else 0;assert err<1e-6
   native.append(dict(policy=name,month=m,decisions=len(ix),max_utility_error=err));d=pd.read_csv(R/f'{name}_{m:02}.csv.gz');assert np.array_equal(t[ix],d.decision_time_msc.to_numpy('i8')) and np.array_equal(b['f'][ix],d.fill_time_msc.to_numpy('i8')) and np.array_equal(ds,d.side.to_numpy('i1'))
   q=W/'grade_input.txt';np.savetxt(q,d[['fill_time_msc','side','target_id']].to_numpy('i8'),fmt='%d');result=subprocess.check_output([str(W/'grade'),str(Q/f'target{m:02}.txt'),str(q)],text=True).split();assert int(result[0])==len(d) and int(result[1])==int((d.target_id!=-1).sum());gr.append(dict(policy=name,month=m,proposals=int(result[0]),correct=int(result[1]),late=int(result[2])))
   hit,_=match(d.fill_time_msc.to_numpy('i8'),d.side.to_numpy('i1'),ref)
   for lo,hi in [(0,5),(5,10),(10,20),(20,30),(30,45),(45,60)]:
    z=(ref[:,2]%60000>=lo*1000)&(ref[:,2]%60000<hi*1000);cohorts.append(dict(policy=name,month=m,cohort=f'{lo}-{hi-1}s',ledger=int(z.sum()),correct=int((hit&z).sum()),primary=int((base[1]&z).sum()),balanced=int((base[2]&z).sum())))
  print('QA month',m,'candidates',n,'native and independent matching pass',flush=True)
 (R/'qa.json').write_text(json.dumps(dict(parent_direct_pins=len(direct),parent_score_pins=len(ctx),local_source_pins=len(actual),native=native,independent_grading=gr,feature_suffix_truncation=future,boundary=boundary),indent=2));pd.DataFrame(reach).to_csv(R/'candidate_coverage.csv',index=False);pd.DataFrame(cohorts).to_csv(R/'phase.csv',index=False);print('QA complete',len(gr),'native decisions',sum(x['decisions'] for x in native),'feature rows',sum(x['feature_prefix_side_rows'] for x in future),flush=True)
if __name__=='__main__':main()
