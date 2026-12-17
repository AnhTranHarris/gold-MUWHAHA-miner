from research import *
ML=C.CDLL(str(D/'micro.so'));ML.micro.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p]
MF=36;K=6
P={'delay':list(range(4)),'bounded':list(range(4,6)),'cooperative':list(range(6))}
def collect(q,f,s,r):
 x=np.zeros((len(f),MF),'f4');rr=np.full((len(f),K),-1,'i4');st=np.full(len(f),-1,'i1');ML.micro(ptr(q),len(q),ptr(f),ptr(s),ptr(r),len(f),ptr(x),ptr(rr),ptr(st));return x,rr,st
def model(q,f,s,r,x,rr,st,split):
 g=gaps(q);v,known,_=grade(q,g,f,s,r);co=np.zeros((6,K,MF));en=np.zeros((6,K),bool);count=0
 for a in range(K):
  vv,kk,_=grade(q,g,f,s,rr[:,a]);
  for k in range(6):
   ix=np.flatnonzero(known&kk&(st==k%3)&(s==k//3)&(q['t'][f]<split-30000))[::2];N=len(ix);count+=N
   if N<100:continue
   z=x[ix].astype('f8');y=np.clip(vv[ix]-v[ix],-100,100);reg=np.eye(MF)*max(5,N*.001);reg[0,0]=.01;co[k,a]=np.linalg.solve(z.T@z+reg,z.T@y);en[k,a]=True
 return co,en,count
def predict(x,s,st,co,en,acts):
 score=np.full(len(s),-np.inf);aa=np.full(len(s),-1,'i1')
 for k in range(6):
  ix=np.flatnonzero((s==k//3)&(st==k%3));a=np.array([j for j in acts if en[k,j]],'i4');
  if not len(ix) or not len(a):continue
  p=x[ix]@co[k,a].T;j=p.argmax(1);score[ix]=p[np.arange(len(ix)),j];aa[ix]=a[j]
 return score,aa
def select(r,rr,score,aa,t):
 mask=score>t;return np.where(mask,rr[np.arange(len(r)),np.maximum(aa,0)],r).astype('i4'),mask

def run(m):
 co=np.zeros((6,K,MF));en=np.zeros((6,K),bool);th={p:np.inf for p in P};cal=[];count=0
 if m>1:
  q,f,s,r=read(m-1,CONFIGS[0]);x,rr,st=collect(q,f,s,r);days=q['t'][f]//86400000;ds=np.unique(days);split=int(ds[max(1,int(len(ds)*.65))]*86400000);co,en,count=model(q,f,s,r,x,rr,st,split);g=gaps(q);v,bk,_=grade(q,g,f,s,r);val=q['t'][f]>=split;ud=np.unique(days[val]);
  for p,acts in P.items():
   score,aa=predict(x,s,st,co,en,acts);best=0
   for t in [0,1,2,5,10,20]:
    rq,mask=select(r,rr,score,aa,t);vv,kk,_=grade(q,g,f,s,rq);mask &= val;c=mask&bk&kk;d=vv[c]-v[c];daily=np.array([d[days[c]==i].sum() for i in ud]);lcb=daily.mean()-daily.std(ddof=1)/np.sqrt(len(daily));added=int((mask&bk&~kk).sum());delta=int(d.sum());cal.append(dict(month=m,policy=p,threshold=t,n=int(c.sum()),delta=delta,lcb=lcb,added=added));
    if c.sum()>=40 and added==0 and lcb>0 and delta>best:best=delta;th[p]=t
 rows=[];fr=[];save={};qa=[]
 for config in CONFIGS:
  q,f,s,r=read(m,config);g=gaps(q);v,bk,e=grade(q,g,f,s,r);x,rr,st=collect(q,f,s,r);cut=int(f[len(f)//2]);nn=np.searchsorted(f,cut);xp,rp,sp=collect(q[:cut],f[:nn],s[:nn],r[:nn]);mask=sp>=0;assert np.array_equal(st[:nn][mask],sp[mask]) and np.array_equal(x[:nn][mask],xp[mask]);assert np.array_equal(sp>=0,(st[:nn]>=0)&(f[:nn]+r[:nn]<cut));valid=rp>0;assert np.array_equal(rp[valid],rr[:nn][valid]);qa.append(dict(month=m,config=config,prefix_features=int(mask.sum()*MF),prefix_actions=int(valid.sum())))
  for p in ['reference',*P,'fixed_250','fixed_bounded500']:
   if p=='reference':rq=r.astype('i4');change=np.zeros(len(r),bool)
   elif p.startswith('fixed'):a=1 if p=='fixed_250' else 4;change=st>=0;rq=np.where(change,rr[:,a],r).astype('i4')
   else:score,aa=predict(x,s,st,co,en,P[p]);rq,change=select(r,rr,score,aa,th[p]);
   vv,kk,ee=grade(q,g,f,s,rq);c=kk&bk;save[config.replace(' ','_')+'__'+p]=rq;vs,ks,_=grade(q,g,f,s,rq,None,250);bs,bks,_=grade(q,g,f,s,r,None,250);cs=ks&bks
   for sd in [-1,0,1]:
    mask=np.ones(len(f),bool) if sd<0 else s==sd;z=mask&kk;cc=mask&c;ss=mask&ks;sc=mask&cs
    rows.append(dict(month=m,config=config,policy=p,side=sd,n=int(mask.sum()),known=int(z.sum()),wins=int((z&(vv>0)).sum()),net_cents=int(vv[z].sum()),loss2=int((z&(vv<=-200)).sum()),loss5=int((z&(vv<=-500)).sum()),changed=int((change&mask).sum()),common=int(cc.sum()),delta_cents=int((vv[cc]-v[cc]).sum()),unresolved_added=int((mask&bk&~kk).sum()),stress250_known=int(ss.sum()),stress250_net=int(vs[ss].sum()),stress250_common_delta=int((vs[sc]-bs[sc]).sum())))
  # exact midpoint/spread/fee decomposition of reference; cents doubled to preserve half-cent arithmetic
  ent=q['a'][f]-q['b'][f];ex=q['a'][e]-q['b'][e];mid=((q['a'][e].astype('i8')+q['b'][e])-(q['a'][f].astype('i8')+q['b'][f]))*np.where(s==0,1,-1);assert np.array_equal(2*v[bk],mid[bk]-ent[bk]-ex[bk]-4)
  for sd in [-1,0,1]:
   mask=bk if sd<0 else bk&(s==sd);fr.append(dict(month=m,config=config,side=sd,known=int(mask.sum()),mid_cents_x2=int(mid[mask].sum()),entry_spread_cents_x2=int(ent[mask].sum()),exit_spread_cents_x2=int(ex[mask].sum()),fee_cents_x2=int(mask.sum()*4),net_cents=int(v[mask].sum()),mid_wins=int((mask&(mid>0)).sum())))
 np.savez_compressed(D/f'micro_decisions_{m}.npz',**save);np.savez_compressed(D/f'micro_model_{m}.npz',co=co,enabled=en,threshold=np.array(list(th.values())));pd.DataFrame(rows).to_csv(D/f'micro_month_{m}.csv',index=False);pd.DataFrame(fr).to_csv(D/f'friction_{m}.csv',index=False);pd.DataFrame(qa).to_csv(D/f'micro_qa_{m}.csv',index=False);pd.DataFrame(cal,columns=['month','policy','threshold','n','delta','lcb','added']).to_csv(D/f'micro_cal_{m}.csv',index=False);names=[f'{k}_{m}.{ext}' for k,ext in [('micro_decisions','npz'),('micro_model','npz'),('micro_month','csv'),('friction','csv'),('micro_qa','csv'),('micro_cal','csv')]];(D/f'micro_completed_{m}.json').write_text(json.dumps(dict(fit_action_rows=count,sha256={k:hashlib.file_digest(open(D/k,'rb'),'sha256').hexdigest() for k in names}),indent=2));print('micro',m,'fit',count,th,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
