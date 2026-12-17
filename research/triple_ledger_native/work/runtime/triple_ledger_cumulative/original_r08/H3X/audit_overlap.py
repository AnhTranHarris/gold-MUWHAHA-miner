"""Read preserved native account receipts; no new quote replay or training on held evaluation outcomes."""
import hashlib, json, zipfile, io, pathlib, glob, csv, argparse
import numpy as np
P=pathlib.Path(__file__).resolve().parent
ROOT=P.parent
DT=np.dtype({'names':['i','f','s','group','anchor','end','units','mark','peak','minmark','giveback','net','time','x','ctx_group','ctx_side','request','request_time','research_trigger'],'formats':['<i4']*12+['<i8',('<f4',40),'<i4','<i4','<i4','<i8','<i4'],'offsets':list(range(0,48,4))+[48,56,216,220,224,232,240],'itemsize':248})
# derive from archived C++/ctypes bridge, verify exact size and recorded contexts
patterns={'H':'*R08_H_Direction*zip','H3':'*R08_H3_Sequential*zip','G':'*R08_G_Cooperative*zip','V4':'*Clean_WHAT*zip','PL27':'*PLERCI_24_27*zip','PL16':'*PLERCI_16_19*zip','PL13':'*PLERCI_13_15*zip','PL11':'*PLERCI_11_12*zip','PL08':'*PLERCI_08_10*zip','PL04':'*PLERCI_04_07*zip','PL01':'*PLERCI_PROFIT*zip','E07':'*E07_DUAL*zip'}
archives={k:next(ROOT.glob(v)) for k,v in patterns.items()}
Z={k:zipfile.ZipFile(p) for k,p in archives.items()}
def sha(b):return hashlib.sha256(b).hexdigest()
def filehash(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
manifest={}
for k,z in Z.items():
 name=next((n for n in ['MANIFEST.sha256','SHA256SUMS'] if n in z.namelist()),None)
 if not name: raise ValueError(k)
 n=0
 for line in z.read(name).decode().splitlines():
  if not line.strip():continue
  h,member=line.split(maxsplit=1);member=member.lstrip('*');assert sha(z.read(member))==h,(k,member);n+=1
 manifest[k]={'archive':archives[k].name,'sha256':filehash(archives[k]),'manifest_entries':n}
print('Verified manifests', {k:v['manifest_entries'] for k,v in manifest.items()},flush=True)
W=['2026-07-20_2026-07-23','2026-07-23_2026-07-26','2026-07-27_2026-08-01']
def lane(w,mode,ver):
 p=f'nativeH/integrated_lanes/m07_500_0_predicted_lane{mode}_v{ver}_{w}';z=Z['H'];meta=json.loads(z.read(p+'_episodes.json'));report=json.loads(z.read(p+'.json'));assert meta==report['integrated_trailing'];b=z.read(p+'_episodes.bin');assert sha(b)==meta['sha256'];e=np.frombuffer(b,DT);assert (e['group']==e['ctx_group']).all() and (e['s']==e['ctx_side']).all()
 with np.load(io.BytesIO(z.read(p+'.npz')),allow_pickle=False) as d:
  o=d['o'];f=d['f'];s=d['s'];assert (e['f']==f[e['i']]).all() and (e['s']==s[e['i']]).all();r=o[e['i']];assert (r[:,14]>0).all() and (r[:,1]==e['end']).all() and (r[:,2]==e['request']).all() and (r[:,3]==e['request_time']).all() and (r[:,5]==e['net'].astype('i8')*e['units']).all() and (r[:,16]==e['units']).all()
  assert (e['anchor']>=e['f']).all() and (e['anchor']<e['end']).all()
  order=np.lexsort((e['anchor'],e['i']));e=e[order];e=e[np.r_[True,e['i'][1:]!=e['i'][:-1]]];return e,o.copy(),meta,report

def stats(m,values,early,has7,has9,trigger,anchor,base_e):
 b=values[m,0];g=values[m,:2].max(1);h=values[m].max(1);alts=values[m,2:].max(1);n=len(b)
 return dict(n=n,base_net_cents=int(b.sum()),base_loss_cents=int(np.maximum(0,-b).sum()),g2_envelope_cents=int((g-b).sum()),full_envelope_cents=int((h-b).sum()),full_envelope_loss_avoided_cents=int((np.maximum(0,-b)-np.maximum(0,-h)).sum()),h1_h2_beats_r03_g2=int((alts>g).sum()),h1_h2_better_original_loser=int(((b<0)&(alts>g)).sum()),h1_h2_better_original_winner=int(((b>0)&(alts>g)).sum()),h1_h2_both_worse_than_base=int((alts<b).sum()),h1_trigger_count=int(trigger[m,2].sum()),h2_trigger_count=int(trigger[m,3].sum()))
rows=[];all_arrays=[];per_window=[]
for wi,w in enumerate(W):
 lanes=[lane(w,mo,ve) for mo,ve in [(1,7),(4,7),(4,9),(4,10)]];e=[v[0] for v in lanes];ids=e[0]['i'];
 for a in e[1:]:ids=np.intersect1d(ids,a['i'],assume_unique=True)
 a=[x[np.searchsorted(x['i'],ids)] for x in e];ok=np.ones(len(ids),bool)
 for x in a[1:]:
  for k in ('f','s','units','anchor','group'):ok&=x[k]==a[0][k]
 a=[x[ok] for x in a];ids=ids[ok];r=lanes[0][1][ids];v=np.stack([x['net'].astype('i8')*x['units'] for x in a],axis=1);trigger=np.stack([x['research_trigger'] for x in a],1);early=r[:,15];has7=r[:,8]>0;has9=r[:,9]>0
 # Retrospective receipt annotations only: never runtime features. Baseline row[15]==1 flags early exit; cliff/release uses untagged request, cannot fully attribute.
 for label,mask in [('all',np.ones(len(ids),bool)),('R03 early-exit flag',early==1),('R03 stale-reserve exit flag',early==2),('R03 no tagged early exit',early==0),('R03 HFT07 committed',has7),('R03 HFT09 contract selected',has9),('R03 no HFT07/HFT09 commit',~(has7|has9)),('BUY',a[0]['s']==0),('SELL',a[0]['s']==1)]:
  rows.append(dict(window=w,cohort=label,**stats(mask,v,early,has7,has9,trigger,ids,a[0])))
 for j,pol in enumerate(['R03','G2','H1','H2']):
  for label,mask in [('all',np.ones(len(ids),bool)),('early_flag',early==1),('no_early_flag',early!=1)]:
   b=v[mask,0];c=v[mask,j];per_window.append(dict(window=w,policy=pol,cohort=label,n=len(b),delta_cents=int((c-b).sum()),loss_avoided_cents=int((np.maximum(0,-b)-np.maximum(0,-c)).sum()),winners_lost=int(((b>0)&(c<=0)).sum()),losers_rescued=int(((b<0)&(c>0)).sum()),triggered=int(trigger[mask,j].sum())))
 all_arrays.append((a,v,early,has7,has9,trigger))
# Report independent sums, not portfolio outcomes. Original G2/H1/H2 paths differ in account state.
agg={}
for row in rows:
 d=agg.setdefault(row['cohort'],{k:0 for k in row if k not in ['window','cohort']});
 for k in d:d[k]+=row[k]
assert agg['all']['n']==3272 and agg['all']['full_envelope_cents']==96717 and agg['all']['g2_envelope_cents']==698 and agg['all']['h1_h2_beats_r03_g2']==1301,agg['all']
for name,data in [('overlap_cohorts.csv',rows),('policy_cohorts.csv',per_window)]:
 with (P/name).open('w') as f:w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
(P/'audit.json').write_text(json.dumps({'manifests':manifest,'aggregate':agg,'scope':'Historical matched-cohort forensic audit, not causal selector result; baseline settlement flags are future labels, not runtime features. HFT07/HFT09 flags indicate commitment, not necessarily exit cause. Cliff and release requests are untagged in row[15].'},indent=2))
print(json.dumps(agg,indent=2),flush=True)
