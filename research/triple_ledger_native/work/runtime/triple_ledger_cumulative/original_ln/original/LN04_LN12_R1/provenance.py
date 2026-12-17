from pathlib import Path
import hashlib,json,zipfile
P=Path(__file__).resolve().parent;root=P.parent
ids=['1YZi9XlR8OdPSPkWMLqV4Ek5Ls3O3LU1A','1h05100Qa8Xe0xch_z-Oytya65lSc7Adu','1ahkbIqIHo6AXaR_gf1NUe6r67_VydPGy','1cRy36eU2Pi9h8DMF634C5ct9sQKOvszT','1U81GaUyNt9WzBBLSny0UeuP_WZpHKPzs','1nZWxT-dHD0ySPNYlNQkjTojFbhQ4TqLd','1bxhF_kr7T2FMaMuaDC7BX_JJaWMGc14-','1kBXvBo5EeyNgsdp9nCNJ0cem_ezSBqK6','17DKjlZIU5aBPrneDCj2AVjREKcTohhZZ','1rHahZDAFuX5hT7JjZGcf5ezyhcgqYjdB']
def sha(f):
 h=hashlib.sha256()
 with open(f,'rb') as fp:
  while (b:=fp.read(1<<20)):h.update(b)
 return h.hexdigest()
q=json.loads((P/'quote_alignment.json').read_text());s=q['stats'];out={'source_type':'Original Coinexx MT5 REAL tester logs, extracted chronological timestamp/Bid/Ask only','parts':{},'months':{},'reference_ledgers':{}}
for id,f in zip(ids,sorted(root.glob('*part*csv.gz'))):
 out['parts'][f.name]={'sha256':sha(f),'bytes':f.stat().st_size,'drive_id':id}
assert len(out['parts'])==10
pins=json.loads((P/'source_pins.json').read_text())
for f in sorted(root.glob('R9_*OUTCOME*.zip')):
 h=sha(f);assert h==pins[f.name];out['reference_ledgers'][f.name]={'sha256':h,'bytes':f.stat().st_size}
 with zipfile.ZipFile(f) as z:
  for name in z.namelist():
   if not name.endswith('QA_SUMMARY.json'):continue
   data=json.loads(z.read(name));m='1' if 'JAN_' in name else str(int(name.split('/')[1].split('-')[1]));s[m]['original_quote_count']=data['source_quote_count']
for m,v in s.items():
 assert v['entry_ordinal_exact']==v['exit_ordinal_exact']==v['ledger']
 v['quote_deficit']=v['original_quote_count']-v['quotes'];assert v['quote_deficit']==(334597 if m=='9' else 0)
 f=P/f'month{int(m):02}.bin';out['months'][m]={'extracted_binary_sha256':sha(f),**v}
assert sum(v['ledger'] for v in s.values())==272352
out['total_quotes']=q['quotes_total'];out['original_total_quotes']=sum(v['original_quote_count'] for v in s.values());out['exact_entry_exit_ordinal_time_price_matches']=544704;out['original_gzip_byte_identity']='NOT VERIFIED; original nine export files missing';out['coverage_note']='September ends 2026-09-29 23:59:45.057, after final reference exit 23:54:38.798. Full September export had 334,597 more quote records. Missing tail may change proposal count and precision; no full-source equivalence or September-complete claim.'
(P/'provenance.json').write_text(json.dumps(out,indent=2)); print('provenance PASS',flush=True)
