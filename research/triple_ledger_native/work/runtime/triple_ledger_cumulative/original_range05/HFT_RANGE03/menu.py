"""Joint entry direction and positive target nomination, identical timer across sides."""
import models as M,prepare as P
import numpy as np,pandas as pd,sys,hashlib,json
D=M.D;T=M.T;r=P.r;LAT=M.LAT;AI=np.array([0,2,4,6,7,8,9,10,12,14,16,17,18,19,20]);A=len(AI);TARGET=r.TARGETS[AI]+np.where(AI>=11,15,0)

def build(m):
 a=M.load(m);q=r.raw(m);t=np.ascontiguousarray(q['t']);b=np.ascontiguousarray(q['b']);ask=np.ascontiguousarray(q['a']);gap=np.r_[0,np.cumsum(np.diff(t)>2000,dtype='i4')];f=a['f'];n=len(f);rr=[];yy=[];kk=[];ll=[];checks=0
 for s in (0,1):
  side=np.full(n,s,'i1');anchor=np.full((n,2),-1,'i4');req=np.empty((n,2,21),'i4');timer=np.zeros(n,'i4');r.L.requests(P.ptr(q),len(q),P.ptr(f),P.ptr(side),P.ptr(timer),n,P.ptr(anchor),P.ptr(req));req=np.ascontiguousarray(req[:,0,AI]);rt=np.where(req<0,t[f,None]+(-req-1),t[np.maximum(req,0)]);start=np.where(req<0,np.searchsorted(t,rt,side='right'),req+1);assert np.all((rt>=t[f,None])&(rt-t[f,None]<=26500));vv=[];kv=[];lv=[]
  for lat in LAT:
   e=np.maximum(start,np.searchsorted(t,rt+lat));ee=np.minimum(e,len(t)-1);cov=(e<len(t))&(gap[ee]==gap[f,None]);late=cov&(t[ee]-t[f,None]>=30000);k=cov&~late;v=b[ee]-ask[f,None]-2 if s==0 else b[f,None]-ask[ee]-2;vv.append(v);kv.append(k);lv.append(late)
  y=np.stack(vv,2);k=np.stack(kv,2);l=np.stack(lv,2);assert np.array_equal(y[:,0],a['y'][:,s]) and np.array_equal(k[:,0],a['k'][:,s]);rng=np.random.default_rng(m+s+601)
  for j in rng.choice(n,24,replace=False):
   for h in [0,1,4,7,8,12,14]:
    rr0=req[j,h];reqt=t[f[j]]+(-rr0-1) if rr0<0 else t[rr0];first=np.searchsorted(t,reqt,side='right') if rr0<0 else rr0+1
    for li,lat in enumerate(LAT):
     ex=max(first,np.searchsorted(t,reqt+lat));cov=ex<len(t) and gap[ex]==gap[f[j]];ok=cov and t[ex]-t[f[j]]<30000;assert ok==k[j,h,li];
     if ok:assert y[j,h,li]==(b[ex]-ask[f[j]]-2 if s==0 else b[f[j]]-ask[ex]-2)
     checks+=1
  rr.append(req);yy.append(y);kk.append(k);ll.append(l)
 req=np.stack(rr,1);y=np.stack(yy,1);k=np.stack(kk,1);late=np.stack(ll,1);np.savez(T/f'menu{m}.npz',req=req,y=y,k=k,late=late)
 common=k.all((1,2,3))&a['rk'].all(1);n0=int(common.sum());rows=[]
 for j,lat in enumerate(LAT):
  x=y[common,:,:,j].reshape(n0,-1);v=x.max(1);u=a['ref'][common,j];besttimer=a['y'][common,:,j].max(1);row=dict(month=m,lat=lat,common=n0,strict_net=int(u.sum(dtype='i8')),timer_oracle_net=int(besttimer.sum(dtype='i8')),menu_oracle_net=int(v.sum(dtype='i8')),menu_oracle_loss=int(v[v<0].sum(dtype='i8')),menu_oracle_win=int(v[v>0].sum(dtype='i8')),menu_oracle_wins=int((v>0).sum()),menu_oracle_p5=int((v>=500).sum()));rows.append(row)
 # Hindsight choose contract maximizing worst cash across all delays, grade that single chosen contract at each delay.
 x=y[common].reshape(n0,-1,3);i=np.argmax(x.min(2),1);v=x[np.arange(n0),i];u=a['ref'][common];rows.append(dict(month=m,lat=-1,common=n0,strict_net=int(u.min(1).sum(dtype='i8')),timer_oracle_net=int(a['y'][common].min(2).max(1).sum(dtype='i8')),menu_oracle_net=int(v.min(1).sum(dtype='i8')),menu_oracle_loss=int(np.minimum(v.min(1),0).sum(dtype='i8')),menu_oracle_win=int(np.maximum(v.min(1),0).sum(dtype='i8')),menu_oracle_wins=int((v.min(1)>0).sum()),menu_oracle_p5=int((v.min(1)>=500).sum())))
 pd.DataFrame(rows).to_csv(D/f'oracle_{m}.csv',index=False);(D/f'menu_qa_{m}.json').write_text(json.dumps(dict(month=m,checks=checks,known_common=n0,contracts=A*2,late=int(late.sum()))));print('menu build',m,n,n0,rows[0]['menu_oracle_net'],flush=True)

