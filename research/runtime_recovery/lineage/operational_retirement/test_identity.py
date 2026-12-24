"""Synthetic varying-density chronological oracle; no simulated trading."""
import numpy as np
from received_identity import AnchorWindow,GapClock,QUOTE_LIMIT
rng=np.random.default_rng(543)
n=1000000;q=np.empty(n,dtype=[('t','i8')]);q['t']=np.cumsum(rng.choice([1,3,100,999,2000,2001,7000,130001],n,p=[.29,.29,.29,.09,.02,.009,.01,.001]),dtype='i8')
epoch=np.r_[0,np.cumsum(np.diff(q['t'])>2000)]
a=AnchorWindow();g=GapClock();ref={};checked=0;offered=0
for start in range(1,n,317):
    end=min(n,start+317);g.advance(q,start,end)
    for i in range(start,end,19):
        now=q['t'][i];a.publish(i,offered,now);ref[i]=(offered,int(now));offered+=1
        ref={k:v for k,v in ref.items() if now-v[1]<=120000 and i-k<QUOTE_LIMIT}
        for k,(j,t) in ref.items():
            assert a[k,0]==2*j and a[k,1]==2*j+1 and g[k]==epoch[k];checked+=1
        assert len(a)==len(ref)
    a.expire(q['t'][end-1],end-1);g.expire(q)
    assert g[end-1]==epoch[end-1]
    ref={k:v for k,v in ref.items() if q['t'][end-1]-v[1]<=120000 and end-1-k<QUOTE_LIMIT}
    assert len(a)==len(ref)
    if g.floor: 
        try:g[g.floor-1];raise AssertionError('retired gap readable')
        except IndexError:pass
print(dict(quotes=n,offers=offered,identity_epoch_checks=checked,anchor_peak=a.peak,anchor_retired=a.retired,gap_peak=g.peak,gap_retired=g.retired))

# Adversarial same-millisecond density: the clock must not reset and
# retired quote IDs cannot be retrieved even when all timestamps coincide.
q=np.zeros(4000,dtype=[('t','i8')]);a=AnchorWindow();g=GapClock()
for start in range(1,len(q),317):
    end=min(len(q),start+317);g.advance(q,start,end)
    for i in range(start,end):
        a.publish(i,i,0)
    a.expire(0,end-1);g.expire(q)
    assert len(a)<=QUOTE_LIMIT
    assert g.floor==max(0,end-QUOTE_LIMIT)
    if g.floor>0:
        for getter in (lambda:a[g.floor-1,0],lambda:g[g.floor-1]):
            try:getter();raise AssertionError('capacity-expired anchor accessible')
            except (KeyError,IndexError):pass
assert a.peak<=QUOTE_LIMIT
print('PASS dense same-timestamp 4000 quotes; 1200 causal received identities; time independently enforced')
