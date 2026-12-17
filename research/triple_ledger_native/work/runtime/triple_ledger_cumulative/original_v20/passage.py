from research import *
def main(m):
 r,p,q=load(m);n=len(r);reg=np.memmap(P/f'm{m}.reg','f4','r',shape=(n,84));x=np.memmap(T/f'pass{m}.bin','f4','r',shape=(n,104));j=np.flatnonzero((p>=0).any(1));Y=r['y'];V0=r['valid']>0;D0=r['f']-1;d=np.tile(D0,(3,1));el=np.zeros_like(d,'u1');el[0]=(q['t'][r['f']]-q['t'][D0]<=2000);y=np.tile(Y[None,:,:],(3,1,1));v=np.tile(V0[None,:],(3,1));rng=np.random.default_rng(20300+m);eligible=V0&(r['t']<q['t'][-1]-35000)&(el[0]>0);a=np.flatnonzero(eligible);b=j[eligible[j]];i=np.unique(np.r_[rng.choice(a,min(len(a),45000),False),rng.choice(b,min(len(b),30000),False)]);xx=np.column_stack([x[i],reg[i]]);np.savez(T/f'pass_train{m}.npz',x=xx,y=Y[i],p=p[i]);data=np.column_stack([x[j],reg[j]]);scores=np.zeros((len(j),3,2),'f4');direct=np.zeros((len(j),2,2),'f4');models={}
 if m>=2:
  hist=[dict(np.load(T/f'pass_train{k}.npz')) for k in range(max(1,m-2),m)];xx=np.concatenate([z['x'] for z in hist]);yy=np.concatenate([z['y'] for z in hist]);pp=np.concatenate([z['p'] for z in hist]);
  for col,cols in enumerate([np.arange(72),np.arange(72,188),np.arange(188)]):
   for s in range(2):
    model=fit(xx[:,cols],targets(yy,s),20300+m*10+col*2+s);g=pred(data[:,cols],model);scores[:,col,s]=g[:,0]+.15*g[:,1]+.25*g[:,2]+.2*g[:,4];models[f'score_{col}_{s}']=model
  for mode in range(2):
   for s in range(2):
    good=pp[:,mode]==1-s;own=yy[good,s];opp=yy[good,1-s];tar=np.column_stack([(own>0).astype('f4')-(opp>0),np.clip((own-opp)/100,-10,10)]).astype('f4');model=fit(xx[good],tar,20400+m*10+mode*2+s,650);g=pred(data,model);direct[:,mode,s]=g[:,0]+.3*g[:,1];models[f'direct_{mode}_{s}']=model
 if models:np.savez_compressed(O/f'pass_heads{m}.npz',**{f'{k}_{i}':a for k,val in models.items() for i,a in enumerate(val)})
 prev=dict(np.load(T/f'pass_pred{m-1}.npz')) if m>1 else None;rows=[];cal=[];save={'f':r['f'],'d':d};z=np.load(O/f'decisions{m}.npz')
 for mode in range(2):
  par=p[:,mode];pj=par[j];variants={'parent':route(q,d,el,offer(par))};
  for col,name in enumerate(['R133_passage','R133_indicator','R133_cooperative']):
   th=correction(prev['p'][:,mode],prev['y'],prev['v'],prev['score'][:,col]) if m>=3 else [np.inf]*2;c=par.copy();c[j]=correct(pj,scores[:,col],th);variants[name]=route(q,d,el,offer(c));cal.append(dict(month=m,schedule=mode,model=name,buy=th[0],sell=th[1]))
  c=par.copy();c[j]=np.where(pj>=0,scores[:,2].argmax(1),-1) if m>=2 else pj;variants['R133_unrestricted']=route(q,d,el,offer(c));th=[];c=par.copy()
  for s in range(2):
   t=np.inf;best=(0,0)
   if m>=3:
    ip=(prev['p'][:,mode]==1-s)&prev['v'];g=prev['direct'][ip,mode,s];yy=prev['y'][ip];ww=(yy[:,s]>0).astype('i4')-(yy[:,1-s]>0);cash=yy[:,s].astype('i8')-yy[:,1-s]
    for h in np.unique(np.quantile(g,[0,.25,.5,.7,.85,.95,.98,.995,.999])):
     hit=g>max(0,h);w=int(ww[hit].sum());co=int(cash[hit].sum());
     if hit.sum()>=20 and w>=0 and co>=0 and (w,co)>best:best=(w,co);t=max(0,h)
   th.append(t);c[j[(pj==1-s)&(direct[:,mode,s]>t)]]=s
  variants['R135_direct']=route(q,d,el,offer(c));cal.append(dict(month=m,schedule=mode,model='R135_direct',buy=th[0],sell=th[1]));r131=par.copy();key=f'{mode}_R131_joint';r131[z[key+'_i']]=z[key+'_s'];r133=variants['R133_cooperative'][0];c135=variants['R135_direct'][0];assert np.array_equal(r131>=0,par>=0)
  # Cross-mechanism union and agreement; no current-month performance used to assign authority.
  new=par.copy();flip=(r131!=par)|(r133!=par)|(c135!=par);new[flip]=1-par[flip];variants['R136_union']=route(q,d,el,offer(new));new=par.copy();flip=((r131!=par).astype('i4')+(r133!=par)+(c135!=par))>=2;new[flip]=1-par[flip];variants['R136_agreement']=route(q,d,el,offer(new));
  for name,(o,st) in variants.items():
   rows.append(metrics(r,par,q,d,y,v,o,st,mode,name,m));key=f'{mode}_{name}';i=np.flatnonzero(o>=0).astype('i4');save[key+'_i']=i;save[key+'_s']=o[i];save[key+'_k']=st[i]
 np.savez(T/f'pass_pred{m}.npz',p=p[j],y=Y[j],v=V0[j],score=scores,direct=direct);pd.DataFrame(rows).to_csv(O/f'pass_monthly_{m}.csv',index=False);pd.DataFrame(cal).to_csv(O/f'pass_calibration_{m}.csv',index=False);np.savez_compressed(O/f'pass_decisions{m}.npz',**save);(O/f'pass_done{m}').write_text('complete\n');print('passage complete',m,n,len(rows),flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
