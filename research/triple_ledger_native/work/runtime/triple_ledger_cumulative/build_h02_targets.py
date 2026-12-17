"""Instrument the original H02 training eligibility and per-event target expression.
No accumulator, fit, or mutable table is exported. The original inference math is unchanged.
"""
from pathlib import Path
import hashlib, re, subprocess, tempfile
W=Path(__file__).resolve().parent
for family,filename in [('grid','grid.cpp'),('probability','probability.cpp')]:
    source=(W/'original_h02'/filename).read_text()
    assert source.count('extern "C" void run(')==1
    source=source.replace('extern "C" void run(', 'static void original_collect(')
    # The sole training mutation is replaced by emission of its exact contributions.
    start=source.index('   int bucket=age/500;if(train&&')
    end=source.index('\n   double score',start)
    original=source[start:end]
    guard=original[:original.index('{lastbucket=bucket;')]
    assert 'i%3==0' in guard and 'bv!=NA' in guard and 'bucket!=lastbucket' in guard
    assert 'a.n++;a.sum+=d;a.sq+=d*d;a.win+=d>0;a.loss+=mark(j+1)<=-200;' in original
    suffix='double(hi[j+1-u]>0),double(hi[j+1-u]>=h+20),double(lo[j+1-u]<=v-100)' if family=='probability' else '0.,0.,0.'
    if family=='probability':
        assert 'a.recovery+=hi[j+1-u]>0;a.extension+=hi[j+1-u]>=h+20;a.adverse+=lo[j+1-u]<=v-100;' in original
    # Grid only requires known timer exit and next quote; probability requires full strict horizon.
    maturity='witness' if family=='probability' else 'max(baseline+1,j+1)'
    emit=guard+'{lastbucket=bucket;double d=mark(j+1)-bv;int32_t md[]={i,u,side,j,j+1,baseline,baseline+1,end,witness,gap,int(strict),bucket,'+maturity+'};double stats8[]={1.,d,d*d,double(d>0),double(mark(j+1)<=-200),'+suffix+'};double x[]={double(v),double(h),double(l),prelo,prehi,tr,lt,ema,var,spread,rr,r,pr,b.an,b.ac,b.aw,b.vn,b.vc};if(observe)observe(md,x,keys,stats8);}'
    source=source[:start]+emit+source[end:]
    assert 'a.n++;' not in source and 'stats[k*T+' not in source
    source='#include <cstdint>\nusing TargetObserver=void(*)(const int32_t*,const double*,const int*,const double*);\nstatic thread_local TargetObserver observe=nullptr;\n'+source
    source+='''\nextern "C" void observe_targets(const Q*q,int n,const int32_t*f,const int8_t*s,int N,const double*prev,int16_t*req,int32_t*meta,TargetObserver cb){observe=cb;original_collect(q,n,f,s,N,prev,nullptr,req,meta,1);observe=nullptr;}\n'''
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'source.cpp';p.write_text(source)
        subprocess.run(['g++','-O2','-std=c++17','-shared','-fPIC',str(p),'-o',str(W/f'h02_{family}_targets.so')],check=True)
