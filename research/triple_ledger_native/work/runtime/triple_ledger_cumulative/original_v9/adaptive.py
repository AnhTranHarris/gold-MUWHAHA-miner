"""R35: separately matured actual economic and positive-only virtual memories.
Selected modeled trades are the only online feedback source. Static probes remain offline training evidence.
"""
from research import *
@njit(cache=True)
def allocate(dt,t,score,side,th,groups,y,valid,path,p,typ):
 out=np.full(len(dt),-1,np.int8);slots=np.full(3,-1,np.int64);last=np.full((2,263),-1,np.int64);n=np.zeros((2,263,2));r=np.zeros((2,263,2,3));vn=np.zeros((2,263));vr=np.zeros((2,263));j=0
 for i in range(len(dt)):
  while j<i and t[j]+32000<=dt[i]:
   if out[j]>=0 and valid[j]:
    s=out[j];best=int(y[j,1]>y[j,0]);good=y[j,best]>0 and y[j,0]!=y[j,1]
    for h in range(2):
     g=groups[j,h+1];half=1800000. if h==0 else 7200000.;k=np.exp(-max(0.,dt[i]-last[h,g])/half) if last[h,g]>=0 else 1.;last[h,g]=dt[i];n[h,g]*=k;r[h,g]*=k;vn[h,g]*=k;vr[h,g]*=k;n[h,g,s]+=1
     r[h,g,s,0]+=(y[j,s]>0)-p[j,s,0];r[h,g,s,1]+=(y[j,s]>20)-p[j,s,1];r[h,g,s,2]+=path[j,s,2]/30000.-p[j,s,2]
     if good:
      vn[h,g]+=1;vr[h,g]+=(2*best-1)*np.tanh(abs(y[j,1]-y[j,0])/100.)
   j+=1
  s=side[i];sc=score[i];slot=-1
  for k in range(3):
   if slots[k]<dt[i]:slot=k;break
  if slot<0:continue
  corr=np.zeros(2);vcor=0.
  for h in range(2):
   g=groups[i,h+1];half=1800000. if h==0 else 7200000.;k=np.exp(-max(0.,dt[i]-last[h,g])/half) if last[h,g]>=0 else 1.;last[h,g]=dt[i];n[h,g]*=k;r[h,g]*=k;vn[h,g]*=k;vr[h,g]*=k
   for a in range(2):corr[a]+=(.45*r[h,g,a,0]+.35*r[h,g,a,1]+.20*r[h,g,a,2])/(n[h,g,a]+45.)*.5
   vcor+=.5*vr[h,g]/(vn[h,g]+75.)
  # Actual side reliability governs admission; virtual economic correction may influence direction only.
  d=.55*(p[i,1,0]-p[i,0,0])+.30*(p[i,1,1]-p[i,0,1])+.15*(p[i,1,2]-p[i,0,2])+.55*(corr[1]-corr[0])+.12*vcor
  if typ==1 and abs(d)>.09:s=int(d>0)
  sc+=.28*corr[s]
  if sc<th:continue
  if t[i]-dt[i]>2000:slots[slot]=dt[i]+2000
  else:out[i]=s;slots[slot]=t[i]+30000
 return out

def prep(m,mode,w):
 a,b,s,x=data(m,mode);z=transform(x,np.memmap(T/f'm{m}.feat','f4','r').reshape(-1,64));p=(z@w).reshape(-1,2,10);surv=np.minimum.accumulate(np.clip(p[:,:,:6],0,1),axis=2);pred=np.stack([surv[:,:,0],surv[:,:,2],np.clip(p[:,:,8],0,1)],axis=2);q=.40*pred[:,:,0]+.25*pred[:,:,1]+.15*surv[:,:,4]+.10*pred[:,:,2]+.10*np.tanh(p[:,:,6]);score=.75*a['p'][np.arange(len(a)),1+s]+.25*q[np.arange(len(a)),s];path=np.fromfile(T/f'm{m}.path','i4').reshape(-1,2,4);return (a,b,s,score,pred,path)
