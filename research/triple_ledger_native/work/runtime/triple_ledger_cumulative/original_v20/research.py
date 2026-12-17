import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='2'
import numpy as np,pandas as pd,ctypes as C,sys,time,subprocess
from pathlib import Path
from scipy.linalg import solve
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl20');P=Path('/tmp/aovl17');V=Path('/tmp/aovl16');lib=C.CDLL(str(T/'router.so'));lib.route.argtypes=[C.c_int]+[C.c_void_p]*7
D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')]);S=np.dtype([('d','i4'),('f','i4'),('valid','i4'),('b','i4'),('s','i4'),('delta1','i4'),('delta5','i4'),('eligible','i4'),('x','f4',(72,))]);Q=np.dtype([('t','i8'),('b','i4'),('a','i4')])
COLS=[np.arange(36),np.arange(36,72),np.arange(156)]
def load(m):
 r=np.fromfile(P/f'm{m}.rows',D);n=len(r);p=np.full((n,2),-1,'i1');a=np.load(V/f'input{m}.npz');i=np.searchsorted(r['f'],a['f']);assert np.array_equal(r['f'][i],a['f']);p[i]=a['p'];q=np.memmap(V/f'raw/month{m:02}.bin',Q,'r');return r,p,q

def raw(z,reg,i):return np.column_stack([z['x'][i],reg[i]]).astype('f4')
def basis(x,mu,sd,A,phase):
 z=np.clip((x-mu)/sd,-5,5);u=np.tanh(z);return np.ascontiguousarray(np.column_stack([np.ones(len(x),'f4'),u,np.cos(z@A+phase),u*u]),dtype='f4')
def fit(x,y,seed,reg=450):
 rng=np.random.default_rng(seed);mu=x.mean(0);sd=np.maximum(x.std(0),.025);A=rng.normal(0,.6/np.sqrt(x.shape[1]),(x.shape[1],32)).astype('f4');ph=rng.uniform(-np.pi,np.pi,32).astype('f4');B=basis(x,mu,sd,A,ph);G=(B.T@B).astype('f8');G.flat[::len(G)+1]+=reg;W=solve(G,(B.T@y).astype('f8'),assume_a='pos').astype('f4');return mu,sd,A,ph,W

def pred(x,model):return basis(x,*model[:4])@model[4]
def targets(y,s):
 a=y[:,s];b=y[:,1-s];return np.column_stack([a>0,np.clip(a/100,-5,12),(a>0)&(b<=0),a>b,np.tanh((a-b)/100)]).astype('f4')
def metrics(r,p,q,d,y,v,o,st,mode,name,m):
 i=np.flatnonzero(o>=0);s=o[i];k=st[i];f=d[k,i]+1;g=y[k,i,s];a=y[k,i,1-s];vv=v[k,i];w=vv&(g>0);ex=vv&((g>0)!=(a>0));b=s==0;assert len(np.unique(f))==len(f);di=d[k,i];order=np.argsort(di);ends=np.sort(q['t'][f]+30000);assert (np.arange(len(i))-np.searchsorted(ends,q['t'][di[order]],'left')).max(initial=0)<3
 return dict(month=m,schedule=mode,model=name,trades=len(i),wins=int(w.sum()),net_cents=int(g[vv].sum(dtype='i8')),strict=int(vv.sum()),unknown=int((~vv).sum()),losses=int((vv&(g<0)).sum()),zero=int((vv&(g==0)).sum()),gross_profit=int(g[w].sum(dtype='i8')),gross_loss=int(g[vv&(g<0)].sum(dtype='i8')),exclusive=int(ex.sum()),exclusive_correct=int((ex&w).sum()),regret=int(np.maximum(a[vv]-g[vv],0).sum(dtype='i8')),buy_trades=int(b.sum()),buy_wins=int((b&w).sum()),buy_net=int(g[b&vv].sum(dtype='i8')),sell_trades=int((~b).sum()),sell_wins=int((~b&w).sum()),sell_net=int(g[~b&vv].sum(dtype='i8')),stage1=int((k==1).sum()),stage2=int((k==2).sum()),new=int(((o>=0)&(p<0)).sum()),lost=int(((o<0)&(p>=0)).sum()),changed=int(((o>=0)&(p>=0)&(o!=p)).sum()))
def route(q,d,el,offers,priority=None):
 n=d.shape[1];o=np.empty(n,'i1');st=np.empty(n,'i1');t=np.ascontiguousarray(q['t']);off=np.ascontiguousarray(offers,'i1');pr=np.ones_like(off,'f4') if priority is None else np.ascontiguousarray(priority,'f4');lib.route(n,*[v.ctypes.data for v in (np.ascontiguousarray(d),t,off,np.ascontiguousarray(el,'u1'),pr,o,st)]);return o,st

