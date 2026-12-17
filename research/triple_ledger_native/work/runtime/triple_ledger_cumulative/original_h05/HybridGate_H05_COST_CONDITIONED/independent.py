import pathlib,sys,ctypes as C,hashlib,json
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'HybridGate_H04_EXECUTABLE_ECONOMICS'));import research as old
P=C.c_void_p;ptr=lambda a:a.ctypes.data;lib=C.CDLL(str(D/'engine.so'));lib.portfolio.argtypes=[P,C.c_int,P,P,P,C.c_int,P,P,P];lib.route_multi.argtypes=[P,C.c_int,P,P,P,C.c_int,P,P,C.c_int,P]
NA=-1000000000
fixed=['cost_target1','cost_target3','cost_trail1','cost_trail2','adaptive_trail','guarded_trail']
learned=['reference','entry_policy_portfolio','event0','event1','event2','abstention','portfolio_abstention']
def grade(q,f,s,r,lat=0):
 # independent gap index lookup instead of inherited cumulative coverage array
 t=q['t'];g=np.flatnonzero(np.diff(t)>2000)+1;g=np.r_[g,len(q)];stop=g[np.searchsorted(g,f,side='right')];j=f+r.astype('i8');a=np.clip(j,0,len(q)-1);e=j+1
 if lat:e=np.maximum(e,np.searchsorted(t,t[a]+lat,side='left'))
 ee=np.clip(e,0,len(q)-1);ok=(r>0)&(e<stop)&(e<len(q))&(t[ee]-t[f]<=30000);v=np.where(s==0,q['b'][ee]-q['a'][f]-2,q['b'][f]-q['a'][ee]-2).astype('i8');return v,ok

def run(m):
 for n,h in json.loads((D/f'completed_{m}.json').read_text()).items():assert hashlib.file_digest(open(D/n,'rb'),'sha256').hexdigest()==h,n
 z=np.load(D/f'decisions_{m}.npz');models=np.load(D/f'model_{m}.npz');table=pd.read_csv(D/f'month_{m}.csv');rows=[];prefix=0;checks=0
 for c in old.CONFIGS:
  q,f,s,r=old.read(m,c);key=c.replace(' ','_');n=len(f);x=np.zeros((n,32),'f4');req=np.full((n,7),-1,'i2');o=np.full(n,NA,'i4');lib.portfolio(ptr(q),len(q),ptr(f),ptr(s),ptr(r),n,ptr(x),ptr(req),ptr(o));base,bk=grade(q,f,s,r);bs,bks=grade(q,f,s,r,250);assert np.array_equal(z[key+'__reference'],r)
  # Independent two-sided observed decision-prefix equality for sample, and exact replay of stored learned offsets.
  ix=np.arange(0,n,31);ff=f[ix].copy();ss=s[ix].copy();rr=r[ix].copy();cut=int(ff[len(ff)//2]);nc=np.searchsorted(ff,cut);co=models[key+'__event'];th=np.repeat(models[key+'__threshold'][2:,None],6,axis=1)[None,:,:];a=np.empty((len(ix),3),'i2');b=np.empty((nc,3),'i2');lib.route_multi(ptr(q),len(q),ptr(ff),ptr(ss),ptr(rr),len(ix),ptr(co),ptr(th),1,ptr(a));lib.route_multi(ptr(q[:cut]),cut,ptr(ff[:nc]),ptr(ss[:nc]),ptr(rr[:nc]),nc,ptr(co),ptr(th),1,ptr(b));pa=(a[:nc]>0)&(ff[:nc,None]+a[:nc]<cut);pb=(b>0)&(ff[:nc,None]+b<cut);assert np.array_equal(pa,pb);assert np.array_equal(a[:nc][pa],b[pb]);prefix+=int(pa.size)
  for k in range(3):assert np.array_equal(a[:,k],z[key+'__event'+str(k)][ix]);checks+=len(ix)
  for name in learned+fixed:
   if name in learned:rq=z[key+'__'+name];use=np.unpackbits(z[key+'__'+name+'__keep'],count=n).astype(bool)
   else:rq=req[:,fixed.index(name)+1];use=np.ones(n,bool)
   v,k=grade(q,f,s,rq);vs,ks=grade(q,f,s,rq,250);k&=use;ks&=use
   for side in [-1,0,1]:
    mask=np.ones(n,bool) if side<0 else s==side;kk=mask&k;cc=kk&bk;sk=mask&~use;ok=sk&(o!=NA);st=mask&ks;stc=st&bks
    vals=dict(entries=int(mask.sum()),executed=int((mask&use).sum()),known=int(kk.sum()),wins=int((kk&(v>0)).sum()),net=int(v[kk].sum()),loss2=int((kk&(v<=-200)).sum()),loss5=int((kk&(v<=-500)).sum()),common=int(cc.sum()),delta=int((v[cc]-base[cc]).sum()),added_unknown=int((mask&use&bk&~k).sum()),skipped_known=int((sk&bk).sum()),skipped_unknown=int((sk&~bk).sum()),skipped_net=int(base[sk&bk].sum()),skipped_oracle=int(o[ok].sum()),skipped_oracle_wins=int((ok&(o>0)).sum()),stress_known=int(st.sum()),stress_net=int(vs[st].sum()),stress_delta=int((vs[stc]-bs[stc]).sum()),changed=int((mask&use&(rq!=r)).sum()))
    row=table[(table.config==c)&(table.policy==name)&(table.side==side)].iloc[0];assert all(row[k]==v for k,v in vals.items()),(m,c,name,side,[(k,row[k],v) for k,v in vals.items() if row[k]!=v]);rows.append(dict(month=m,config=c,policy=name,side=side,metrics=len(vals)))
 pd.DataFrame(rows).to_csv(D/f'verify_{m}.csv',index=False);(D/f'verify_extra_{m}.json').write_text(json.dumps(dict(sample_replays=checks,prefix_comparisons=prefix)));print(m,len(rows),checks,prefix,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
