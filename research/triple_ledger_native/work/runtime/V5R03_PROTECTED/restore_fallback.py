"""Rehydrate February's ORIGINAL fallback entry handoff from the sealed regenerated-offer evidence.
This does not claim fresh upstream R99 inference. Do not use on a non-fallback month.
Original export_offers.py explicitly emits zero scores when fb=true.
"""
import hashlib,io,zipfile,json,sys
from pathlib import Path
import numpy as np
D=Path('/mnt/data'); W=Path(__file__).resolve().parent; out=Path('/tmp/hg_feedback/bridge');out.mkdir(parents=True,exist_ok=True)
P=json.loads((W/'source_pins.json').read_text());
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
p=D/'HybridGate_ENTRY_FREEZE_20261130_WALK_FORWARD_REVISIT.zip';assert sha(p)==P[p.name]['sha256'];z=zipfile.ZipFile(p)
sub=next(n for n in z.namelist() if 'Full_Historical_Recovery' in n);sub2=next(n for n in z.namelist() if 'Feedback_Recovery_R02' in n)
y=zipfile.ZipFile(io.BytesIO(z.read(sub)));ey=zipfile.ZipFile(io.BytesIO(z.read(sub2)));ep=ey.read('export_offers.py').decode();assert "sc=np.zeros((len(a['f']),7,2),'f4')" in ep and 'if not fb:' in ep and "z['parent']=a['p'][:,mode]" in ep
m=int(sys.argv[1]) if len(sys.argv)>1 else 2; r03=D/'HybridGate_Operational_Governor_R03_Full_Comparison_20261130.zip';assert sha(r03)==P[r03.name]['sha256']
r=np.load(io.BytesIO(zipfile.ZipFile(r03).read(f'receipts/month{m:02}.npz')),allow_pickle=False);meta=json.loads(str(r['metadata']));record=meta['r00']['record'];assert record['fallback'] is True
with np.load(io.BytesIO(y.read(f'evidence/regenerated_{m}.npz')),allow_pickle=False) as zz:
 f=np.asarray(zz['f'],'i4');parent=np.asarray(zz['R99_1'],'i1');assert len(f)==record['offers'] and np.all(np.diff(f)>0) and np.isin(parent,[-1,0,1]).all();keep=parent>=0;assert np.array_equal(f[keep],r['f']) and np.array_equal(parent[keep],r['original'])
sys.path.insert(0,'/tmp/hg_integrated/models/HybridGate_ENTRY_FREEZE_V21_20261128');from load_entries import load_entries,Q
frozen=load_entries(m);assert np.array_equal(frozen['fill_ordinal'],f[keep]) and np.array_equal(frozen['side'],parent[keep]);raw=Path(f'/tmp/hg_entryfix/raw/month{m:02}.bin');q=np.memmap(raw,Q,'r');pins=json.loads((W/'quote_pins.json').read_text());assert sha(raw)==pins[m-1]['sha256'];assert np.array_equal(q['t'][frozen['fill_ordinal']],frozen['fill_ms'])
a=np.zeros(len(f),dtype=[('decision','<i4'),('fill','<i4'),('parent','i1'),('scores','<f4',(7,2))]);a['decision']=f-1;a['fill']=f;a['parent']=parent;a.tofile(out/f'offers{m}.bin');(out/f'args{m}').write_text('1 0 0\n');result=dict(month=m,offers=len(f),selected=int(keep.sum()),fallback=True,zero_scores_original_exporter=True,original_frozen_parity=True,original_R03_parity=True,source_sha256=sha(p),regenerated_member_sha256=hashlib.sha256(y.read(f'evidence/regenerated_{m}.npz')).hexdigest(),offer_sha256=sha(out/f'offers{m}.bin'),limitation='Recovered original regenerated fallback offers; no fresh raw-to-entry inference; no trained R99 confidence on fallback month.');(W/f'fallback_receipt_m{m:02}.json').write_text(json.dumps(result,indent=2));print(result)