def call(k,th,typ):
 a,b,s,score,p,path=k;return allocate(a['dt'].copy(),a['t'].copy(),score,s,th,a['group'].copy(),a['y'].copy(),a['valid'].copy(),path,p,typ)
def run35(mode):
 rec=[];cal=[];qa=[]
 for m in range(1,10):
  w=np.load(O/f'coeff_{mode}_{m}.npz')['coef'];k=prep(m,mode,w);a,b,s,score,p,path=k;arrays={}
  if m>1:prev=prep(m-1,mode,w);n=int((prev[1]['side']>=0).sum())
  for typ,name in enumerate(['R35_margin_memory','R35_corrective_memory']):
   if m==1:o=b['side'].astype('i1');th=np.nan
   else:
    lo=float(prev[3].min())-.5;hi=float(prev[3].max())+.5
    for _ in range(16):
     th=(lo+hi)/2
     if (call(prev,th,typ)>=0).sum()>n:lo=th
     else:hi=th
    th=hi;o=call(k,th,typ)
    if m in (2,5,9):
     cap=4000;aa=a[:cap].copy();aa['y'][aa['t']+32000>aa['dt'][-1]]=99999;xx=path[:cap].copy();xx[aa['t']+32000>aa['dt'][-1]]=99999;short=call((aa,b[:cap],s[:cap],score[:cap],p[:cap],xx),th,typ);assert np.array_equal(short,o[:cap]);qa.append(dict(schedule=mode,month=m,model=name,comparisons=cap))
   arrays[name]=o;cal.append(dict(schedule=mode,month=m,model=name,threshold=th,trades=int((o>=0).sum())))
   i=np.flatnonzero(o>=0);ss=o[i];g=a['valid'][i]>0;v=a['y'][i,ss];vv=v[g];q=path[i,ss];ex=g&(np.sum(a['y'][i]>0,axis=1)==1);parent=b['side'];r=dict(schedule=mode,month=m,model=name,trades=len(i),strict=int(g.sum()),unknown=int((~g).sum()),wins=int((vv>0).sum()),losses=int((vv<0).sum()),breakeven=int((vv==0).sum()),gross_profit_cents=int(vv[vv>0].sum(dtype='i8')),gross_loss_cents=int(vv[vv<0].sum(dtype='i8')),net_cents=int(vv.sum(dtype='i8')),exclusive=int(ex.sum()),correct=int((ex&(v>0)).sum()),active_days=len(np.unique(a['t'][i]//86400000)),positive_ms=int(q[g,1].sum(dtype='i8')),margin_ms=int(q[g,2].sum(dtype='i8')),win_10=int((g&(v>10)).sum()),win_20=int((g&(v>20)).sum()),net_20=int((vv-20).sum(dtype='i8')),new=int((parent[i]<0).sum()),removed=int(((parent>=0)&(o<0)).sum()))
   for sd,lab in [(0,'buy'),(1,'sell')]:z=ss==sd;r[lab+'_trades']=int(z.sum());r[lab+'_wins']=int((z&g&(v>0)).sum());r[lab+'_net_cents']=int(v[z&g].sum(dtype='i8'))
   rec.append(r)
  out={};
  for name,v in arrays.items():out[name+'_chosen']=np.packbits(v>=0);out[name+'_sell']=np.packbits(v==1)
  np.savez_compressed(O/f'adaptive_decisions_{mode}_{m}.npz',n=len(a),**out);pd.DataFrame(rec).to_csv(O/f'adaptive_monthly_{mode}.csv',index=False);pd.DataFrame(cal).to_csv(O/f'adaptive_calibration_{mode}.csv',index=False);pd.DataFrame(qa).to_csv(O/f'adaptive_qa_{mode}.csv',index=False);print(mode,m,flush=True)
if __name__=='__main__':run35(int(sys.argv[1]))
