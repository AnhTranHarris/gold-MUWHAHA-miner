"""R55/R56: structural-clock specific directional authority + causal native capacity pressure.
Use only archived prior-month predictions/observed outcomes, separate positive-only virtual subset.
"""
from event_research import *
L2=C.CDLL(str(T/'router2.so'));F=L2.merge_pressure;F.restype=C.c_int;F.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*5+[C.c_double]+[C.c_void_p]*7+[C.c_double,C.c_void_p,C.c_void_p]
def pressure_route(a,e,base,sc,nth,es,score,th,pen):
 nn=np.empty(len(a),'i1');ee=np.empty(len(e),'i1');arr=[np.ascontiguousarray(k) for k in (a['f'],a['dt'],a['t'],base,sc)];er=[np.ascontiguousarray(k) for k in (e['f'],e['dt'],e['t'],es,score,e['reason'],np.asarray(th,'f8'))];n=F(len(a),len(e),*(ptr(k) for k in arr),float(nth),*(ptr(k) for k in er),float(pen),ptr(nn),ptr(ee));assert n==int((nn>=0).sum()+(ee>=0).sum());return nn,ee

def infer(x,p,ac,w):
 win,mar,cash,cov=p;at,v=ac.pred(x,w);ap=np.clip(at[:,:,0],0,1);am=np.clip(at[:,:,1],0,1);au=at[:,:,2];raw=.58*win+.22*mar+.20*(.5+.5*np.tanh(cash));actual=.58*ap+.22*am+.20*(.5+.5*np.tanh(au));blend=.80*raw+.15*actual+.05*v;side=blend.argmax(1).astype('i1');score=(.85*raw+.15*actual)*(.8+.2*cov[:,None]);return side,score.astype('f4'),raw.argmax(1).astype('i1')
def ctx(x,e,s,cut):
 b=np.searchsorted(cut,x[:,50],side='right');return ((e['reason']-1)*6+b*2+s).astype('i4')
def rules(x,p):
 d=x[:,53]+x[:,54];return np.column_stack([p,(d<0).astype('i1'),(d>0).astype('i1')])
def learn(x,e,es,raw,selected,end):
 cut=np.quantile(x[:,50],[1/3,2/3]);group=ctx(x,e,es,cut);alt=rules(x,raw);lookup=np.full(18,-1,'i1');rows=[];elig=(e['valid']>0)&(e['t']+32000<end)
 for g in range(18):
  best=(0,0);winner=-1;info=None
  for j in range(3):
   i=np.flatnonzero(elig&(group==g)&(alt[:,j]!=es));
   if len(i)<100:continue
   s=es[i];p=alt[i,j];y=e['y'][i,s];v=e['y'][i,p];dw=(v>0).astype(int)-(y>0);dc=v-y;win=int(dw.sum());cash=int(dc.sum(dtype='i8'));k=selected[i]>=0;av=int(dw[k].sum());ac=int(dc[k].sum(dtype='i8'));Y=e['y'][i];unique=(Y.max(1)>0)&(Y[:,0]!=Y[:,1])&k;pref=Y.argmax(1);virtual=int(((p==pref)&unique).sum()-((s==pref)&unique).sum())
   # Separate actual-selected and unique-positive virtual evidence as safeguards only when support exists.
   if k.sum()>=30 and (av<0 or ac<0):continue
   if unique.sum()>=30 and virtual<0:continue
   if win>=0 and cash>=0 and (win,cash)>best:best=win,cash;winner=j;info=(len(i),win,cash,int(k.sum()),av,ac,int(unique.sum()),virtual)
  lookup[g]=winner;rows.append((g,winner,*(info if info is not None else (0,)*8)))
 return cut,lookup,rows

def apply(x,e,s,score,raw,cut,lookup):
 group=ctx(x,e,s,cut);k=lookup[group];alt=rules(x,raw);p=s.copy();i=np.flatnonzero(k>=0);p[i]=alt[i,k[i]];return p,np.ascontiguousarray(score[np.arange(len(x)),p],dtype='f4')
def quick(a,o):
 i=np.flatnonzero((o>=0)&(a['valid']>0));v=a['y'][i,o[i]];return np.array([(o>=0).sum(),(v>0).sum(),v.sum(dtype='i8')],dtype='i8')
def quality(v,base):
 return (v[1]-base[1],v[2]-base[2],v[0]-base[0]) if v[0]>=base[0] and v[1]*base[0]>=base[1]*v[0] and v[2]>=base[2] else (-10**15,-10**15,-10**15)
def calibrate(a,e,b,sc,nth,parent,es,score):
 baseline=quick(a,parent);qs=np.unique(np.r_[np.quantile(score,[.6,.75,.85,.9,.94,.97,.985,.995,.999]),np.inf]);best=(0,0,0);th=np.full(3,np.inf);pen=0.
 def eval(v,p):
  no,eo=pressure_route(a,e,b,sc,nth,es,score,v,p);return quality(quick(a,no)+quick(e,eo),baseline)
 # First uniform, then independently refine three trigger families and congestion shadow price.
 for q in qs:
  v=np.full(3,q);g=eval(v,0.)
  if g>best:best=g;th=v
 uniform=th.copy();u=best
 for p in (0.,.035,.07,.12):
  for q in qs:
   v=np.full(3,q);g=eval(v,p)
   if g>best:best=g;th=v;pen=p
 for k in (0,1,2):
  ii=e['reason']==k+1;levels=np.unique(np.r_[np.quantile(score[ii],[.65,.8,.9,.95,.98,.995]),np.inf]);
  for q in levels:
   v=th.copy();v[k]=q;g=eval(v,pen)
   if g>best:best=g;th=v
 return uniform,th,pen,u,best

