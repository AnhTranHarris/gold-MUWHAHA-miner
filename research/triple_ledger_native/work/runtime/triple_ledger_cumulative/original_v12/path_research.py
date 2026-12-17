"""R63–R66: independent first-passage, exclusive opportunity and cross-model specialists.
Retrospective path labels are used solely in preceding-month fitting. Admission unchanged.
"""
from research import *

def target(y,l,s):
 v=y[:,s];o=1-s;first=l[:,s,0];other=l[:,o,0];return np.column_stack([v>0,(v>0)&(y[:,o]<=0),np.arcsinh(v/100.),np.exp(-first/5000.)*(first<=30000),np.exp(-l[:,s,1]/7000.)*(l[:,s,1]<=30000),((first<other)&(first<=30000)),np.tanh(l[:,s,2]/100.),l[:,s,5]/30000.]).astype('f4')
def pscore(p):return .35*np.clip(p[:,0],0,1)+.15*np.clip(p[:,1],0,1)+.20*(.5+.5*np.tanh(p[:,2]))+.12*p[:,3]+.07*p[:,4]+.05*p[:,5]+.03*p[:,6]+.03*p[:,7]
def peer(arc,m,mode,n,e):
 # Independent inherited decisions, absence of a trade is no directional recommendation.
 z=[]
 for fn,keys in [(f'event_decisions_{mode}_{m}.npz',['R50_clock','R51_quality','R54_volume']),(f'competitive_decisions_{mode}_{m}.npz',['R55_polarity','R56_capacity'])]:
  with np.load(io.BytesIO(arc.read('AOVL30_v11/'+fn)),allow_pickle=False) as a:
   for k in keys:z.append(np.r_[decode(a,k+'_native',n),decode(a,k+'_event',e)])
 return np.stack(z,axis=1)
def choose_peer(hist,g,base,peers,sc):
 # Expert deferral based on prior-month performance on exact shared opportunity anchors.
 # No vote unless prior matched-context outcomes support both win and economic improvements.
 y,v,pg,pb,ps,pp=hist;out=base.copy();rows=[]
 for k in range(4):
  for s in (0,1):
   i=(pg==k)&(pb==s)&(v>0);j=(g==k)&(base==s);a=y[i,s];b=y[i,1-s];dw=(b>0).astype(int)-(a>0);dc=b-a;best=(0,0);chosen=-1;threshold=np.inf;pred=ps[i];old=pp[i];now=peers[j];cur=sc[j];idx=np.flatnonzero(j)
   for h in range(5):
    # combine alternate advisor with independently predicted path evidence.
    mask=old[:,h]==1-s;z=pred[:,0]*(1-2*s)
    if mask.sum()<50:continue
    for th in np.unique(np.r_[0,np.quantile(z[mask],[.25,.5,.75])]):
     mm=mask&(z>th);a1=int(dw[mm].sum());b1=int(dc[mm].sum(dtype='i8'))
     if mm.sum()>=30 and a1>=0 and b1>=0 and (a1,b1)>best:best=(a1,b1);chosen=h;threshold=th
   if chosen>=0:out[idx[(now[:,chosen]==1-s)&(cur[:,0]*(1-2*s)>threshold)]]=1-s
   rows.append((k,s,chosen,threshold,*best))
 return out,rows

