"""Live evidence checkpoint export, without pausing or terminating the native worker.
A committed transaction atomically pins immutable shard files and a maturity byte
prefix. Preserve those exact bytes; never copy the advancing uncommitted suffix.
This is NOT serializing live native adaptive state.
"""
from pathlib import Path
import hashlib, json, zipfile, sys, time, argparse, io
import numpy as np
D=Path(__file__).resolve().parent.parent;W=D/'wu07';ROOT=D.parent.parent
sys.path.insert(0,str(D.parent/'c55_wu06'))
from shard import digest
PINS=json.loads((D/'nine_month_tapes.json').read_text())
BASE=ROOT/'TL_NATIVE_PROFIT_BASELINE_ACCELERATION_WU04_20261216.zip'
BASE_SHA='88c0312bc4fa6ec42479143b656648014330053dee7f064732dc9fa162a6f7dd'
PARENT=ROOT/'TL_NATIVE_PROFIT_BASELINE_SUSTAINED_WU05_928771_20261217.zip'
PARENT_ID='1WLqmX3kPOaBxtm3Z9cdzRCrFMTwOwnXr'
PARENT_SHA='c3dd6635334ae2e2cc05ee344871dbed906dbff603c1d5cbc1579cf32c0e2117'
def sha_file(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def encoded(obj):return (json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()
def maturity_prefix(folder,checkpoint):
 n=checkpoint['maturity_bytes'];expected=checkpoint['maturity_sha256']
 for p in (folder/'maturity.bin.pending',folder/'maturity.bin'):
  try:
   with p.open('rb') as f:b=f.read(n)
  except FileNotFoundError:continue
  if len(b)==n and hashlib.sha256(b).hexdigest()==expected:return b
 raise RuntimeError(f'committed maturity prefix not currently readable: {folder}')
def snapshot():
 assert sha_file(PARENT)==PARENT_SHA and sha_file(BASE)==BASE_SHA
 data={};files={};months={};parent_total=0
 with zipfile.ZipFile(PARENT) as top, zipfile.ZipFile(BASE) as base:
  oldnames=set(top.namelist())|set(base.namelist())
  def oldread(name): return top.read(name) if name in top.namelist() else base.read(name)
  for m in range(1,10):
   pin=PINS[str(m)];n=pin['quotes'];folder=D/f'm{m:02}_{n}_profit-baseline_4.0_fast';p=folder/'received';prefix=str(p.relative_to(ROOT))+'/'
   parent_progress=oldread(prefix+'progress.json') if prefix+'progress.json' in oldnames else None
   prev=json.loads(parent_progress)['received'] if parent_progress else 0
   parent_total+=prev
   if not (p/'checkpoint.json').exists():
    assert prev==0
    months[m]=dict(received=0,required=n,offers=0,maturity_records=0,complete=False,prior_received=0)
    continue
   # Read one atomic commit; the engine may then continue to append. All
   # referenced shard names/digests and committed byte prefix are immutable.
   c=json.loads((p/'checkpoint.json').read_text());r=c['progress'];mf=c['manifest']
   assert r['required']==n and r['received']>=prev and (0<=r['received']<=n)
   assert mf['identity']['quote_sha256']==pin['sha256']
   assert c['maturity_bytes']==r['maturity_records']*56
   assert sum(s['count'] for s in mf['shards'])==r['offers']
   maturity=maturity_prefix(p,c)
   oldcount=0
   if parent_progress:
    pm=json.loads(oldread(prefix+'shards.json'));oldcount=len(pm['shards'])
    assert mf['shards'][:oldcount]==pm['shards']
    mb=oldread(prefix+'maturity.bin');assert maturity.startswith(mb)
   # A partial snapshot never grades and never treats a still-running
   # month as complete simply because its final quote has been received.
   iscomplete=False
   rp=folder/'receipt.json'
   if rp.exists() and r['received']==n:
    rr=json.loads(rp.read_text());iscomplete=bool(rr['full_month'] and rr['quotes']==n and rr['loss_decision_authority']==0)
    if iscomplete:
     for f in folder.iterdir():
      if f.is_file() and f.suffix in ('.json','.npz'):
       files[str(f.relative_to(ROOT))]=f
   months[m]=dict(r,complete=iscomplete,prior_received=prev,new_quotes=r['received']-prev,prior_shards=oldcount)
   # Include only new shard files. The previous archive chain provides older
   # payloads byte-for-byte; retain the COMPLETE updated manifest and journal.
   if r['received']>prev or iscomplete:
    for e in mf['shards'][oldcount:]:
     f=p/e['name']
     with np.load(f,allow_pickle=False) as arrays:
      assert digest(dict(arrays))==e['sha256_arrays']
     files[prefix+f.name]=f
    data[prefix+'checkpoint.json']=encoded(c)
    data[prefix+'progress.json']=encoded(r)
    data[prefix+'shards.json']=encoded(mf)
    data[prefix+'maturity.bin']=maturity
 assert parent_total==928771
 total=sum(x['received'] for x in months.values())
 receipt=dict(parent_drive_id=PARENT_ID,parent_sha256=PARENT_SHA,prior_quotes=parent_total,current_quotes=total,new_quotes=total-parent_total,required_quotes=sum(x['required'] for x in months.values()),completed_months=sum(x['complete'] for x in months.values()),monthly=months,profit_weight=4.0,loss_decision_authority=0,original_admission_fixed=True,downstream_changes=False,new_fit=False,source='chronological native population',storage_source_drive_id='1qwm-NTDHPeyrsMHT0xBzCUStrABGCIF-',storage_source_sha256='e9f2f34602f1e0801cc3519e1a9a8eaefe144b81c7179ce569b4233b2eb34130',heap_serialized=False,live_snapshot_method=True)
 data[str((W/'receipt.json').relative_to(ROOT))]=encoded(receipt)
 for p in [W/'snapshot.py',W/'bootstrap_resume.sh',W/'README.md',D/'wu05/walk_forward_contract.json', W/'preflight.py',D/'run_campaign_wu07.py']:
  if p.exists():files[str(p.relative_to(ROOT))]=p
 # Logs may be appended after snapshot, so copy once, not via path later.
 for p in [W/'campaign.log',W/'dependencies.log',W/'startup_dependency_block.log',*sorted((W/'resident').glob('month*.log'))]:
  if p.exists():data[str(p.relative_to(ROOT))]=p.read_bytes()
 archive=ROOT/f'TL_NATIVE_PROFIT_BASELINE_SUSTAINED_WU07_{total}_20261217.zip'
 temp=archive.with_suffix('.partial')
 mani=[]
 with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for name,b in data.items():
   z.writestr(name,b);mani.append(f'{hashlib.sha256(b).hexdigest()}  {name}\n')
  for name,p in files.items():
   z.write(p,name);mani.append(f'{sha_file(p)}  {name}\n')
  z.writestr('WU07_MANIFEST.sha256',''.join(mani))
 with zipfile.ZipFile(temp) as z:assert z.testzip() is None
 temp.replace(archive);(W/'receipt.json').write_bytes(encoded(receipt))
 return dict(archive=str(archive),size=archive.stat().st_size,sha256=sha_file(archive),receipt=receipt)
if __name__=='__main__':print(json.dumps(snapshot(),indent=2))
