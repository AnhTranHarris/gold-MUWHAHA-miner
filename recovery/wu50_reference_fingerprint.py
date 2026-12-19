#!/usr/bin/env python3
"""Persist the complete protected quality reference without copying quote or trade datasets.
Exact array bytes, ordered report rows, receipts and native journal witnesses.
This is a quality reference, not a timing reference across execution hosts.
"""
import argparse,hashlib,json,pathlib,sqlite3,struct,zlib
import numpy as np,zstandard
P=pathlib.Path

def sha_file(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest_bytes(b):return hashlib.sha256(b).hexdigest()
def canonical_json(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def field(h,v):
    if isinstance(v,bytes):b=b'B'+v
    elif isinstance(v,str):b=b'S'+v.encode('utf-8')
    elif isinstance(v,int):b=b'I'+str(v).encode('ascii')
    elif isinstance(v,float):b=b'F'+struct.pack('<d',v)
    elif v is None:b=b'N'
    else:raise TypeError(type(v))
    h.update(struct.pack('<Q',len(b)));h.update(b)
def fingerprint(d):
    out={'schema':1,'arrays':{},'files':{},'receipts':{},'tables':{}}
    with np.load(d/'native_outputs.npz',allow_pickle=False) as a:
        for k in a.files:
            x=a[k];out['arrays'][k]={'shape':list(x.shape),'dtype':x.dtype.str,'sha256':digest_bytes(x.tobytes())}
    files=['trades.csv','wu33_observer_events.jsonl','wu33_grid_witnesses.jsonl']+[str(f.relative_to(d)) for f in sorted((d/'h06_journals').glob('*.bin'))]
    for n in files:out['files'][n]=sha_file(d/n)
    for n in ('matured_research_receipt.json','observer_verification_receipt.json'):
        out['receipts'][n]=digest_bytes(canonical_json(json.loads((d/n).read_text())))
    out['receipts']['account_ln']=digest_bytes(canonical_json(json.loads((d/'receipt.json').read_text())['ln']))
    z=zstandard.ZstdDecompressor()
    def decode(v):
        if v.startswith(b'Z'):return z.decompress(v[1:])
        if v.startswith(b'x'):return zlib.decompress(v)
        return v
    for fn,queries in [('research_evidence.sqlite',[('evidence','group_id,key',True),('lane_packets','digest',True),('frontiers','ordinal',False)]),('wu36_research_reports.sqlite',[('surface','trade,side,event,horizon,lat',False),('atlas','trade,side,age,horizon,lat',False),('seq','ord',False),('paths','trade,side',False)])]:
        with sqlite3.connect(f'file:{(d/fn).resolve()}?mode=ro',uri=True) as c:
            for tab,order,compressed in queries:
                h=hashlib.sha256();n=0
                for row in c.execute(f'SELECT * FROM {tab} ORDER BY {order}'):
                    n+=1;h.update(struct.pack('<I',len(row)))
                    for i,v in enumerate(row):field(h,decode(v) if compressed and i==len(row)-1 else v)
                out['tables'][f'{fn}:{tab}']={'rows':n,'sha256':h.hexdigest()}
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('result',type=P);p.add_argument('--write',type=P);p.add_argument('--verify',type=P);a=p.parse_args();r=fingerprint(a.result)
    if a.verify:
        ref=json.loads(a.verify.read_text());assert r==ref,'full protected quality fingerprint differs';print('Exactly matched all protected quality fingerprints')
    if a.write:a.write.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    if not a.verify and not a.write:print(json.dumps(r,indent=2))
