"""Second widening: true +/-1s,3s neighboring raw quote outcomes as historical targets.
Per-side / per-formation calibration from earlier prequential scores. Current features only.
"""
from research import *
import sys
NAMES=['R77_formation','R78_location','R79_location_cash']

def samples(a,x,m):
 idx=np.flatnonzero(a['pop']==2);lab=np.fromfile(T/f'm{m}.neighbor','i4').reshape(-1,4,2);assert len(idx)==len(lab);out=[]
 for s in (0,1):
  y=lab[:,:,s];ok=y>-1000000;count=ok.sum(1);anchor=a['y'][idx,s];eligible=(count>0)&(a['valid'][idx]>0)&(((a['mask'][idx]>>(3*s))&7)>0)&(a['t'][idx]+35000<a['dt'][-1]);ii=np.flatnonzero(eligible);ii=sample(ii,18000);z=basis(x[idx[ii]],a['mask'][idx[ii]],s);diff=anchor[ii,None].astype('f4')-y[ii];label=np.column_stack([np.tanh((anchor[ii]-y[ii].max(1))/100.),((diff>0)&ok[ii]).sum(1)/count[ii]]).astype('f4');out.append((z,label))
 return out

def pred(a,x,m,mode,h):
 idx=np.flatnonzero(a['pop']==2);out=np.zeros((len(a),2,2),'f4');ws={}
 with np.load(O/f'heads_{mode}_{m}.npz') as w:
  for s in (0,1):
   z=basis(x[idx],a['mask'][idx],s);f=form(a['mask'][idx],s);p=z@w[f'{s}_global_w'];local=p.copy()
   for k in range(3):
    i=f==k;local[i]=.45*p[i]+.55*(z[i]@w[f'{s}_local'][k])
   ac=z@w[f'{s}_actual'];v=np.clip(z@w[f'{s}_virtual'],0,1);cov=np.clip(z@w[f'{s}_coverage'],0,1);quality=lambda t:.58*np.clip(t[:,0],0,1)+.20*np.clip(t[:,1],0,1)+.22*(.5+.5*np.tanh(t[:,2]));base=(.82*quality(local)+.14*quality(ac)+.04*v)*(.65+.35*cov);X=np.concatenate([k[s][0] for k in h[-4:]]);Y=np.concatenate([k[s][1] for k in h[-4:]]);wn=fit(X,Y,180);pN=z@wn;rank=np.clip(.5+.5*pN[:,0],0,1)*.65+.35*np.clip(pN[:,1],0,1);out[idx,s,0]=base;out[idx,s,1]=(.90*base+.10*rank);ws[str(s)]=wn
 np.savez_compressed(O/f'location_heads_{mode}_{m}.npz',**ws);return out

def trial(a,p,score,th):
 groups=np.column_stack([form(a['mask'],s) for s in (0,1)]);adj=score.copy();
 for s in (0,1):
  for k in range(3):adj[groups[:,s]==k,s]-=th[s,k]
 # infinity converted to finite score to avoid an invalid arithmetic comparison; mask excludes ineligible sides.
 adj=np.nan_to_num(adj,neginf=-1e10,posinf=1e10);return route(a,p,adj,adj,adj,[0.,0.],3,0)

def cal(a,p,score,cash):
 base=faststats(a,p);th=np.full((2,3),np.inf);best=base;groups=[form(a['mask'],s) for s in (0,1)];vals={}
 for s in (0,1):
  for k in range(3):
   z=score[(a['pop']==2)&(groups[s]==k),s];vals[s,k]=[np.inf]+list(np.quantile(z,[.05,.5,.8,.95])) if len(z) else [np.inf]
 def rank(g):
  if cash:return (g['net_cents'],g['wins'])
  if g['trades']>=base['trades'] and g['wins']/g['trades']>=base['wins']/base['trades'] and g['net_cents']>=base['net_cents']:return (g['wins'],g['net_cents'])
  return (-1,-1)
 for s,k in ((0,0),(1,0),(0,1),(1,1),(0,2),(1,2)):
  old=th[s,k];bv=rank(best);bt=old
  for q in vals[s,k]:
   th[s,k]=q;g=faststats(a,trial(a,p,score,th));v=rank(g)
   if v>bv:bv=v;bt=q;best=g
  th[s,k]=bt
 return th

def run2():
 start=int(sys.argv[1]) if len(sys.argv)>1 else 1;stop=int(sys.argv[2]) if len(sys.argv)>2 else 9;h=[];prev=[None,None];rows=[];calrows=[];qa=[];receipts=[]
 if start>1:
  for name,d in [('formation_monthly',rows),('formation_calibration',calrows),('formation_qa',qa),('formation_receipt',receipts)]:
   z=pd.read_csv(O/f'{name}.csv');d.extend(z[z.month<start].to_dict('records'))
  for m in range(1,start):
   a,x,p=load(m)
   if m==start-1 and m>1:
    for mode in (0,1):prev[mode]=(a,p[mode],pred(a,x,m,mode,h))
   h.append(samples(a,x,m));h=h[-4:]
 for m in range(start,stop+1):
  st=time.perf_counter();a,x,parents=load(m)
  for mode in (0,1):
   p=parents[mode];save={}
   if m>1:pr=pred(a,x,m,mode,h)
   for k,name in enumerate(NAMES):
    j=0 if k==0 else 1
    if prev[mode] is None:th=np.full((2,3),np.inf);o=p.copy()
    else:
     pa,pp,ps=prev[mode];th=cal(pa,pp,ps[:,:,j],k==2);o=trial(a,p,pr[:,:,j],th);cut=min(12000,len(a));assert np.array_equal(trial(a[:cut],p[:cut],pr[:cut,:,j],th),o[:cut]);qa.append(dict(month=m,schedule=mode,model=name,prefix=cut))
    g=stats(a,o);g.update(month=m,schedule=mode,model=name,parent_removed=int(((p>=0)&(o<0)).sum()),parent_retained=int(((p>=0)&(o>=0)).sum()));rows.append(g);calrows.extend(dict(month=m,schedule=mode,model=name,side=s,formation=f,threshold=th[s,f]) for s in (0,1) for f in range(3));save[name+'_chosen']=np.packbits(o>=0);save[name+'_sell']=np.packbits(o==1);receipts.append(dict(month=m,schedule=mode,model=name,sha256=hashlib.sha256(o.tobytes()).hexdigest()))
   np.savez_compressed(O/f'formation_decisions_{mode}_{m}.npz',n=len(a),**save)
   if m>1:prev[mode]=(a,p,pr)
  h.append(samples(a,x,m));h=h[-4:];print(m,round(time.perf_counter()-st,1),flush=True)
  for name,d in [('formation_monthly',rows),('formation_calibration',calrows),('formation_qa',qa),('formation_receipt',receipts)]:pd.DataFrame(d).to_csv(O/f'{name}.csv',index=False)
if __name__=='__main__':run2()
