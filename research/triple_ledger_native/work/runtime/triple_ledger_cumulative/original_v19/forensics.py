from verify import *
rows=[];tim=[];months=[]
for m in range(1,10):
 z=np.load(O/f'decisions{m}.npz');d=z['d'];n=len(z['f']);f=np.fromfile(T/f'qa{m}.f','i4');g=np.fromfile(T/f'qa{m}.g','i4').reshape(-1,3);q=np.memmap(V/f'raw/month{m:02}.bin',Q,'r');r=np.fromfile(P/f'm{m}.rows',D)
 for mode in (0,1):
  def get(name):
   k=f'{mode}_{name}';i=z[k+'_i'];s=z[k+'_s'];st=z[k+'_k'];G=g[np.searchsorted(f,d[st,i]+1)];v=G[:,0]>0;Y=G[np.arange(len(i)),1+s];return i,s,st,v,Y,G
  p,ps,pst,pv,py,pg=get('parent');base=np.full(n,-1,'i4');base[p]=np.arange(len(p));
  for name in ['R121_proxy','R122_innovation','R123_contrastive','R123_dualbook','R125_quality','R125_volume']:
   i,s,st,v,y,G=get(name);bi=base[i];ret=(bi>=0)&(st==0);u=np.flatnonzero(ret);j=bi[u];k=v[u]&pv[j];a=y[u[k]];b=py[j[k]];changed=s[u[k]]!=ps[j[k]];rows.append(dict(month=m,schedule=mode,model=name,retained=int(ret.sum()),changed=int(changed.sum()),rescued=int(((a>0)&(b<=0)&changed).sum()),damaged=int(((a<=0)&(b>0)&changed).sum()),direction_delta=int((a[changed]-b[changed]).sum(dtype='i8')),new=int((bi<0).sum()),lost=int(len(p)-np.isin(p,i).sum())))
  for k in (1,2):
   i,s,st,v,y,G=get(f'R124_delay{k}_same');bi=base[i];assert np.all(bi>=0);orig=py[bi];common=v&pv[bi];a=y[common];b=orig[common];tim.append(dict(month=m,schedule=mode,stage=k,anchors=len(i),strict_both=int(common.sum()),profitable_to_nonprofitable=int(((b>0)&(a<=0)).sum()),nonprofitable_to_profitable=int(((b<=0)&(a>0)).sum()),timing_net_delta=int((a-b).sum(dtype='i8')),lost_anchors=len(p)-len(i),median_observation_ms=float(np.median(q['t'][d[st,i]]-r['dt'][i])),median_fill_shift_ms=float(np.median(q['t'][d[st,i]+1]-r['t'][i]))))
  months.append(dict(month=m,schedule=mode,candidates=n,parent_count=len(p),parent_union=int(len(np.union1d(z['0_parent_i'],z['1_parent_i'])))))
pd.DataFrame(rows).to_csv(O/'replacement_forensics.csv',index=False);pd.DataFrame(tim).to_csv(O/'timing_forensics.csv',index=False);pd.DataFrame(months).to_csv(O/'population.csv',index=False)
print(pd.DataFrame(rows).groupby(['schedule','model']).sum(numeric_only=True).to_string());print(pd.DataFrame(tim).groupby(['schedule','stage']).sum(numeric_only=True).to_string())
