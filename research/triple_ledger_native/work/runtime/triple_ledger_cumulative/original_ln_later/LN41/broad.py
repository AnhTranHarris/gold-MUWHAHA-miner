from develop import *
B=np.dtype([('ord','<i8'),('t','<i8'),('x','<f4',(124,))])
def prepare_broad():
 rows=[]
 for m in range(1,10):
  q=np.memmap(U/f'month{m:02}.bin',Q,'r');x=np.memmap(W/f'broad{m:02}.bin',B,'r');n=len(x)-(int(x[-1]['ord']+1>=len(q)));x=x[:n];k=np.empty(2*n,K);k['ord']=np.repeat(x['ord']+1,2);k['side']=np.tile([1,-1],n);k.tofile(W/'broad_key.bin');subprocess.run(['/tmp/ln40/grade',str(U/f'month{m:02}.bin'),str(W/'broad_key.bin'),str(W/f'broad_y{m:02}.bin')],check=True);np.save(W/f'broad_meta{m:02}.npy',np.c_[x['ord'],x['t'],q['t'][x['ord']+1],np.zeros((n,3),'i8')]);print('broad',m,n,flush=True)
def readb(m):
 a=np.load(W/f'broad_meta{m:02}.npy');x=np.memmap(W/f'broad{m:02}.bin',B,'r')[:len(a)]['x'];y=np.memmap(W/f'broad_y{m:02}.bin',Y,'r',shape=(len(a),2));return a,x,y
def forensics():
 rr=[]
 for m in range(1,10):
  a,x,y=readb(m);good,fit,cal,diag=blocks(a,y)
  # Compare scale and spread: conditional opportunity quality by observed volatility, not a hindsight direction selector.
  for bn,b in [('fit',fit),('cal',cal),('diag',diag)]:
   for spread,sp in [('narrow',x[:,27]<=.16),('medium',(x[:,27]>.16)&(x[:,27]<=.25)),('wide',x[:,27]>.25)]:
    for regime,reg in [('quiet',x[:,28]<=.06),('active',x[:,28]>.06)]:
     i=np.flatnonzero(b&sp&reg);v=y[i];z=reward(v);rr.append(dict(month=m,block=bn,spread=spread,regime=regime,n=len(i),first50=int((v['first'][:,:,1]==1).sum()),first100=int((v['first'][:,:,2]==1).sum()),sumreward=float(z.sum()),mean_best=float(v['mfe'].mean()/100) if len(i) else 0,mean_adverse=float(v['mae'].mean()/100) if len(i) else 0))
 df=pd.DataFrame(rr);df.to_csv(R/'broad_forensic.csv',index=False);g=df.groupby(['block','spread','regime']).sum(numeric_only=True);g['first50']=g.first50/(2*g.n);g['reward']=g.sumreward/(2*g.n);print(g[['n','first50','reward']].to_string(),flush=True)
def fitb():
 xx=[];yy=[]
 for m in range(1,10):
  a,x,y=readb(m);good,tr,ca,di=blocks(a,y);i=np.flatnonzero(tr);xx.append(x[i]);yy.append(reward(y[i]))
 x=np.concatenate(xx);y=np.concatenate(yy);print('broad fit',len(x),flush=True)
 cfg=dict(objective='regression',learning_rate=.07,num_leaves=19,max_bin=63,min_data_in_leaf=450,lambda_l2=20,verbosity=-1,num_threads=4,seed=4102,force_col_wise=True)
 for name,t,nt in [('broad_d',(y[:,0]-y[:,1])/2,48),('broad_c',y.mean(1),32)]:
  b=lgb.train(cfg,lgb.Dataset(x,label=np.clip(t,-4,4)),num_boost_round=nt);b.save_model(str(R/f'{name}.txt'));print('FIT',name,flush=True)
 (R/'broad_fit.json').write_text(json.dumps({'sampled_fit_rows':len(x),'trees':80,'sampling':'every twelfth exact ordinal native decision observation, resets monthly'},indent=2))
if __name__=='__main__':{'prepare':prepare_broad,'forensics':forensics,'fit':fitb}[sys.argv[1]]()