def load(m):
 a=M.load(m)
 with np.load(T/f'menu{m}.npz') as z:a.update({key:z[key] for key in z.files if key!='late'})
 return a

def feat(a,s,teacher=False):
 x=M.feature(a,s,'full',teacher);side=(a['ss'] if teacher else a['s']);return np.ascontiguousarray(np.column_stack([x,side==s]),'f4')
def fit(hist):
 c={};ix=[]
 for j,a in enumerate(hist):
  tr,ca=M.split(a);valid=a['k'].all((1,2,3))&a['rk'].all(1);ii=np.flatnonzero(tr&valid);rng=np.random.default_rng(1007+j);ii=np.sort(rng.choice(ii,min(30000,len(ii)),replace=False));ix.append(ii)
 for s in (0,1):
  x=np.concatenate([feat(a,s)[i] for a,i in zip(hist,ix)]);y=np.concatenate([a['y'][i,s] for a,i in zip(hist,ix)])/100.;ref=np.concatenate([a['ref'][i] for a,i in zip(hist,ix)])/100.;d=y-ref[:,None,:];worst=d.min(2);rob=y.min(2);rr=ref.min(1)[:,None];v=np.stack([*np.moveaxis(d,2,0),worst,rob>0,(rr<=0)&(rob>0),(rr>0)&(rob<=0),(rr>=5)&(rob<5),(rr<5)&(rob>=5)],2);c[str(s)]=M.solve(x,v.reshape(len(x),-1).astype('f4'))
  tx=[];ty=[]
  for a in hist:
   _,ca=M.split(a);cut=np.min(a['ts'][ca]);i=np.flatnonzero(a['st']+32000<cut);x0=feat(a,s,True)[i];sv=a['sv'][i];ss=a['ss'][i];tx.append(x0[:,:-1]);ty.append(np.column_stack([ss==s,((sv[:,None]>=TARGET[None,:])&(ss[:,None]==s)).astype('f4')]))
  c['teacher'+str(s)]=M.solve(np.concatenate(tx),np.concatenate(ty).astype('f4'))
 return c

def predict(a,c):
 n=len(a['s']);p=np.stack([(feat(a,s)@c[str(s)]).reshape(n,A,9) for s in (0,1)],1);teacher=np.stack([feat(a,s)[:,:-1]@c['teacher'+str(s)] for s in (0,1)],1);pr=np.clip(teacher,0,1);cash=p[:,:,:,3];conv=np.clip(p[:,:,:,5],0,1);damage=np.clip(p[:,:,:,6],0,1);tail=np.clip(p[:,:,:,7],0,1);gain=np.clip(p[:,:,:,8],0,1);out={};scores={'cash':cash,'conversion':cash+.3*(conv-damage),'ledger':cash+.25*(pr[:,:,1:]-0.5)+.15*(pr[:,:,0:1]-.5),'preserve':cash+.25*(conv-damage)+.6*(gain-tail)+.2*(pr[:,:,1:]-.5)}
 for k,x in scores.items():
  flat=x.reshape(n,-1);choice=np.argmax(flat,1);out[k]=(choice,flat[np.arange(n),choice]);
 return out,p

def cal(a,pred,protect):
 _,cal=M.split(a);n=len(a['s']);i=np.arange(n);choice,score=pred;side=choice//A;act=choice%A;v=a['y'][i,side,act];known=a['k'][i,side,act].all(1)&a['rk'].all(1);ref=a['ref'];delta=v-ref;out=np.full((4,2),np.inf,'f4');rows=[]
 for g in range(4):
  for s in (0,1):
   mask=cal&known&(a['s']==s)&(a['g']==g);best=0;detail=None
   for th in [0,.025,.05,.1,.2,.35,.5,.75,1,1.5,2,3]:
    j=mask&(score>th);nn=int(j.sum());cash=delta[j].sum(0);tail=(v[j]>=500).sum(0)-(ref[j]>=500).sum(0)
    if nn>=20 and cash.min()>best and (not protect or (tail>=0).all()):out[g,s]=th;best=cash.min();detail=(nn,*cash.tolist(),*tail.tolist())
   rows.append(dict(group=g,side=s,cal_n=int(mask.sum()),threshold=float(out[g,s]),cal_worst=int(best),detail=str(detail)))
 return out,rows

