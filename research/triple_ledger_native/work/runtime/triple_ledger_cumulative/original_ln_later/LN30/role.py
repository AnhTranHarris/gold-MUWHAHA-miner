"""Role-conditioned competing hazards, with minute phase as CONTEXT only.
No absolute dates/price levels, parent proposals, future targets or fixed phase quota in inference.
"""
from research import *
import zipfile

def extra(x,t):
    phase=(t%60000)/60000.;hour=(t%DAY)/DAY
    # Phase is not a trigger; independent 500/1000ms observation clocks continue throughout the minute.
    context=np.column_stack([np.sin(2*np.pi*phase),np.cos(2*np.pi*phase),np.sin(2*np.pi*hour),np.cos(2*np.pi*hour)])
    # Cross-scale normalized contrasts: short/long impulse and directional pressure, rolling range position.
    r=x[:,12::13];e=x[:,13::13];g=x[:,16::13];d=[]
    for a,b in [(0,3),(1,5),(3,6),(5,7),(6,9),(7,10)]:d.extend([r[:,a]-r[:,b],e[:,a]-e[:,b],g[:,a]-g[:,b]])
    return np.ascontiguousarray(np.column_stack([x,context,*d]),dtype='f4')
def roles(m):
    p=next(P.parent.glob('R9_JAN_*OUTCOME*20261122.zip' if m==1 else 'R9_FEB_SEP_*OUTCOME*20261122.zip'))
    with zipfile.ZipFile(p) as z:
        n=next(n for n in z.namelist() if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'2026-{m:02}/' in n));d=pd.read_csv(z.open(n),usecols=['original_row','entry_time_msc','entry_quote_ordinal','leg']).sort_values(['entry_time_msc','entry_quote_ordinal','original_row'])
    assert np.array_equal(ref(m)[:,0],d.original_row);return d.leg.to_numpy('i4')
def fitrole():
    xs=[];ys=[];ws=[];st=[]
    for m in M:
        z=np.load(W/f'train{m:02}.npz');x=np.fromfile(W/f'train{m:02}.bin','f4').reshape(-1,F);a=ref(m);leg=roles(m);k,dist=near(z['f'],a);hit=z['hit'];side=a[k,4];y=np.where(hit,np.where(leg[k]==1,0,2)+np.where(side>0,1,2),0).astype('i1');w=z['w']*np.where(hit,z['mass'],1);xs.append(extra(x,z['t']));ys.append(y);ws.append(w);st.append([m,len(y),int(hit.sum())])
    x=np.concatenate(xs);del xs;y=np.concatenate(ys);w=np.concatenate(ws);p=dict(objective='multiclass',num_class=5,learning_rate=.10,num_leaves=63,max_depth=9,min_data_in_leaf=45,max_bin=63,num_threads=4,verbosity=-1,seed=3002,lambda_l2=4,feature_fraction=.9,deterministic=True,force_col_wise=True)
    t0=time.monotonic();model=lgb.train(p,lgb.Dataset(x,label=y,weight=w),num_boost_round=60);model.save_model(str(R/'role.lgb'));print('role fit',len(y),x.shape[1],model.num_trees(),time.monotonic()-t0,flush=True)
    (R/'role_fit.json').write_text(json.dumps(dict(rows=len(y),features=x.shape[1],trees=model.num_trees(),stats=st),indent=2))
def scoreall(m,h):
    i,t,f=candidates(m,h);ids=W/f'fullids{m:02}.bin';i.tofile(ids)
    names=['unique','mass','direction','role'];models={n:lgb.Booster(model_file=str(R/(n+'.lgb'))) for n in names};out={n:np.empty((len(i),2),'f4') for n in 'abc'};t0=time.monotonic();log=open(W/f'scan_all_{h}_{m:02}.log','w');p=subprocess.Popen([str(W/'fast'),str(Q/f'month{m:02}.bin'),str(ids)],stdout=subprocess.PIPE,stderr=log)
    for lo in range(0,len(i),60000):
        hi=min(lo+60000,len(i));buf=p.stdout.read((hi-lo)*F*4);assert len(buf)==(hi-lo)*F*4;x=np.frombuffer(buf,dtype='f4').reshape(-1,F)
        out['a'][lo:hi]=models['unique'].predict(x,num_threads=3)[:,1:3]
        e=models['mass'].predict(x,num_threads=3);d=models['direction'].predict(x,num_threads=3);out['b'][lo:hi]=np.column_stack([e*d,e*(1-d)])
        r=models['role'].predict(extra(x,t[lo:hi]),num_threads=3);out['c'][lo:hi]=np.column_stack([r[:,1]+r[:,3],r[:,2]+r[:,4]])
    assert p.wait()==0;log.close();ids.unlink()
    for k,v in out.items():np.savez(W/f'score_{k}_{h}_{m:02}.npz',t=t,f=f,p=v)
    print('score three mechanisms',h,m,len(i),round(time.monotonic()-t0,2),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='fit':fitrole()
    elif sys.argv[1]=='score':scoreall(int(sys.argv[2]),int(sys.argv[3]))
