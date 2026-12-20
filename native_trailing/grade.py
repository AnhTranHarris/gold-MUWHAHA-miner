"""Protected regression; never a profitability grade or training pass."""
from pathlib import Path
import hashlib,json,sys,math
import numpy as np
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root/'original_plerci'))
from native_trail_bridge import DT
def read(x):return json.loads((here/x).read_text())
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
exts='pred orders lifecycle account actual_profit loss h06 r61 peer hft plerci trail release'.split()
obs='orders lifecycle account actual_profit loss hft plerci trail release'.split()
r={'policy_training':False,'directional_training':False,'population_run':False,'predecessor':'9f48eb1b8c04431b2ee48eb463f61391f675e05d','baseline':{},'live_source':{}}
for stem,old in [('final90k','final90k'),('alternate90k','final_alternate90k'),('stress90k','final_stress90k')]:
 n=read(stem+'.json');o=read(stem+'.paired.json');oldpath=here.parent/'native_protection'
 assert all(sha(here/(stem+'.'+e))==sha(oldpath/(old+'.'+e)) for e in exts)
 assert all(sha(here/(stem+'.'+e))==sha(here/(stem+'.corrective.'+e)) for e in obs)
 assert n['issued']==n['candidates'] and o['source_rows']==0 and o['ingested']==0 and o['eligible_actions']==0
 r['baseline'][stem]=dict(qps=n['qps'],including_setup=n['qps_including_setup'],candidates=n['candidates'],entries=n['entries'],settled=n['settled'],observer_episodes=o['observer_episodes'],shared_protection_packets=o['shared_protection_packets'],parent_exact_artifacts=len(exts),independent_exact_artifacts=len(obs))
assert all(sha(here/('final90k.'+e))==sha(here/('repeat90k.'+e)) for e in exts+['corrective.'+e for e in obs])
r['batch_exact_artifacts']=len(exts+obs)
for stem in ('final_live8k','alternate_live8k'):
 x=read(stem+'.source.json');n=read(stem+'.json');p=x['paired']
 s=np.load(here/(stem+'.source_qc.npy'),allow_pickle=False)
 orig={int(row[0])+1:row[2:] for row in s if row[1]>=0}
 assert x['coverage']['complete'] and not x['fit_called']
 assert len(orig)==p['qualified_offers'] and n['issued']==n['candidates']+p['source_selected']-p['source_overlap']
 counts=[];sides=[0,0]
 for lane in ('','.corrective'):
  ep=np.fromfile(here/(stem+lane+'.trail'),dtype=DT);assert len(ep)
  # Verify the exact original signed score summary, agreement and source side
  # sign at every actually settled qualified landmark in BOTH accounts.
  c=0
  for b in ep:
   v=b['ctx']['x'];f=int(b['f']);sd=int(b['s'])
   assert b['end']>=b['anchor']>=f and b['units']==1
   if f not in orig:
    assert v[24]==v[25]==v[37]==0
    continue
   y=orig[f].astype('f4');d=y[sd:14:2]-y[1-sd:14:2]
   val=np.float32(sum(math.tanh(float(k)) for k in d)/7)
   agree=np.float32(sum(int(k>0)-int(k<0) for k in d)/7)
   assert abs(float(v[24])-float(val))<=1e-7 and v[25]==agree and v[37]==(1 if y[15]==sd else -1)
   c+=1
   if not lane:sides[sd]+=1
  counts.append(c)
 assert p['ingested']>=p['published']>0 and p['eligible_actions']>0 and counts[1]==p['ingested']
 if stem=='final_live8k':
  z=np.load(here.parent/'joined/m09_5015135_8000_joined.npz')
  ref=np.column_stack([z['d'],z['original_policy_out'][:,28],z['x'][:,762:776],z['p'][:,1],z['original_policy_out'][:,28]])
  np.testing.assert_array_equal(s,ref)
 r['live_source'][stem]=dict(**p,quotes=n['quotes'],candidates=n['candidates'],issued=n['issued'],wall_s=x['wall_s'],end_to_end_qps=n['quotes']/x['wall_s'],resident_qps=n['resident_qps'],qualified_landmarks=counts,buy_sell_actual_landmarks=sides,reference_checks=x['reference_checks'])
out=here/'grade.json';out.write_text(json.dumps(r,indent=2)+'\n');print(out.read_text())