def main():
 hist=[];prev=[None,None];rows=[];pairs=[];cal=[];forensic=[];train=[];rng=np.random.default_rng(6301);names=['parent','R63_first_passage','R64_exclusive','R65_path_ensemble','R66_peer_deferral'];
 with zipfile.ZipFile(A) as arc:
  for m in range(1,10):
   st=time.perf_counter();n,y,v,g,dt,t,f,parents,dc,x=load(m,arc);end=max(dt);z=[basis(dc,x,g,s) for s in (0,1)];del dc,x
   l=np.concatenate([np.memmap(T/f'path{m}.native','i4','r').reshape(-1,2,6),np.memmap(T/f'path{m}.event','i4','r').reshape(-1,2,6)]);assert len(l)==len(y)
   for k in range(4):
    for s in (0,1):
     i=(g==k)&(v>0);a=y[i,s];b=y[i,1-s];a1=l[i,s];b1=l[i,1-s];forensic.append(dict(month=m,formation=k,side=s,strict=len(a),profitable=int((a>0).sum()),exclusive=int(((a>0)&(b<=0)).sum()),first_profitable=int(((a1[:,0]<b1[:,0])&(a1[:,0]<=30000)).sum()),first5s=int((a1[:,0]<=5000).sum()),margin20=int((a1[:,1]<=30000).sum()),mean_adverse_cents=float(a1[:,2].mean()),mean_positive_duration_ms=float(a1[:,5].mean())))
   if hist:
    X=[np.concatenate([a['z'][s] for a in hist]) for s in (0,1)];Y=np.concatenate([a['y'] for a in hist]);L=np.concatenate([a['l'] for a in hist]);ex=(Y>0).sum(1)==1;p=[];e=[];coeff={}
    for s in (0,1):
     w=fit(X[s],target(Y,L,s),reg=150.);we=fit(X[s][ex],(Y[ex,s]>0).astype('f4'),reg=180.);p.append(z[s]@w);e.append(z[s]@we);coeff[f'{s}_path']=w;coeff[f'{s}_exclusive']=we;train.append(dict(month=m,side=s,path_rows=len(Y),exclusive_rows=int(ex.sum())))
    np.savez_compressed(O/f'path_heads_{m}.npz',**coeff);s0=pscore(p[1])-pscore(p[0]);s1=e[1]-e[0];sc=np.column_stack([s0,s1,.65*s0+.35*s1]).astype('f4')
   for mode,base in enumerate(parents):
    arr={k:base.copy() for k in names};pp=peer(arc,m,mode,n,len(y)-n)
    if hist:
     if prev[mode] is not None:
      old=prev[mode];tab={}
      for name,ids in [('R63_first_passage',(0,)),('R64_exclusive',(1,)),('R65_path_ensemble',(0,1,2))]:
       tbl=calc(old[:5],(0,1),ids);arr[name]=apply(base,sc,g,tbl);tab[name]=tbl
       for k in range(4):
        for s in (0,1):cal.append(dict(month=m,schedule=mode,model=name,group=k,side=s,expert=int(tbl[k,s,0]),threshold=tbl[k,s,1],prior_wins='',prior_cash=''))
      arr['R66_peer_deferral'],r=choose_peer(old,g,base,pp,sc)
      for k,s,h,th,w,c in r:cal.append(dict(month=m,schedule=mode,model='R66_peer_deferral',group=k,side=s,expert=h,threshold=th,prior_wins=w,prior_cash=c))
      np.savez_compressed(O/f'path_cal_{mode}_{m}.npz',**tab)
     k=(base>=0)&(t+32000<end);prev[mode]=(y[k].copy(),v[k].copy(),g[k].copy(),base[k].copy(),sc[k].copy(),pp[k].copy())
    out={}
    for name,o in arr.items():
     assert np.array_equal(o>=0,base>=0);d=stats(y,v,o);d.update(month=m,schedule=mode,model=name);rows.append(d);pack(o,n,name,out);i=np.flatnonzero((base>=0)&(v>0));a=y[i,base[i]];b=y[i,o[i]];pairs.append(dict(month=m,schedule=mode,model=name,switched=int((o[i]!=base[i]).sum()),rescued=int(((a<=0)&(b>0)).sum()),damaged=int(((a>0)&(b<=0)).sum()),delta_cents=int((b-a).sum(dtype='i8'))))
    np.savez_compressed(O/f'path_decisions_{mode}_{m}.npz',native_n=n,event_n=len(y)-n,**out)
   elig=(v>0)&(t+32000<end);ii=np.concatenate([rng.choice(j,min(len(j),14000),False) for k in range(4) if len(j:=np.flatnonzero(elig&(g==k)))]);hist.append(dict(z=[a[ii].copy() for a in z],y=y[ii].copy(),l=l[ii].copy()));hist=hist[-4:]
   for name,r in [('path_monthly',rows),('path_paired',pairs),('path_calibration',cal),('path_forensics',forensic),('path_training',train)]:pd.DataFrame(r).to_csv(O/f'{name}.csv',index=False)
   print('path month',m,'seconds',round(time.perf_counter()-st,2),flush=True)
 assert len(rows)==90
 a=pd.DataFrame(rows);b=a.groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();b['accuracy']=b.wins/b.trades;b['known_accuracy']=b.wins/b.strict;b['exclusive_accuracy']=b.exclusive_correct/b.exclusive;b.to_csv(O/'path_all.csv',index=False)
if __name__=='__main__':main()