def event_selected(m,mode):
 with np.load(O/f'event_decisions_{mode}_{m}.npz',allow_pickle=False) as z:
  n=int(z['event_n']);a=np.unpackbits(z['R51_quality_event_chosen'])[:n];b=np.unpackbits(z['R51_quality_event_sell'])[:n];return np.where(a,b,-1).astype('i1')
def run():
 prev=[None,None];rec=[];cal=[];qa=[];reli=[];receipt=[];ac=Actual();nm=NativeModels();
 with zipfile.ZipFile(ARC) as arc:
  cal40=[pd.read_csv(io.BytesIO(arc.read(f'AOVL30_v10/expanded_calibration_{mode}.csv'))) for mode in (0,1)]
  for m in range(1,10):
   st=time.perf_counter();e=np.fromfile(T/f'e{m}.events',E);x=feature(np.memmap(T/f'e{m}.features','f4','r').reshape(-1,60),e['reason']);p=None
   if m>1:
    models=[lgb.Booster(model_file=str(O/f'event_head_{m}_{k}.txt')) for k in range(7)];p=nm.pred(x,models)
   for mode in (0,1):
    a,b,base,z,lab,ct=v10.load(m,mode);parent,control,r44=parent_info(arc,m,mode);sc,cov=basepack(a,b,base,z,arc,mode,m);del z,ct,cov;nth=float(cal40[mode][(cal40[mode].month==m)&(cal40[mode].model=='R40_coverage')].threshold.iloc[0]);eo=np.full(len(e),-1,'i1');out={};arr={};names=('R55_polarity','R56_capacity')
    if m==1:
     for name in names:arr[name]=(parent.copy(),eo.copy())
     prev[mode]=(a,e,x,base,sc,nth,parent,None,None,None,event_selected(m,mode))
    else:
     with np.load(O/f'event_actual_{mode}_{m}.npz') as f:w=f['actual'],f['perfect']
     s,score,raw=infer(x,p,ac,w);pa,pe,px,pb,psc,pnth,pp,ps,pscore,praw,psel=prev[mode]
     if m==2:
      # Same initial historical calibration contract as R50–R54.
      ps,pscore,praw=infer(px,nm.pred(px,models),ac,w);psc=np.full((len(pa),2),-1.,'f4');psc[np.flatnonzero(pp>=0),pp[pp>=0]]=1.;pb=np.where(pp>=0,pp,pb).astype('i1');pnth=0.
     cut,lookup,r=learn(px,pe,ps,praw,psel,pa['dt'][-1]);oldside,oldscore=apply(px,pe,ps,pscore,praw,cut,lookup);side,val=apply(x,e,s,score,raw,cut,lookup);uniform,th,pen,u,best=calibrate(pa,pe,pb,psc,pnth,pp,oldside,oldscore)
     for name,h,pn in [('R55_polarity',uniform,0.),('R56_capacity',th,pen)]:
      arr[name]=pressure_route(a,e,base,sc,nth,side,val,h,pn);cal.append(dict(schedule=mode,month=m,model=name,threshold_extreme=h[0],threshold_recovery=h[1],threshold_both=h[2],pressure_penalty=pn,active_contexts=int((lookup>=0).sum()),proposed_switches=int((side!=s).sum()),vol_cut1=cut[0],vol_cut2=cut[1]));
      if m in (2,5,9):
       k=4000;j=np.searchsorted(e['f'],int(a['f'][k-1]),side='right');n1,e1=pressure_route(a[:k],e[:j],base[:k],sc[:k],nth,side[:j],val[:j],h,pn);assert np.array_equal(n1,arr[name][0][:k]) and np.array_equal(e1,arr[name][1][:j]);qa.append(dict(schedule=mode,month=m,model=name,comparisons=k+j))
     for g,j,n,w0,c,av,aw,ac0,vn,vw in r:reli.append(dict(schedule=mode,month=m,context=g,rule=j,paired_rows=n,win_delta=w0,cash_delta_cents=c,actual_rows=av,actual_win_delta=aw,actual_cash_delta_cents=ac0,virtual_rows=vn,virtual_direction_delta=vw))
     np.savez_compressed(O/f'polarity_{mode}_{m}.npz',cut=cut,lookup=lookup,uniform=uniform,threshold=th,penalty=pen);prev[mode]=(a,e,x,base,sc,nth,parent,s,score,raw,event_selected(m,mode))
    for name,(no,eo) in arr.items():
     r=combined(a,e,no,eo);r.update(schedule=mode,month=m,model=name,native_retained=int(((no>=0)&(parent>=0)).sum()),native_added=int(((no>=0)&(parent<0)).sum()),native_removed=int(((no<0)&(parent>=0)).sum()));rec.append(r);pack_decision(out,name,no,eo);receipt.append(dict(schedule=mode,month=m,model=name,native_sha256=hashlib.sha256(no.tobytes()).hexdigest(),event_sha256=hashlib.sha256(eo.tobytes()).hexdigest()))
    np.savez_compressed(O/f'competitive_decisions_{mode}_{m}.npz',native_n=len(a),event_n=len(e),**out)
   print('competitive',m,round(time.perf_counter()-st,2),flush=True)
 for name,r in [('competitive_monthly',rec),('competitive_calibration',cal),('competitive_qa',qa),('competitive_reliability',reli),('competitive_receipt',receipt)]:pd.DataFrame(r).to_csv(O/f'{name}.csv',index=False)
if __name__=='__main__':run()
