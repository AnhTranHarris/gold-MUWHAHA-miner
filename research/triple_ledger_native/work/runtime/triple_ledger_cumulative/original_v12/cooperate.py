"""Hierarchical context reliability and agreement-pattern correction on exact matched entries.
R67: shrink empirical rescue/cash effects by formation and parent side; R68: separate side-specific
nonlinear agreement-pattern regression. All decisions, training and calibration are chronological.
"""
from research import *

def load_decisions(m,mode,n,e):
 cols=[];names=[]
 for fn in [f'decisions_{mode}_{m}.npz',f'path_decisions_{mode}_{m}.npz']:
  with np.load(O/fn,allow_pickle=False) as z:
   for k in z.files:
    if not k.endswith('_native_chosen') or k.startswith('parent_') or k.startswith('raw_independent_'):continue
    name=k[:-14];names.append(name);cols.append(np.r_[decode(z,name+'_native',n),decode(z,name+'_event',e)])
 return np.stack(cols,axis=1),names

def ctx_features(x,g,dt):
 # Fixed source clock bands; not timezone-converted trading sessions. Prior-only activity boundaries.
 return (dt//21600000%4).astype('i4'),x[:,50]

def aggregate_hist(hist):return [np.concatenate([h[k] for h in hist[-3:]]) for k in range(8)]

def hierarchical(hist,g,side,ss,vol,flip):
 Y,V,G,S,SS,VOL,FL,_=aggregate_hist(hist);eligible=V>0;win=(Y[np.arange(len(Y)),1-S]>0).astype('f4')-(Y[np.arange(len(Y)),S]>0);cash=(Y[np.arange(len(Y)),1-S].astype('f4')-Y[np.arange(len(Y)),S]);cuts=np.quantile(VOL,[1/3,2/3]);b=np.searchsorted(cuts,VOL);now=np.searchsorted(cuts,vol);out=np.zeros(len(side),bool);records=[]
 for k in range(4):
  for s in (0,1):
   p=eligible&(G==k)&(S==s);N=FL[p].sum(0);W=(FL[p]*win[p,None]).sum(0);C=(FL[p]*cash[p,None]).sum(0);pw=W/(N+150);pc=C/(N+150)
   for j in range(4):
    for a in range(3):
     q=p&(SS==j)&(b==a);n=FL[q].sum(0);w=(FL[q]*win[q,None]).sum(0);c=(FL[q]*cash[q,None]).sum(0);wr=(w+150*pw)/(n+150);cr=(c+150*pc)/(n+150);score=wr+.003*cr;ok=(n>=40)&(wr>0)&(cr>0);h=int(np.argmax(np.where(ok,score,-np.inf)));i=(g==k)&(side==s)&(ss==j)&(now==a)
     if ok[h]:out[i]=flip[i,h];records.append((k,s,j,a,h,int(n[h]),float(wr[h]),float(cr[h])))
 return out,records

def basis_meta(g,ss,vol,flip):
 n=len(g);k=flip.shape[1];x=flip.astype('f4');pairs=np.column_stack([x[:,i]*x[:,j] for i in range(k) for j in range(i+1,k)]);return np.column_stack([np.ones(n,'f4'),x,pairs,x.mean(1),np.eye(4,dtype='f4')[g],np.eye(4,dtype='f4')[ss],np.tanh(vol),x*np.tanh(vol[:,None])]).astype('f4')

def main():
 hist=[[],[]];prev=[None,None];rows=[];pairs=[];cal=[];experts=[]
 with zipfile.ZipFile(A) as arc:
  for m in range(1,10):
   n,y,v,g,dt,t,f,parents,dc,x=load(m,arc);del dc;ss,vol=ctx_features(x,g,dt);end=max(dt)
   for mode,base in enumerate(parents):
    adv,names=load_decisions(m,mode,n,len(y)-n);i=np.flatnonzero(base>=0);s=base[i];fl=adv[i]!=s[:,None];assert np.all(adv[i]>=0);Y=y[i];V=v[i];G=g[i];SS=ss[i];VOL=vol[i];Z=basis_meta(G,SS,VOL,fl);o1=s.copy();o2=s.copy();r=[]
    if hist[mode]:
     k,r=hierarchical(hist[mode],G,s,SS,VOL,fl);o1[k]=1-s[k]
     H=aggregate_hist(hist[mode]);Y0,V0,G0,S0,SS0,VOL0,FL0,Z0=H;out=np.zeros((len(i),2),'f4');weights=[]
     for a in (0,1):
      k=(S0==a)&(V0>0);t0=Y0[k,a];t1=Y0[k,1-a];target=np.column_stack([(t1>0).astype('f4')-(t0>0),np.tanh((t1.astype('f4')-t0)/100.)]);w=fit(Z0[k],target,reg=220.);weights.append(w);j=s==a;out[j]=Z[j]@w
     pred=(.7*out[:,0]+.3*out[:,1]).astype('f4');np.savez_compressed(O/f'meta_{mode}_{m}.npz',weights=np.stack(weights))
     if prev[mode] is not None:
      py,pv,pg,ps,pp=prev[mode]
      for k in range(4):
       for a in (0,1):
        j=(pg==k)&(ps==a)&(pv>0);p=pp[j];u=py[j,a];b=py[j,1-a];dw=(b>0).astype(int)-(u>0);dcash=b-u;best=(0,0);th=np.inf
        if len(p)>=100:
         for th0 in np.unique(np.r_[0,np.quantile(p,[.5,.7,.85,.95,.99])]):
          z=p>max(0,th0);wn=int(dw[z].sum());ca=int(dcash[z].sum(dtype='i8'))
          if z.sum()>=25 and wn>=0 and ca>=0 and (wn,ca)>best:best=(wn,ca);th=max(0,th0)
        idx=(G==k)&(s==a)&(pred>th)&fl.any(1);o2[idx]=1-a;cal.append(dict(month=m,schedule=mode,model='R68_agreement',formation=k,side=a,threshold=th,prior_win=best[0],prior_cash=best[1]))
     j=t[i]+32000<end;prev[mode]=(Y[j],V[j],G[j],s[j],pred[j])
    for k,a,b,c,h,n0,w,d in r:experts.append(dict(month=m,schedule=mode,formation=k,side=a,band=b,activity=c,expert=names[h],support=n0,win_effect=w,cash_effect=d))
    out={};
    for name,selected in [('parent',s),('R67_hierarchical',o1),('R68_agreement',o2)]:
     o=base.copy();o[i]=selected;d=stats(y,v,o);d.update(month=m,schedule=mode,model=name);rows.append(d);pack(o,n,name,out);k=V>0;u=Y[np.arange(len(i)),s][k];b=Y[np.arange(len(i)),selected][k];pairs.append(dict(month=m,schedule=mode,model=name,switched=int((s[k]!=selected[k]).sum()),rescued=int(((u<=0)&(b>0)).sum()),damaged=int(((u>0)&(b<=0)).sum()),delta_cents=int((b-u).sum(dtype='i8'))))
    np.savez_compressed(O/f'coop_decisions_{mode}_{m}.npz',native_n=n,event_n=len(y)-n,**out)
    k=t[i]+32000<end;hist[mode].append((Y[k],V[k],G[k],s[k],SS[k],VOL[k],fl[k],Z[k]));hist[mode]=hist[mode][-3:]
   print('coop month',m,flush=True)
   for name,a in [('coop_monthly',rows),('coop_paired',pairs),('coop_calibration',cal),('coop_experts',experts)]:pd.DataFrame(a).to_csv(O/f'{name}.csv',index=False)
 x=pd.DataFrame(rows);assert len(x)==54;b=x.groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();b['accuracy']=b.wins/b.trades;b['known_accuracy']=b.wins/b.strict;b['exclusive_accuracy']=b.exclusive_correct/b.exclusive;b.to_csv(O/'coop_all.csv',index=False)
if __name__=='__main__':main()
