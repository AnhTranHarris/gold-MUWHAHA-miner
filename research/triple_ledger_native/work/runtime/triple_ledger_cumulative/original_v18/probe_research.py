from cohort_research import contexts
from research import *
L=C.CDLL(str(T/'probe.so'));L.probes.argtypes=[C.c_int]+[C.c_void_p]*6;L.probes.restype=None

def run(dt,t,y,k):
 out=np.empty((len(dt),6),'f4');receipt=np.empty(2,'i8');L.probes(len(dt),*[a.ctypes.data for a in (dt,t,y,k,out,receipt)]);return out,receipt

def main():
 mats=[];cuts=[0];rr=[];parents=[]
 for m in range(1,10):
  r,p=load(m);rr.append(r);parents.append(p);i=np.arange(len(r));mats.append([r['dt'],r['t'],np.column_stack([r['valid'],r['y']]).astype('i4'),contexts(r,m,i)]);cuts.append(cuts[-1]+len(i))
 dt,t,y,k=[np.ascontiguousarray(np.concatenate([a[j] for a in mats])) for j in range(4)];assert np.all(np.diff(dt)>=0);del mats;z,rc=run(dt,t,y,k);c=200000;zz,_=run(dt[:c],t[:c],y[:c],k[:c]);assert np.array_equal(zz,z[:c]);yy=y[:c+1000].copy();yy[c:]=0;zz,_=run(dt[:c+1000],t[:c+1000],yy,k[:c+1000]);assert np.array_equal(zz[:c],z[:c]);print('probe receipt',rc.tolist(),'prefix exact',c,flush=True)
 pd.DataFrame([dict(candidates=len(dt),matured=int(rc[0]),strict_eligible=int(rc[1]),prefix_rows=c,mutation_rows=c)]).to_csv(O/'probe_receipt.csv',index=False)
 rows=[];calrows=[];names=['R119_fast','R119_slow','R119_multiscale','R119_transition','R119_coop']
 for m in range(1,10):
  r=rr[m-1];p=parents[m-1];sc=z[cuts[m-1]:cuts[m]];neural=np.load(T/f'score{m}.npy',mmap_mode='r')[:,4] if m>1 else np.zeros(len(r),'f4');ss=np.column_stack([sc[:,:4],.65*sc[:,2]+.35*neural]).astype('f4');np.save(T/f'probes{m}.npy',sc);np.save(T/f'probescore{m}.npy',ss)
  for mode in (0,1):
   base=p[:,mode];save={'f':r['f'],'parent_chosen':np.packbits(base>=0),'parent_sell':np.packbits(base==1)};rows.append(grade(r,base,base,'parent',m,mode))
   for j,name in enumerate(names):
    th=cal(rr[m-2],parents[m-2][:,mode],np.load(T/f'probescore{m-1}.npy',mmap_mode='r'),j,[0,1]) if m>=2 else [np.inf,np.inf];o=apply(base,ss[:,j],th);rows.append(grade(r,o,base,name,m,mode));save[name+'_sell']=np.packbits(o==1);calrows.append(dict(month=m,schedule=mode,model=name,buy=th[0],sell=th[1]))
   np.savez_compressed(O/f'probe_decisions_{mode}_{m}.npz',**save)
 pd.DataFrame(rows).to_csv(O/'probe_monthly.csv',index=False);pd.DataFrame(calrows).to_csv(O/'probe_calibration.csv',index=False);g=pd.DataFrame(rows).groupby(['schedule','model']).sum(numeric_only=True);g['accuracy']=100*g.wins/g.trades;g['net']=g.net_cents/100;g.reset_index().to_csv(O/'probe_all.csv',index=False);print(g[['trades','wins','accuracy','net','changed','rescued','damaged']].to_string())
if __name__=='__main__':main()
