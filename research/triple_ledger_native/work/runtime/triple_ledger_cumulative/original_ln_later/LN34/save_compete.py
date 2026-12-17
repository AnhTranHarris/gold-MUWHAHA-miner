"""Recover selected proposal streams from completed scores/settings without refitting."""
from develop import *
s=json.loads((R/'compete_settings.json').read_text());names=set([s['selected'],'lifecycle_joint_0.7','lifecycle_joint_0.15','market_joint_0.15']);
for m in range(5,10):
 z=np.load(U/f'work/meta{m:02}.npz');t,f=z['t'],z['f'];a=old.ref(m);p=np.load(W/f'scores{m:02}.npz')['p'];d=np.load(W/f'compete{m:02}.npz')
 for n in names:
  if n=='control':continue
  cfg=s['configs'][n];v=d[cfg['model']];v=v[:,:,2]-v[:,:,0];alpha=cfg['weight'];v=(1-alpha)*p/s['parent99']+alpha*np.clip((v-cfg['lo'])/(cfg['hi']-cfg['lo']),0,2);ix=old.admit(t,v.max(1),cfg['threshold'],cfg['cooldown_ms']);side=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');mp=old.match(f[ix],side[ix],a);pd.DataFrame(dict(decision_time_msc=t[ix],fill_time_msc=f[ix],side=side[ix],target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'compete_{n}_{m:02}.csv.gz',index=False,compression='gzip')
