"""Persist and recover complete native monthly R99 teacher populations.
A bounded diagnostic prefix or archived source-reference offer join must never
be passed off as a complete chronological independently observed month.
"""
from pathlib import Path
import hashlib,json
import numpy as np
from r99_book_connection import R99BookConnection,ROOT
from r99_gram_connection import digest
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
PINS={Path(f).name:h for h,f in (l.split() for l in (ROOT/'original_v16/RAW_QUOTES.sha256').read_text().splitlines())}
NATIVE='ordinary native nine-source offer callbacks + native Actual/Profit/Loss books'
def complete_native_month(c,source_tape):
    p=Path(source_tape);name=f'month{c.month:02}.bin'
    return bool(c.domain==NATIVE and c.has_true_masks and not c.missing_source and p.name==name and p.stat().st_size==len(c.q)*QT.itemsize and digest(p)==PINS[name] and hashlib.sha256(memoryview(np.ascontiguousarray(c.q))).hexdigest()==PINS[name])
def save(c,path,source_tape):
    if not complete_native_month(c,source_tape):raise ValueError('complete pinned ordinary native month required; diagnostic prefixes forbidden')
    # Preserve actual exit ordinal, not merely the matured timestamp. The
    # original record identity is retained separately from source-offer ID.
    original=np.asarray([[int(r['identity'][0]),int(r['identity'][1]),int(r['identity'][2]),int(r['fill']),int(r['exit']),int(r['ready']),int(r['cash'])] for r in c.original_native_records],'i8').reshape(-1,7)
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(path.name+'.tmp')
    with tmp.open('wb') as z:np.savez_compressed(z,month=c.month,quote_hash=PINS[f'month{c.month:02}.bin'],domain=NATIVE,d=c.d,dt=c.dt,t=c.t,p=c.p,mask=c.mask,raw_mask=c.raw_mask,x=c.x,branch=c.branch,thresholds=c.thresholds,fallback=c.fallback,records=original)
    tmp.replace(path);return {'month':c.month,'sha256':digest(path),'path':str(path),'quotes':len(c.q),'offers':len(c.d),'native_records':len(original),'fit_called':False}
def load(path,source_tape,expected_sha):
    p=Path(source_tape);path=Path(path)
    if digest(path)!=expected_sha:raise ValueError('native carry hash mismatch')
    with np.load(path,allow_pickle=False) as z:
        m=int(z['month']);name=f'month{m:02}.bin';assert p.name==name and str(z['domain'])==NATIVE and str(z['quote_hash'])==PINS[name] and digest(p)==PINS[name]
        q=np.memmap(p,QT,'r');rows=[dict(d=int(d),dt=int(dt),t=int(t),p=pa,mask=ma,raw_mask=rm,x=x,branch=br) for d,dt,t,pa,ma,rm,x,br in zip(z['d'],z['dt'],z['t'],z['p'],z['mask'],z['raw_mask'],z['x'],z['branch'])]
        rec=[dict(identity=(int(a),int(b),int(s)),fill=int(f),exit=int(e),ready=int(rd),cash=int(c)) for a,b,s,f,e,rd,c in z['records']];c=R99BookConnection(q,m,rows,z['thresholds'],z['fallback'],rec,complete_offer_journal=True,source_domain=NATIVE)
    if not complete_native_month(c,p):raise ValueError('incomplete native carry')
    c.complete_native_month=True;return c