def offer(p,k=0):
 a=np.full((3,len(p)),-1,'i1');a[k]=p;return a

def correction(p,y,v,score):
 out=[]
 for s in (0,1):
  j=np.flatnonzero((p==1-s)&v);dif=score[j,s]-score[j,1-s];ww=(y[j,s]>0).astype('i4')-(y[j,1-s]>0);cash=y[j,s].astype('i8')-y[j,1-s];best=(0,0);th=np.inf
  if len(j):
   for t in np.unique(np.quantile(dif,[0,.25,.5,.7,.85,.95,.98,.995,.999])):
    hit=dif>max(t,0);w=int(ww[hit].sum());c=int(cash[hit].sum());
    if hit.sum()>=20 and w>=0 and c>=0 and (w,c)>best:best=(w,c);th=max(t,0.)
  out.append(th)
 return out

def correct(p,score,th):
 c=p.copy();d=score[:,0]-score[:,1];c[(p==1)&(d>th[0])]=0;c[(p==0)&(-d>th[1])]=1;return c

def main(m):
 r,p,q=load(m);n=len(r);z=[np.memmap(T/f'm{m}.{k}',S,'r') for k in range(3)];reg=np.memmap(P/f'm{m}.reg','f4','r',shape=(n,84));j=np.flatnonzero((p>=0).any(1));jj=np.arange(n);d=np.stack([a['d'] for a in z]);el=np.stack([a['eligible'] for a in z]).astype('u1');v=np.stack([a['valid']>0 for a in z]);y=np.stack([np.column_stack([a['b'],a['s']]) for a in z]);assert np.array_equal(v[0],r['valid']>0);assert np.array_equal(y[0,v[0]],r['y'][v[0]])
 # prior months: sample from all eligible strict rows, plus parent-selected subset; embargo at end
 scores=np.zeros((3,len(j),3,2),'f4');full=np.zeros((n,2),'f4');fullwin=full.copy();models={};rng=np.random.default_rng(2000+m)
 for k in range(3):
  good=v[k]&(el[k]>0)&(q['t'][np.minimum(d[k]+1,len(q)-1)]<q['t'][-1]-35000);a=np.flatnonzero(good);b=j[good[j]];i=np.unique(np.r_[rng.choice(a,min(len(a),30000),False),rng.choice(b,min(len(b),15000),False)]);np.savez(T/f'train{m}_{k}.npz',x=raw(z[k],reg,i),y=y[k,i]);
  if m==1:continue
  hist=[np.load(T/f'train{h}_{k}.npz') for h in range(max(1,m-2),m)];x=np.concatenate([h['x'] for h in hist]);yy=np.concatenate([h['y'] for h in hist]);
  for col,cols in enumerate(COLS):
   for s in range(2):
    model=fit(x[:,cols],targets(yy,s),20000+100*m+10*k+col*2+s);models[f'{k}_{col}_{s}']=model
    for lo in range(0,len(j),40000):
     ix=j[lo:lo+40000];g=pred(raw(z[k],reg,ix)[:,cols],model);scores[k,lo:lo+len(ix),col,s]=g[:,0]+.15*g[:,1]+.25*g[:,2]+.2*g[:,4]
    if k==0 and col==2:
     for lo in range(0,n,60000):
      ix=slice(lo,min(n,lo+60000));g=pred(raw(z[k],reg,ix)[:,cols],model);full[ix,s]=g[:,1]+3*g[:,0];fullwin[ix,s]=g[:,0]
 if models:np.savez_compressed(O/f'heads{m}.npz',**{f'{key}_{i}':a for key,val in models.items() for i,a in enumerate(val)})
 # independent event-mark calibration diagnostic (no price direction as fact)
 di=d[0];f=di+1;db=q['b'][f]-q['b'][di];da=q['a'][f]-q['a'][di];mark=(np.sign(db)+1)*3+np.sign(da)+1;xx=z[0]['x'];haz=[]
 for k in range(4):
  b=xx[:,k*9:(k+1)*9];pr=b[jj,mark];haz.append(dict(month=m,model=['global','last_mark','context_fast','context_slow'][k],n=n,logloss=float(-np.log(np.maximum(pr,1e-9)).mean()),accuracy=float((b.argmax(1)==mark).mean())))
 pd.DataFrame(haz).to_csv(O/f'hazard_{m}.csv',index=False)
 prev=dict(np.load(T/f'pred{m-1}.npz')) if m>1 else None;out={};rows=[];cal=[];save={'f':r['f'],'d':d};gatepred=np.zeros((2,2,len(j),2),'f4');gateX=np.stack([raw(z[k],reg,j) for k in range(2)]);gatemodels={};
 for mode in range(2):
  par=p[:,mode];pj=par[j];base=offer(par);b0=route(q,d,el,base);assert np.array_equal(b0[0],par);variants={'parent':b0};
  for col,name in enumerate(['R129_hazard','R130_liquidity','R131_joint']):
   th=correction(prev['p'][:,mode],prev['y'][0],prev['v'][0],prev['scores'][0,:,col]) if m>=3 else [np.inf]*2;c=par.copy();c[j]=correct(pj,scores[0,:,col],th);variants[name]=route(q,d,el,offer(c));cal.append(dict(month=m,schedule=mode,model=name,buy=th[0],sell=th[1]))
  # standalone and forced stage timing controls, including new side decision at same delayed fill
  stage_sides=[]
  for k in range(3):
   sel=par.copy();sel[j]=np.where(pj>=0,scores[k,:,2].argmax(1),-1) if m>=2 else pj;stage_sides.append(sel)
   if k==0:variants['R131_unrestricted']=route(q,d,el,offer(sel))
   else:
    variants[f'R132_delay{k}_same']=route(q,d,el,offer(par,k));variants[f'R132_delay{k}_direction']=route(q,d,el,offer(sel,k))
  # Train stage1 -> stage2 and stage0 -> observed stage1 policy using PRIOR predictions/outcomes, no current labels
  for k in [1,0]:
   if m<3:continue
   pp=prev['p'][:,mode];py=prev['y'];pv=prev['v'];pe=prev['el'];ps=prev['scores'];sel1=ps[1,:,2].argmax(1);sel2=ps[2,:,2].argmax(1);old=np.maximum(pp,0);ix=np.arange(len(pp));fromside=sel1 if k==1 else old;destside=sel2 if k==1 else prev['policy_side'][mode];deststage=np.full(len(pp),2) if k==1 else prev['policy_stage'][mode];destside=np.maximum(destside,0);ys=py[k,ix,fromside];yt=py[deststage,ix,destside];good=(pp>=0)&pv[k]&pv[deststage,ix]&(pe[k]>0)&(pe[deststage,ix]>0)&prev['embargo'];tar=np.column_stack([(yt>0).astype('f4')-(ys>0),np.clip((yt-ys)/100,-8,8)]).astype('f4');model=fit(prev['gx'][k,good],tar[good],20200+10*m+mode*2+k,800);gatemodels[f'{mode}_{k}']=model;gatepred[mode,k]=pred(gateX[k],model)
  # Stage 1 choice uses current observed stage1 evidence only; 0 chooses whether to enter or initiate WAIT.
  # Prior month gate forecasts calibrate both levels independently for win/cash gain, then full route validates actual capacity effect.
  def make(pp,ss,gp,threshold0,threshold1,dd,tt):
   k1=(gp[1,:,0]+.25*gp[1,:,1]>threshold1)&(pp>=0)&((tt[dd[1]]-tt[dd[0]])<1000)&((dd[1]-dd[0])<12);side1=ss[1,:,2].argmax(1);side2=ss[2,:,2].argmax(1);ks=np.where(k1,2,1);sides=np.where(k1,side2,side1);wait=(gp[0,:,0]+.25*gp[0,:,1]>threshold0)&(pp>=0);return wait,ks,sides
  th0=th1=np.inf
  if m>=4:
   pp=prev['p'][:,mode];gp=prev['gate'][mode];py=prev['y'];pv=prev['v'];pe=prev['el'];ix=np.arange(len(pp));sel1=prev['scores'][1,:,2].argmax(1);sel2=prev['scores'][2,:,2].argmax(1);s0=np.maximum(pp,0);g=gp[1,:,0]+.25*gp[1,:,1];best=(0,0);eligible=(pp>=0)&pv[1]&pv[2]&(pe[1]>0)&(pe[2]>0)&(prev['dt1']<1000)&(prev['ordinal1']<12)
   if eligible.any():
    for t in np.quantile(g[eligible],[.5,.75,.9,.97,.995]):
     hit=eligible&(g>max(0,t));a=py[1,ix,sel1];b=py[2,ix,sel2];w=int(((b[hit]>0).astype('i4')-(a[hit]>0)).sum());c=int((b[hit]-a[hit]).sum(dtype='i8'))
     if hit.sum()>=20 and w>=0 and c>=0 and (w,c)>best:best=(w,c);th1=max(0,t)
   k1=(g>th1)&(prev['dt1']<1000)&(prev['ordinal1']<12);ks=np.where(k1,2,1);sides=np.where(k1,sel2,sel1);a=py[0,ix,s0];b=py[ks,ix,sides];g=gp[0,:,0]+.25*gp[0,:,1];eligible=(pp>=0)&pv[0]&pv[ks,ix]&(pe[ks,ix]>0);best=(0,0)
   if eligible.any():
    for t in np.quantile(g[eligible],[.5,.75,.9,.97,.995,.999]):
     hit=eligible&(g>max(0,t));w=int(((b[hit]>0).astype('i4')-(a[hit]>0)).sum());c=int((b[hit]-a[hit]).sum(dtype='i8'))
     if hit.sum()>=20 and w>=0 and c>=0 and (w,c)>best:best=(w,c);th0=max(0,t)
  wait,ks,sides=make(pj,scores,gatepred[mode],th0,th1,d[:,j],q['t']);fo=base.copy();fo[0,j[wait]]=-1
  for k in [1,2]:
   h=wait&(ks==k);fo[k,j[h]]=sides[h]
  variants['R132_serial_wait']=route(q,d,el,fo);cal.append(dict(month=m,schedule=mode,model='R132_serial_wait',buy=th0,sell=th1,wait=int(wait.sum())))
  # preserve stage1 policy at all parent anchors to teach next month stage0 gate
  if mode==0:polstage=np.empty((2,len(j)),'i1');polside=polstage.copy()
  polstage[mode]=ks;polside[mode]=sides
  # Full population original-stage competition, calibrated using preceding month actual replay on ALL candidates.
  for label,obj in [('R134_quality','quality'),('R134_volume','volume')]:
   th=np.inf;best=None
   def build(pp,ss,threshold):
    o=offer(pp);pr=np.zeros_like(o,'f4');pr[0,pp>=0]=1e6;val=ss.max(1);ii=(pp<0)&(val>threshold);o[0,ii]=ss[ii].argmax(1);pr[0,ii]=val[ii];return o,pr
   if m>=3:
    rr,pa,qq=load(m-1);pp=pa[:,mode];pz=np.load(T/f'full{m-1}.npz');pd0=rr['f']-1;pdec=np.tile(pd0,(3,1));pel=np.zeros_like(pdec,'u1');pel[0]=(qq['t'][rr['f']]-qq['t'][pd0]<=2000);py=np.tile(rr['y'][None,:,:],(3,1,1));pv=np.tile((rr['valid']>0)[None,:],(3,1));bb=metrics(rr,pp,qq,pdec,py,pv,*route(qq,pdec,pel,offer(pp)),mode,'parent',m-1);ss=pz['score'];vals=ss[pp<0].max(1)
    for t in np.quantile(vals,[.9,.95,.98,.99,.995,.999,.9995]):
     oo,pr=build(pp,ss,t);rec=metrics(rr,pp,qq,pdec,py,pv,*route(qq,pdec,pel,oo,pr),mode,'cal',m-1)
     if obj=='quality' and (rec['trades']<bb['trades'] or rec['wins']*bb['trades']<bb['wins']*rec['trades'] or rec['net_cents']<bb['net_cents']):continue
     key=(rec['net_cents'],rec['wins']) if obj=='quality' else (-abs(rec['trades']-bb['trades']*1.04),rec['net_cents'])
     if best is None or key>best:best=key;th=float(t)
   oo,pr=build(par,full,th);variants[label]=route(q,d,el,oo,pr);cal.append(dict(month=m,schedule=mode,model=label,buy=th,sell=th))
  for name,(oo,ss) in variants.items():
   rows.append(metrics(r,par,q,d,y,v,oo,ss,mode,name,m));key=f'{mode}_{name}';i=np.flatnonzero(oo>=0).astype('i4');save[key+'_i']=i;save[key+'_s']=oo[i];save[key+'_k']=ss[i]
 if gatemodels:np.savez_compressed(O/f'gates{m}.npz',**{f'{key}_{i}':a for key,val in gatemodels.items() for i,a in enumerate(val)})
 np.savez(T/f'pred{m}.npz',p=p[j],y=y[:,j],v=v[:,j],el=el[:,j],scores=scores,gx=gateX,gate=gatepred,policy_side=polside,policy_stage=polstage,dt1=q['t'][d[1,j]]-q['t'][d[0,j]],ordinal1=d[1,j]-d[0,j],embargo=q['t'][d[2,j]]<q['t'][-1]-35000);np.savez(T/f'full{m}.npz',score=full)
 pd.DataFrame(rows).to_csv(O/f'monthly_{m}.csv',index=False);pd.DataFrame(cal).to_csv(O/f'calibration_{m}.csv',index=False);np.savez_compressed(O/f'decisions{m}.npz',**save);(O/f'done{m}').write_text('complete\n');print('complete',m,n,len(rows),flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
