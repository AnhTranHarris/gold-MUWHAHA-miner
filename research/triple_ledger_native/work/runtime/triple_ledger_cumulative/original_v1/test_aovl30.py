import numpy as np
import pandas as pd
from aovl30 import oracle,paired,align,history,ledger,classify,H,FEE,CLOCKS

def tape(t,b,a=None):
    t=np.array(t,dtype='i8');b=np.array(b,dtype='i4');a=b+2 if a is None else np.array(a,dtype='i4');return t,b,a

def test_exclusive_and_deadline():
    t,b,a=tape([0,1000,2000,30000,30001],[100,108,110,103,900])
    v,n,c,g,strict,w=oracle(t,b,a,0)
    assert v[0,0]==6 and v[0,1]==2 and v[0,2]==2000
    assert v[1,0]==-7 and n==3 and c==1 and w==3
    assert classify(v[0,0],v[1,0])=='BUY_ONLY'
    assert not strict and g==28000

def test_sell_and_both():
    t,b,a=tape([0,1000,2000,30000],[100,90,92,95]);v,*_=oracle(t,b,a,0);assert classify(v[0,0],v[1,0])=='SELL_ONLY' and v[1,0]==6
    t,b,a=tape([0,1000,2000,30000],[100,110,90,100]);v,*_=oracle(t,b,a,0);assert classify(v[0,0],v[1,0])=='BOTH_PROFIT' and v[0,0]==v[1,0]==6

def test_breakeven_and_neither():
    assert classify(0,-1)=='BREAKEVEN_AVAILABLE';assert classify(-1,-2)=='NEITHER_PROFIT'
    t,b,a=tape([0,1000,30000],[100,100,100]);v,*_=oracle(t,b,a,0);assert np.array_equal(v[:,0],[-4,-4])

def test_duplicate_timestamp_and_tie():
    t,b,a=tape([0,0,0,1,30000],[100,110,110,110,100]);v,*_=oracle(t,b,a,0);assert v[0,1]==1 and v[0,2]==0
    al=align(t,b,a,np.array([0]),np.array([110]),np.array([112]),np.array([0]),np.array([110]),np.array([112]));assert al.tolist()==[[1,2,2,1]]

def test_gap_and_missing_tail():
    t,b,a=tape([0,1000,2000],[100,110,105]);v,n,c,g,strict,w=oracle(t,b,a,0);assert v[0,0]==6 and c==0 and strict==0 and w==-1
    t,b,a=tape(np.arange(0,32000,1000),np.arange(32)+100);v,n,c,g,strict,w=oracle(t,b,a,0);assert strict==1 and c==1 and g==1000 and n==30

def test_random_scalar_oracle():
    rng=np.random.default_rng(73);t=np.cumsum(rng.integers(0,1500,2000)).astype('i8');b=(10000+np.cumsum(rng.integers(-15,16,2000))).astype('i4');a=b+rng.integers(1,12,2000).astype('i4');anchors=rng.choice(np.arange(1900),400,replace=False);vals,meta=paired(t,b,a,anchors)
    for i,f in enumerate(anchors):
        j=np.flatnonzero((np.arange(len(t))>f)&(t<=t[f]+H));assert len(j)>0
        for k,raw in enumerate([b[j]-a[f]-FEE,b[f]-a[j]-FEE]):
            assert vals[i,k,0]==max(raw);assert vals[i,k,1]==j[np.argmax(raw)];assert vals[i,k,3]==min(raw)

def test_prefix_features():
    rng=np.random.default_rng(72);t,b,a=tape(np.arange(500)*100,np.cumsum(rng.integers(-7,8,500))+1000)
    for i in [1,100,230,499]:
        assert np.array_equal(history(t,b,a,i,CLOCKS),history(t[:i+1],b[:i+1],a[:i+1],i,CLOCKS),equal_nan=True)
        bb=b.copy();aa=a.copy();bb[i+1:]+=100000;aa[i+1:]+=100000;assert np.array_equal(history(t,b,a,i,CLOCKS),history(t,bb,aa,i,CLOCKS),equal_nan=True)

def test_regret_and_incomplete_labels():
    t,b,a=tape([0,1000,2000,30000],[100,90,80,98]);al=np.array([[0,1,1,1],[0,2,1,1]])
    d=pd.DataFrame({'original_row':[1,2],'side':['BUY','SELL'],'aligned_net_cents':[-14,16],'reference_hold_ms':[1000,2000],'entry_time_msc':[0,0],'exit_time_msc':[1000,2000]});v,meta=paired(t,b,a,al[:,0]);x=ledger(d,1,al,v,meta)
    assert x.opportunity_class.tolist()==['SELL_ONLY','SELL_ONLY'];assert x.direction_correct_exclusive.tolist()==[0.,1.];assert x.direction_regret_cents.tolist()==[22.,0.];assert x.exit_regret_cents.tolist()==[8.,0.];assert x.total_trade_regret_cents.tolist()==[30.,0.]
    meta[:,1]=0;x=ledger(d,1,al,v,meta);assert (x.opportunity_class=='UNKNOWN').all() and x.direction_regret_cents.isna().all()

def test_positive_dwell_and_giveback():
    t,b,a=tape([0,1000,2000,5000,7000,30000],[100,110,108,100,120,110]);v,*_=oracle(t,b,a,0);assert v[0,6]==27000 and v[0,8]==2 and v[0,9]==23000 and v[0,11]==10
