"""Complete monthly pilot, full V3 schedules; frozen quote-clock broker loop."""
from forecast import *
from replay import row,init
L=C.CDLL(str(T/'stream_ledger.so'));L.stream.argtypes=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[P,I,I,I]
def run(q,n,f,s,z,off,j,pr,mode,lat,risk,lo=0,hi=None,start=0,end=None,cap=500):
 if hi is None:hi=len(f)
 if end is None:end=len(q)
 st=init(cap);o=np.zeros((hi-lo,16),'i8');o[:,1:5]=-1;d=np.zeros(26,'i8');g=np.zeros(len(j),'u1');p=np.ascontiguousarray(pr[:,:3]);tail=np.ascontiguousarray(np.column_stack((pr[:,3],pr[:,3],1-pr[:,2])),'f4');
 args=[z['off7'][lo:hi+1],z['j7'],z['ch7'],z['off9'][lo:hi+1],z['j9'],z['score9'],z['pred9'],z['mask9']]
 L.stream(q.ctypes.data,end,n,f[lo:hi].ctypes.data,s[lo:hi].ctypes.data,hi-lo,*[v.ctypes.data for v in args],2,lat,risk,st.ctypes.data,o.ctypes.data,d.ctypes.data,off[lo:hi+1].ctypes.data,j.ctypes.data,g.ctypes.data,p.ctypes.data,tail.ctypes.data,mode,1,start)
 assert d[17]==hi-lo and (o[:,0]>0).all() and d[18]==0,(lo,hi,d.tolist());assert o[:,5].sum()==round(st[0]-cap*100);u=o[:,14].astype(bool);jj=o[u,1];ff=f[lo:hi][u];ss=s[lo:hi][u];assert np.all(jj>ff);assert np.array_equal(o[u,5],np.where(ss,q['b'][ff]-q['a'][jj]-2,q['b'][jj]-q['a'][ff]-2));assert (q['t'][jj]>=o[u,3]+lat).all();assert (jj[o[u,2]>=0]>o[u,2][o[u,2]>=0]).all();assert (q['t'][jj[o[u,2]<0]]>o[u,3][o[u,2]<0]).all();assert st[9]<=3
 return o,dict(**row(o,f[lo:hi],q,st,d),actual_records=int(d[23]),corrective_records=int(d[24]),ledger_queries=int(d[25]))
def main(m):
 q=qload(m);n=len(q);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));a=np.load(T/f'pred{m:02}.npz');off=a['off'];j=a['j'];pr=a['pred'];dates=pd.to_datetime(v['fill_ms'],unit='ms').strftime('%Y-%m-%d');rows=[];fresh=[];daily=[];diff=[]
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:
  nxt=qload(m+1);assert nxt['t'][0]-q['t'][-1]>31000;q=np.concatenate([q,nxt[:1]])
 only_dual='--dual-only' in sys.argv
 for name,mode,k in ([('dual_geometry',10,1)] if only_dual else [('control',0,0),('confidence',8,0),('geometry',9,1),('dual_geometry',10,1)]):
  for lat in [0,250,1000]:
   o,r=run(q,n,f,s,z,off,j,pr[:,k],mode,lat,0);b=v[f'hft07_hft09_{lat}'];assert (o[:,:15]==b).all() if name=='control' else True
   cash=o[:,5];bc=b[:,5];chg=np.flatnonzero((o[:,:15]!=b).any(1)|(o[:,15]>0));np.savez_compressed(D/f'diff_{m:02}_{name}_{lat}.npz',i=chg.astype('i4'),o=o[chg]);rows.append(dict(month=m,policy=name,latency=lat,**r,win_to_nonpositive=int(((bc>0)&(cash<=0)).sum()),loss_to_win=int(((bc<0)&(cash>0)).sum()),loss_reduced=int(((bc<0)&(cash>bc)).sum()),five_plus_lost=int(((bc>=500)&(cash<500)).sum()),five_plus_gained=int(((bc<500)&(cash>=500)).sum())))
   dd=pd.DataFrame(dict(day=dates,closed=o[:,14],wins=cash>0,losses=cash<0,gross_win=np.maximum(cash,0)/100,gross_loss=np.minimum(cash,0)/100,net=cash/100,late=o[:,7]));daily.append(dd.groupby('day').sum().reset_index().assign(month=m,policy=name,latency=lat));print(m,name,lat,r['net'],r['early'],r['late'],r['actual_records'],r['corrective_records'],flush=True)
  if m>=3:
   cuts=np.r_[0,np.flatnonzero(dates[1:]!=dates[:-1])+1,len(f)]
   for lo,hi in list(zip(cuts[:-1],cuts[1:]))+[(0,len(f))]:
    end=min(len(q),int(np.searchsorted(q['t'],q['t'][f[hi-1]]+31000,'right'))+1)
    for lat in [0,1000]:
     _,r=run(q,n,f,s,z,off,j,pr[:,k],mode,lat,1,lo,hi,int(f[lo]),end,100);fresh.append(dict(month=m,period='month' if lo==0 and hi==len(f) else 'day',key=dates[lo],policy=name,latency=lat,**r))
 for key,data in [('full',pd.DataFrame(rows)),('daily',pd.concat(daily)),('fresh',pd.DataFrame(fresh))]:
  path=D/f'{key}_{m:02}.csv'
  if only_dual:data=pd.concat([pd.read_csv(path).query("policy != 'dual_geometry'"),data],ignore_index=True)
  data.to_csv(path,index=False)
if __name__=='__main__':
 for m in map(int,[x for x in sys.argv[1:] if x.isdigit()]):main(m)
