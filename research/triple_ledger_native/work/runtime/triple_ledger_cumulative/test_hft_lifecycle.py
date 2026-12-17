"""Source-preserving HFT07/HFT09 integration on recorded later-month quotes.
Frozen archived R99 predicted directions only; no conditional oracle, no refit.
PLERCI/R03/trailing full authority is not enabled in this isolated holding test.
"""
import pathlib,os,sys,ctypes as C,json,numpy as np
W=pathlib.Path(__file__).resolve().parent;D=W/'original_hft';os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
# Exact inherited V1 history and grader callbacks, no new fitting.
s=(W/'run_native.py').read_text();exec(compile(s[:s.index('MODE=sys.argv[1]')],str(W/'run_native.py'),'exec'))
lib=C.CDLL(str(W/'engine_aovl.so'))
def B(name,args,ret=I):a=getattr(lib,name);a.argtypes=args;a.restype=ret;return a
F=C.c_double;L=C.c_int64
begin=B('hg_event_begin',[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I],P);advance=B('hg_event_advance',[P,I]);finish=B('hg_event_finish',[P]);read=B('hg_event_read',[P,P,P,P]);free=B('hg_event_free',[P],None)
stat=B('hg_event_stat',[P,I,I],L);cnt=B('hg_hft_lifecycle_count',[P]);rec=B('hg_hft_lifecycle_read',[P,I,L,P,P]);peer=B('hg_hft_lifecycle_recipient',[P,I,I,I,I,I,I,L,P,P]);lc=B('hg_aovl_lane_count',[P,I,I,I,I]);lr=B('hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);menu=B('hg_hft_menu_read',[P,I,I,I,L,P,P,P]);menup=B('hg_hft_menu_recipient',[P,I,I,I,I,I,I,I,L,P,P,P]);results=[]
for month in map(int,sys.argv[1:] or [2,3]):
 q=np.fromfile(W.parent/'work_route/raw'/f'month{month:02}.bin',QT,count=35116);n=len(q);z=dict(np.load(D/f'forecast_fixture_{month}.npz'));f=z['f'];side=z['s'];N=len(f);s0=z['chosen'];scores=np.zeros((len(s0),14),'f4');th=np.zeros(2,'f8');off=np.zeros(N+1,'i4');empty=np.zeros(1,'i4');ch=np.zeros(1,'i1');fe=np.zeros(65,'f4');st=np.array([50000,50000,50000,0,0,50000,1e20,1e20,0,0,0],'f8');out=np.zeros((N,17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8');h=clone=0
 try:
  B('configure_leverage',[F],None)(500.);B('configure_hold',[P,P,P,P,I],None)(*[ptr(z[k]) for k in ['h7off','h7act','h7trend','h7pred']],3)
  h=begin(ptr(q),n,n,ptr(f),ptr(side),N,*[ptr(z[k]) for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']],2,0,1,ptr(st),ptr(out),ptr(diag),ptr(off),ptr(empty),ptr(ch),ptr(fe),0.,0.,0.,0,1,int(f[0]));assert h
  assert B('cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(s0),None,ptr(th));assert B('dl41_enable',[P])(h);assert B('hg42_enable',[P])(h);assert B('hg3_enable',[P])(h);assert B('hg_aovl_bind',[P,H,O,G,R,RL])(h,history,oracle,grade,R(),RL());clone=B('hg_event_clone',[P],P)(h);assert clone
  assert B('hg_hft_lifecycle_enable',[P])(h);assert advance(h,n),errors;assert finish(h) and read(h,ptr(st),ptr(out),ptr(diag));st0,o0,d0=st.copy(),out.copy(),diag.copy();hs=[stat(h,1,i) for i in range(8)];assert advance(clone,n) and finish(clone) and read(clone,ptr(st),ptr(out),ptr(diag));assert all(np.array_equal(a,b) for a,b in zip([st0,o0,d0],[st,out,diag]));assert hs==[stat(clone,1,i) for i in range(8)];assert cnt(clone)==0 and not errors,errors
  mt=np.zeros(27,'i8');v=np.zeros(5,'f8');m=np.zeros(13,'i8');table={};byid={};kinds=np.zeros(6,'i8');early=0;strict_source=0;cashchecks=0;decisions=0
  for i in range(cnt(h)):
   if not rec(h,i,n-1,ptr(m),ptr(v)):continue
   a=m.copy();b=v.copy();kind,idx,fill,s,anchor,action,mark,age,tr,net,alt,ready,ms=map(int,a);assert f[idx]==fill and side[idx]==s and ready>=anchor>=fill;assert mark==(int(q['b'][anchor])-int(q['a'][fill])-2 if s==0 else int(q['b'][fill])-int(q['a'][anchor])-2);assert age==int(q['t'][anchor]-q['t'][fill]);assert not rec(h,i,ready,ptr(m),ptr(v));early+=1
   if kind in (0,1,2,3):assert o0[idx,14]==1 and net==(int(q['b'][o0[idx,1]])-int(q['a'][fill])-2 if s==0 else int(q['b'][fill])-int(q['a'][o0[idx,1]])-2);cashchecks+=1
   if kind in (1,3):assert alt>max(net,0);strict_source+=1
   if kind==2:assert b[0]==np.clip(net/100.-b[4],-5.,5.)
   if kind==3:assert b[0]==min(5.,(alt-net)/100.)
   if kind in (4,5):decisions+=1
   kinds[kind]+=1;table[i]=(a,b);byid.setdefault(idx,[]).append(i)
  # Every observed original forecast row, including all eligible H7 alternatives and all H9 mask entries.
  mm=np.zeros(26,'i8');ac=np.zeros(71,'i4');av=np.zeros(213,'f4');menuchecks=0;menucount=[0,0];menupeer=np.zeros((3,3),'i8');menuown=np.zeros((3,2),'i8')
  def exact_menu(id,fam,k):
   j=int(z[f'off{fam}'][id])+k;assert tuple(mm[:6])==(fam,id,int(f[id]),int(side[id]),int(z[f'j{fam}'][j]),j)
   if fam==7:
    l,h=int(z['h7off'][j]),int(z['h7off'][j+1]);assert mm[6]==h-l and mm[7]==z['h7trend'][j];assert np.array_equal(mm[8:12],z['ch7'][j]);assert np.array_equal(ac[:h-l],z['h7act'][l:h]) and np.array_equal(av[:3*(h-l)],z['h7pred'][l:h].ravel());return 12+4*(h-l)
   assert mm[6]==13 and np.array_equal(ac[:13],np.arange(13));assert np.array_equal(av[:39].reshape(13,3),np.column_stack([z['score9'][j],z['pred9'][j],z['mask9'][j]]));return 64
  for id in range(N):
   for fam in (7,9):
    for k in range(int(z[f'off{fam}'][id+1]-z[f'off{fam}'][id])):
     j=int(z[f'j{fam}'][int(z[f'off{fam}'][id])+k]);ok=menu(h,id,fam,k,n-1,ptr(mm),ptr(ac),ptr(av));assert ok==(j<n-1)
     if ok:
      menuchecks+=exact_menu(id,fam,k);menucount[fam==9]+=1;assert not menu(h,id,fam,k,j,ptr(mm),ptr(ac),ptr(av));early+=1
  edges=np.zeros((3,3),'i8');own=np.zeros((3,2),'i8');lm=np.zeros(14,'i8');hist=np.zeros(300,'f8');paths=np.zeros(24,'f8');r1=np.zeros(134,'f4');checked=0
  for r in range(3):
   for rs in range(2):
    for t in [-1,*[j for j in range(3) if j!=r]]:
     for ts in ([0] if t<0 else [0,1]):
      for k in range(lc(h,r,rs,t,ts)):
       args=(h,r,rs,t,ts,k)
       if not lr(*args,n-1,ptr(lm),ptr(hist),ptr(paths),ptr(r1)):continue
       id=int(lm[0]//2)*2+rs
       for fam in (7,9):
        num=int(z[f'off{fam}'][id+1]-z[f'off{fam}'][id]);
        if not num:continue
        # All recipient lanes and both schedules; first and last observable source anchors.
        for k0 in sorted(set([0,num-1])):
         j=int(z[f'j{fam}'][int(z[f'off{fam}'][id])+k0]);
         if j>=n-1:continue
         assert menup(*args,fam,k0,n-1,ptr(mm),ptr(ac),ptr(av));assert np.array_equal(mm[12:],lm);menuchecks+=exact_menu(id,fam,k0)+14
         assert not menup(*args,fam,k0,int(max(lm[5],lm[10],j)),ptr(mm),ptr(ac),ptr(av));early+=1
         if t<0:menuown[r,rs]+=1
         else:menupeer[t,r]+=1
       for i in byid.get(int(lm[0]),[]):
        assert peer(*args,i,n-1,ptr(mt),ptr(v));a,b=table[i];assert np.array_equal(mt[:13],a) and np.array_equal(mt[13:],lm) and np.array_equal(v,b);checked+=32;assert not peer(*args,i,int(max(lm[5],lm[10],a[11])),ptr(mt),ptr(v));early+=1
        if t<0:own[r,rs]+=1
        else:edges[t,r]+=1
  assert (kinds[0]>0 and kinds[4]>0);assert all(edges[t,r]>0 for t in range(3) for r in range(3) if t!=r);assert kinds[1]<=hs[1] and kinds[0]<=hs[0] and kinds[2]<=d0[5] and kinds[3]<=d0[6]
  # No hidden new action authority: independent control bit-identical even under active modes.
  result=dict(month=month,quote_count=n,source_candidates=N//2,actual_closed=int(d0[1]),active_h7_commits=int(o0[:,8].sum()),active_h9_contracts=int((o0[:,9]>0).sum()),h7_original_stats=hs,h9_original_actual=int(d0[5]),h9_original_corrective=int(d0[6]),journal_kind_counts=kinds.tolist(),pending_unread=int(cnt(h)-len(table)),signed_actual_cash_checks=cashchecks,positive_correction_records=strict_source,reciprocal=edges.tolist(),own=own.tolist(),read_coordinate_checks=checked,early_rejections=early,original_execution_equal=True,original_holding_stats_equal=True,forecast_menu_coordinate_checks=menuchecks,forecast_menu_rows=menucount,forecast_menu_recipient_own=menuown.tolist(),forecast_menu_recipient_edges=menupeer.tolist(),forecast_h7_rows=len(z['j7']),forecast_h7_candidates=len(z['h7act']),forecast_h9_rows=len(z['j9']),scope='Real quote prefix, protected source frozen HFT07 mode3 and HFT09 mode2, archived predicted entry schedule, no PLERCI authority and no fit; source lifecycle context delivered with native peer labels, not new HFT loss calibration.');results.append(result);print(json.dumps(result),flush=True)
 finally:
  if h:free(h)
  if clone:free(clone)
(W/'hft_lifecycle_receipt.json').write_text(json.dumps(dict(status='PASS',months=results),indent=2)+'\n')