def grade(m,a,policies):
 q=r.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];i=np.arange(len(a['s']));s=a['s'];rows=[];period=[];sides=[];out={};qa=[]
 for name,(side,req,nom) in policies.items():
  v,k,e,l=r.grade(q,gap,a['f'],side,req);ref=a['ref'];rk=a['rk'];both=k&rk;out[name+'_side']=side;out[name+'_request']=req;out[name+'_nomination']=nom
  for j,lat in enumerate(LAT):
   b=ref[:,j];vv=v[:,j];kk=k[:,j];pp=both[:,j];row=M.metrics(vv,kk,l[:,j]);row.update(month=m,model=name,lat=lat,flips=int((side!=s).sum()),changed=int(((req!=a['rq'])|(side!=s)).sum()),nominated=int((nom>=0).sum()),paired=int((vv[pp]-b[pp]).sum(dtype='i8')),new_known=int((kk&~rk[:,j]).sum()),lost_known=int((~kk&rk[:,j]).sum()),converted=int((pp&(b<=0)&(vv>0)).sum()),damaged=int((pp&(b>0)&(vv<=0)).sum()),tail_gain=int((pp&(b<500)&(vv>=500)).sum()),tail_loss=int((pp&(b>=500)&(vv<500)).sum()),latest=int((q['t'][e[:,j]]-q['t'][a['f']])[kk].max(initial=0)));rows.append(row)
   ts=pd.to_datetime(q['t'][e[:,j]],unit='ms');p=pd.DataFrame({'ts':ts[kk],'cash':vv[kk],'side':side[kk]});p['gain']=p.cash.clip(lower=0);p['loss']=p.cash.clip(upper=0);p['win']=(p.cash>0).astype('i4');p['loser']=(p.cash<0).astype('i4');p['p5']=(p.cash>=500).astype('i4');p['known']=1
   for grain,rule in [('month','M'),('week','W-SUN'),('day','D'),('hour','h')]:
    grp=p.ts.dt.to_period(rule).dt.start_time;g=p.groupby(grp)[['cash','gain','loss','win','loser','p5','known']].sum().reset_index();g['grain']=grain;g['model']=name;g['lat']=lat;g['month_batch']=m;period.append(g)
   for si in (0,1):
    jj=side==si;row2=M.metrics(vv[jj],kk[jj],l[jj,j]);row2.update(month=m,model=name,lat=lat,side=si);sides.append(row2)
  rng=np.random.default_rng(m+702);ii=rng.choice(len(s),48,replace=False);nomask=nom[ii]>=0;xx=ii[nomask];ifill=nom[xx];ss=ifill//A;ac=ifill%A;assert np.array_equal(v[xx],a['y'][xx,ss,ac]) and np.array_equal(k[xx],a['k'][xx,ss,ac]);xx=ii[~nomask];assert np.array_equal(v[xx],ref[xx]) and np.array_equal(k[xx],rk[xx]);qa.append(dict(month=m,model=name,checks=len(ii)*3,known=int(k.sum()),late=int(l.sum())))
 O=D/'menu';O.mkdir(exist_ok=True);pd.DataFrame(rows).to_csv(O/f'score_{m}.csv',index=False);pd.concat(period,ignore_index=True).to_csv(O/f'period_{m}.csv.gz',index=False,compression='gzip');pd.DataFrame(sides).to_csv(O/f'side_{m}.csv',index=False);pd.DataFrame(qa).to_csv(O/f'qa_{m}.csv',index=False);np.savez_compressed(O/f'decisions_{m}.npz',f=a['f'],**out)
 print('menu eval',m,[(x['model'],x['net']/100,x['paired']/100) for x in rows if x['lat']==0],flush=True)

def run(m):
 a=load(m);s=a['s'];i=np.arange(len(s));fallback=(s.copy(),a['rq'].copy(),np.full(len(s),-1,'i2'));pol={'strict':fallback};calrows=[];co={}
 for nh in [1,3]:
  if m>1:
   old=load(m-1);hist=[load(j) if j!=m-1 else old for j in range(max(1,m-nh),m)];c=fit(hist);prev,_=predict(old,c);now,_=predict(a,c)
   for k in now:
    tag=f'menu{nh}_{k}';tab,rr=cal(old,prev[k],k=='preserve');choice,score=now[k];keep=score>tab[a['g'],s];side=np.where(keep,choice//A,s).astype('i1');req=np.where(keep,a['req'][i,choice//A,choice%A],a['rq']).astype('i4');nom=np.where(keep,choice,-1).astype('i2');pol[tag]=(side,req,nom);co[tag+'_tab']=tab
    for row in rr:row.update(model=tag,month=m);calrows.append(row)
   for key,v in c.items():co[f'menu{nh}_'+key]=v
  else:
   for k in ['cash','conversion','ledger','preserve']:pol[f'menu{nh}_{k}']=fallback
 if co:np.savez_compressed(D/f'menu_fit_{m}.npz',**co);pd.DataFrame(calrows).to_csv(D/f'menu_cal_{m}.csv',index=False)
 grade(m,a,pol)
if __name__=='__main__':(build if sys.argv[1]=='build' else run)(int(sys.argv[2]))
