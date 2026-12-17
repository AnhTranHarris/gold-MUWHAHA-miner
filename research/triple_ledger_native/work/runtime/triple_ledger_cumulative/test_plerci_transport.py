"""Frozen source forecast/menu and native policy/settlement recipient parity test."""
import pathlib,os,sys,ctypes as C,json,numpy as np
W=pathlib.Path(__file__).resolve().parent;D=W/'original_plerci';os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
s=(W/'run_native.py').read_text();exec(compile(s[:s.index('MODE=sys.argv[1]')],str(W/'run_native.py'),'exec'))
lib=C.CDLL(str(W/'engine_aovl.so'))
from original_plerci.transport_callback import make, T
import ast
sys.path.insert(0,str(D));import prepare_forecasts as original
original.load(D/'protected_run_clean.py',{'Heads'})
rt=ast.parse((D/'reference_v4.py').read_text());node=next(x for x in rt.body if isinstance(x,ast.ClassDef) and x.name=='Runtime');method=next(x for x in node.body if isinstance(x,ast.FunctionDef) and x.name=='callback')
release_env={'np':np};exec(compile(ast.Module(body=[method],type_ignores=[]),str(D/'reference_v4.py'),'exec'),release_env)
RELEASE=C.CFUNCTYPE(I,C.POINTER(C.c_double),I,I)
def B(name,args,ret=I):a=getattr(lib,name);a.argtypes=args;a.restype=ret;return a
F=C.c_double;L=C.c_int64
begin=B('hg_event_begin',[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I],P);advance=B('hg_event_advance',[P,I]);finish=B('hg_event_finish',[P]);read=B('hg_event_read',[P,P,P,P]);free=B('hg_event_free',[P],None)
stat=B('hg_event_stat',[P,I,I],L);cnt=B('hg_plerci_count',[P]);rec=B('hg_plerci_read',[P,I,L,P,P]);peer=B('hg_plerci_recipient',[P,I,I,I,I,I,I,L,P,P]);lc=B('hg_aovl_lane_count',[P,I,I,I,I]);lr=B('hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);menu=B('hg_plerci_menu_read',[P,I,I,L,P,P]);menup=B('hg_plerci_menu_recipient',[P,I,I,I,I,I,I,L,P,P]);results=[]
for month in [4]:
 q=np.fromfile(W.parent/'work_route/raw'/f'month{month:02}.bin',QT,count=35116);n=9000;z=dict(np.load(W/'original_hft'/f'forecast_fixture_{month}.npz'));e=dict(np.load(D/f'forecast_{month}.npz'));f=z['f'];side=z['s'];N=int(np.searchsorted(f,n-1));N-=N%2;f=f[:N];side=side[:N];s0=z['chosen'][:N//2];scores=np.zeros((len(s0),14),'f4');th=np.zeros(2,'f8');xp=np.zeros((1,5),'f4')
 protection=None;cb=None
 if month>=4:
  protection=original.Protection(q,f,side,month);protection.pflat={k:original.Heads(v[0]) for k,v in protection.cap.models.items()};protection.dflat={k:original.Heads(v[0]) for k,v in protection.cap.direct.models.items()};protection.groups={k:len(np.unique(v[1]['g'])) for k,v in protection.cap.direct.models.items()};release_env['IDX']=protection.IDX;protection.n_release=protection.n_veto=0;cb=RELEASE(lambda x,n,stage:release_env['callback'](protection,x,n,stage))
 for capital,leverage in [(100,50)]:
  h=clone=0;st=np.array([capital*100]*3+[0,0,capital*100,1e20,1e20,0,0,0],'f8');out=np.zeros((N,17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8')
  try:
   B('configure_leverage',[F],None)(float(leverage));B('configure_hold',[P,P,P,P,I],None)(*[ptr(z[k]) for k in ['h7off','h7act','h7trend','h7pred']],3);B('configure_chain',[P],None)(ptr(e['chain']));B('configure_capital',[P,P,I],None)(ptr(e['ep']),ptr(xp),1)
   captures=[];note=B('hg_plerci_note_transport',[P,I]);
   def observe(v):
    if note(ptr(v),len(v)):captures.append(v.copy())
   cbfn,transport_counts,transport_errors,transport_support=make(month,protection,release_env['callback'],observe);cb=RELEASE(cbfn)
   if protection is not None:
    B('configure_cliff',[P,P,P,I,I],None)(ptr(protection.cliff['nodes']),ptr(protection.cliff['roots']),ptr(protection.cliff['ends']),6,0);B('configure_release',[I,I,I,I,I,P],None)(-1,-1,-1,0,2,C.cast(cb,P));protection.errors=[]
   h=begin(ptr(q),n,n,ptr(f),ptr(side),N,*[ptr(z[k]) for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']],2,0,1,ptr(st),ptr(out),ptr(diag),*[ptr(e[k]) for k in ['off','j','kind','p']],0.,float(e['weight']),float(e['buffer']),13,1,int(f[0]));assert h
   assert B('cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(s0),None,ptr(th));assert B('dl41_enable',[P])(h);assert B('hg42_enable',[P])(h);assert B('hg3_enable',[P])(h);assert B('hg_aovl_bind',[P,H,O,G,R,RL])(h,history,oracle,grade,R(),RL());assert B('hg_hft_lifecycle_enable',[P])(h);clone=B('hg_event_clone',[P],P)(h);assert clone
   assert B('hg_plerci_enable',[P])(h);assert advance(h,n),errors;assert finish(h) and read(h,ptr(st),ptr(out),ptr(diag));st0,o0,d0=st.copy(),out.copy(),diag.copy();hs=[stat(h,1,i) for i in range(8)];assert advance(clone,n) and finish(clone) and read(clone,ptr(st),ptr(out),ptr(diag));assert all(np.array_equal(a,b) for a,b in zip([st0,o0,d0],[st,out,diag]));assert hs==[stat(clone,1,i) for i in range(8)];assert cnt(clone)==0 and not errors,errors;assert protection is None or not protection.errors,protection.errors if protection else None
   mm=np.zeros(20,'i8');v=np.zeros(65,'f4');m=np.zeros(12,'i8');rv=np.zeros(60,'f8');table={};byid={};kinds=np.zeros(9,'i8');early=0;closes=0;requests=0;sequences=0;total=0;menurows=0;menuchk=0
   def cash(id,j):return int(q['b'][j])-int(q['a'][f[id]])-2 if side[id]==0 else int(q['b'][f[id]])-int(q['a'][j])-2
   ix_transport=0
   for k in range(cnt(h)):
    if not rec(h,k,n-1,ptr(m),ptr(rv)):continue
    a=m.copy();b=rv.copy();kind,id,fill,sd,j,ev,mark,act,units,ready,ms,width=map(int,a);assert f[id]==fill and side[id]==sd and q['t'][j]==ms and fill<=j<=ready;assert not rec(h,k,ready,ptr(m),ptr(rv));early+=1
    if kind==0:
     assert mark==cash(id,j);i=int(b[6]);assert e['j'][i]==j and e['kind'][i]==ev and e['off'][id]<=i<e['off'][id+1];assert np.array_equal(b[:2],e['p'][i,[60,61] if b[5] else [0,1]].astype('f8'));requests+=act;sequences+=int(b[5]);assert b[4]>=0 and b[4]<=1
    if kind==1:
     assert o0[id,14]==1 and o0[id,1]==j and cash(id,j)==mark;assert b[0]==mark and b[1]==o0[id,5] and units*mark==b[1];closes+=1
    if kind==2:assert mark==cash(id,j-1) and b[0]<b[1] and mark<0
    if kind==3:assert mark==cash(id,j) and b[3]<b[4] and b[3]<=40.
    if kind==4:assert mark==cash(id,j) and o0[id,1]==j and width==5 and o0[id,14]==1
    if kind==5:assert act>max(0,mark) and 0<=b[3]<=5
    if kind==6:assert mark==cash(id,j) and width==60 and int(b[0])==sd and act in (-1,0,1,2)
    if kind==7:
     assert width==23 and np.array_equal(b[:23],captures[ix_transport]);ix_transport+=1
     assert act in (0,1,2) and mark==cash(id,j) and bool(act)==bool(T.gate(b[None,:23])[0])
    if kind==8:
     assert j==fill and width==8 and b[0]<b[1] and b[0]<=40.;assert np.array_equal(b[3:8],e['ep'][id].astype('f8'));assert bool(act)==bool(b[2]<0)
     assert not act or o0[id,0]==4
    kinds[kind]+=1;table[k]=(a,b);byid.setdefault(id,[]).append(k)
   assert not transport_errors,transport_errors;assert ix_transport<=len(captures) and ix_transport>0;assert kinds[8]>0
   for id in range(N):
    for k in range(int(e['off'][id+1]-e['off'][id])):
     i=int(e['off'][id])+k;j=int(e['j'][i]);ok=menu(h,id,k,n-1,ptr(mm),ptr(v));assert ok==(j<n-1)
     if ok:
      assert tuple(mm[:6])==(id,int(f[id]),int(side[id]),j,int(e['kind'][i]),i) and np.array_equal(v,e['p'][i]);assert not menu(h,id,k,j,ptr(mm),ptr(v));early+=1;menurows+=1;menuchk+=71
   edges=np.zeros((3,3),'i8');own=np.zeros((3,2),'i8');me=np.zeros((3,3),'i8');mo=np.zeros((3,2),'i8');lm=np.zeros(14,'i8');hist=np.zeros(300,'f8');paths=np.zeros(24,'f8');r1=np.zeros(134,'f4');pm=np.zeros(26,'i8')
   for r in range(3):
    for rs in range(2):
     for t in [-1,*[j for j in range(3) if j!=r]]:
      for ts in ([0] if t<0 else [0,1]):
       for k in range(lc(h,r,rs,t,ts)):
        args=(h,r,rs,t,ts,k)
        if not lr(*args,n-1,ptr(lm),ptr(hist),ptr(paths),ptr(r1)):continue
        id=int(lm[0]//2)*2+rs
        for i in range(int(e['off'][id+1]-e['off'][id])):
         h0=int(e['off'][id])+i;j=int(e['j'][h0]);
         if j>=n-1:continue
         assert menup(*args,i,n-1,ptr(mm),ptr(v));assert np.array_equal(mm[6:],lm) and np.array_equal(v,e['p'][h0]);assert tuple(mm[:6])==(id,int(f[id]),rs,j,int(e['kind'][h0]),h0);assert not menup(*args,i,int(max(j,lm[5],lm[10])),ptr(mm),ptr(v));early+=1;menuchk+=85
         if t<0:mo[r,rs]+=1
         else:me[t,r]+=1
        for i in byid.get(int(lm[0]),[]):
         assert peer(*args,i,n-1,ptr(pm),ptr(rv));a,b=table[i];assert np.array_equal(pm[:12],a) and np.array_equal(pm[12:],lm) and np.array_equal(rv,b);assert not peer(*args,i,int(max(lm[5],lm[10],a[9])),ptr(pm),ptr(rv));early+=1
         if t<0:own[r,rs]+=1
         else:edges[t,r]+=1
   assert requests<=d0[19] and sequences<=d0[7];assert sum(o0[:,5])==round(st0[0]-capital*100)
   if d0[1]>0 and kinds[0]>0:assert all(me[t,r]>0 for t in range(3) for r in range(3) if t!=r)
   if capital==500:assert kinds[0]>0 and kinds[1]>0 and all(edges[t,r]>0 for t in range(3) for r in range(3) if t!=r)
   result=dict(month=month,capital=capital,leverage=leverage,quotes=n,candidates=N//2,closed=int(d0[1]),source_forecast_rows=int(e['off'][N]),menu_rows=menurows,menu_coordinate_checks=menuchk,menu_edges=me.tolist(),menu_own=mo.tolist(),journal_kinds=kinds.tolist(),journal_edges=edges.tolist(),journal_own=own.tolist(),pending_unread=cnt(h)-len(table),settlements=closes,early_requests=requests,original_early_requests=int(d0[19]),sequence_routes=sequences,original_sequence_routes=int(d0[7]),original_gap_requests=int(d0[22]),premature_rejections=early,original_execution_equal=True,original_hft_stats_equal=True,actual_cash_reconciled=True,net_cents=int(sum(o0[:,5])),transport_support=transport_support,transport_queries_both_runs=transport_counts[0],transport_passes_both_runs=transport_counts[1:],source_transport_forecasts=ix_transport,scope='Focused 9,000-quote frozen predicted R99 prefix, original PLERCI27 primary callback and source-exact V5 fallback, transport output receipt and admission utility; no trail, no refit or authority changes.');results.append(result);print(json.dumps(result),flush=True)
  finally:
   if h:free(h)
   if clone:free(clone)
(W/'plerci_transport_receipt.json').write_text(json.dumps(dict(status='PASS',scenarios=results),indent=2)+'\n')
