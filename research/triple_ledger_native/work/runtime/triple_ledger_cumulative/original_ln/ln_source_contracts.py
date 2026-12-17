"""Additive original LN learner bindings. No source edits or estimator fitting
in readiness validation. Separate realized and retrospective reference books.
"""
from pathlib import Path
import argparse, ast, gzip, inspect, json, subprocess, tempfile
import numpy as np
from native_training import NativeTraining, BOOKS, EDGES
from training_contract import sha
from augment_original_bank import Q
ROOT=Path(__file__).resolve().parents[2]
LN=ROOT/'advanced_sources/original/LN15_LN16';R1=ROOT/'advanced_sources/original/LN04_LN12_R1'
D=lambda n:np.dtype([('y','i4'),('w','i4'),('on','i4'),('barrier','i4'),('x','f4',(n,))])
DR=np.dtype([('t','i8'),('fill','i8'),('y','i4'),('w','i4'),('struct','f4',(360,)),('geom','f4',(112,))])
def extract(path,names,env):
    nodes=[x for x in ast.parse(path.read_text()).body if (isinstance(x,ast.FunctionDef) and x.name in names) or (isinstance(x,ast.Assign) and any(isinstance(k,ast.Name) and k.id in names for k in x.targets))]
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),env);return env

def ln15_context(a):
    import lightgbm as lgb
    return extract(LN/'fit.py',('cols_for','cols','labels','names','classes','params','fit','pred'),dict(np=np,lgb=lgb,x=a['x'],y=a['y'],w=a['w'],on=a['on'],bar=a['barrier']))
def fit_ln15(a,head):
    e=ln15_context(a);return e['fit'](head,len(a))
def fit_ln16_periods(periods,head):
    import lightgbm as lgb
    z=np.concatenate([a[::8] for a in periods]);e=extract(LN/'grid_fit.py',('names','cols','params'),dict(np=np,a=z));c=e['cols'][head];return lgb.train(e['params'],lgb.Dataset(z['x'][:,c],label=z['y'],weight=z['w']),num_boost_round=12)
def fit_ln16(a,head):return fit_ln16_periods([a],head)
def fit_r1(a,destination):
    import lightgbm as lgb
    dst=Path(destination);dst.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'train.bin';a.tofile(p)
        e=extract(R1/'pipeline.py',('fit','export'),dict(np=np,lgb=lgb,TRAIN=a.dtype,MODELS={'LN04_R1':'struct','LN12_R1':'geom'}));return e['fit']([p],dst,False)
def fit_fusion(oof,y,w,kind,decision,trained_through,destination):
    """Execute original nonlinear specialist/hybrid loop, only on explicit
    out-of-fit predictions. The caller must supply actual training provenance."""
    import torch
    oof=np.asarray(oof,'f4');y=np.asarray(y,'i4');w=np.asarray(w,'i4');decision=np.asarray(decision);trained_through=np.asarray(trained_through)
    if oof.shape!=(len(y),7) or w.shape!=y.shape or decision.shape!=y.shape or trained_through.shape!=y.shape or np.any(trained_through>=decision) or np.any(np.diff(decision)<0) or not np.isfinite(oof).all():raise ValueError('strict out-of-fit chronology required')
    if kind not in ('specialists','hybrid'):raise ValueError('original fusion variant required')
    dst=Path(destination);dst.mkdir(parents=True,exist_ok=False)
    loop=next(n for n in ast.parse((LN/'fit.py').read_text()).body if isinstance(n,ast.For) and ast.unparse(n.target)=='(kind, ix)')
    torch.set_num_threads(4);torch.manual_seed(20261126)
    env=dict(np=np,torch=torch,P=dst,oof=oof,y=y,w=w,ends=[0,0],kind=kind,ix=list(range(2,7)) if kind=='specialists' else list(range(7)))
    exec(compile(ast.Module(body=loop.body,type_ignores=[]),str(LN/'fit.py'),'exec'),env);return dst/(kind+'.npz')
def mix(a):
    a=np.asarray(a,'u8').copy();a^=a>>30;a*=np.uint64(0xbf58476d1ce4e5b9);a^=a>>27;a*=np.uint64(0x94d049bb133111eb);a^=a>>31;return a
def clocks(q,refs):
    t=q['t'];last=np.flatnonzero(np.r_[t[:-1]!=t[1:],False]);grid=t[last]//250;last=last[np.r_[True,grid[1:]!=grid[:-1]]];f=last+1;tt=refs[:,2];ix=fx=0;y=[];on=[]
    for j in f:
        while ix+1<len(tt) and abs(int(tt[ix+1])-int(t[j]))<=abs(int(tt[ix])-int(t[j])):ix+=1
        while fx<len(tt) and tt[fx]<t[j-1]+1001:fx+=1
        y.append((1 if refs[ix,4]>0 else 2) if abs(int(tt[ix])-int(t[j]))<=1000 else 0);on.append(int(fx<len(tt) and tt[fx]<=t[j-1]+5000))
    y=np.asarray(y,'i4');w=np.where(y,4,64);on=np.asarray(on,'i4');m=np.searchsorted(t,t[f]+5000,'right');keep=(mix(t[last].astype('u8')^f.astype('u8'))%w.astype('u8')==0)&(m<len(t));return last[keep],f[keep],m[keep],y[keep],w[keep],on[keep]
def refs_for(c,q,cutoff,b):
    e=c.outcomes;idx=np.arange(len(c.rows));s=c.side;f=c.fill;t=q['t'];a=e[idx,0,s,0]
    if b==0:keep=(a[:,7]>0)&(a[:,8]<cutoff);side=s;exit_=a[:,10];mt=a[:,8]
    else:
        z=e[:,b,:,2];value=z[:,:,9] if b==1 else -z[:,:,9];side=value.argmax(1);keep=(z[:,:,7]>0).all(1)&(z[:,:,8]<cutoff).all(1)&(value.max(1)>0)&(value[:,0]!=value[:,1]);exit_=z[idx,side,10];mt=z[:,:,8].max(1)
    r=np.column_stack([c.rows[keep],f[keep],t[f[keep]],t[exit_[keep]],np.where(side[keep]==0,1,-1)]).astype('i8');assert len(r) and np.all(np.diff(r[:,2])>=0);return r,mt[keep]
class LNBookBatch:
    def __init__(self,book,a,g,r,meta):
        self.book=book;self.ln15=a;self.ln16=g;self.r1=r;self.meta=meta
    def train_ln15(self,head):return fit_ln15(self.ln15,head)
    def train_ln16(self,head):return fit_ln16(self.ln16,head)
    def train_r1(self,destination):return fit_r1(self.r1,destination)
    def train_fusion(self,oof,y,w,kind,decision,trained_through,destination):
        return fit_fusion(oof,y,w,kind,decision,trained_through,destination)

def validate(c,quotes,cutoff,out,on_book=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);full=np.memmap(quotes,Q,'r');q=full[:cutoff];receipt={'cutoff':cutoff,'source_quotes_sha256':sha(quotes),'fit_executed':False,'books':{},'source_sha256':{str(x.relative_to(ROOT)):sha(x) for x in [LN/'scanner.cpp',LN/'grid.cpp',LN/'fit.py',LN/'grid_fit.py',R1/'rebuild.cpp',R1/'pipeline.py']}}
    with tempfile.TemporaryDirectory() as td:
        td=Path(td);bins={}
        for tag,p in [('ln15',LN/'scanner.cpp'),('ln16',LN/'grid.cpp'),('r1',R1/'rebuild.cpp')]:
            bins[tag]=td/tag;subprocess.run(['g++','-O3','-std=c++17','-fopenmp',str(p),'-lz','-o',str(bins[tag])],check=True,capture_output=True)
        q.tofile(td/'quotes.bin')
        with gzip.open(td/'quotes.csv.gz','wt',compresslevel=1) as h:
            h.write('time,time_msc,bid,ask\n')
            for i in range(0,len(q),100000):
                z=q[i:i+100000];np.savetxt(h,np.c_[z['t']//1000,z['t'],z['b']/100.,z['a']/100.],fmt=['%d','%d','%.2f','%.2f'],delimiter=',')
        for b,name in enumerate(BOOKS):
            refs,mt=refs_for(c,full,cutoff,b);np.savetxt(td/'targets',refs,fmt='%d');logs={}
            for tag,exe in bins.items():
                with open(td/('out'+tag),'wb') as h:res=subprocess.run([str(exe),str(td/('quotes.bin' if tag=='r1' else 'quotes.csv.gz')),'train',str(td/'targets')],stdout=h,stderr=subprocess.PIPE,check=True)
                logs[tag]=res.stderr.decode().strip()
            a=np.fromfile(td/'outln15',D(320));g=np.fromfile(td/'outln16',D(416));r=np.fromfile(td/'outr1',DR)
            assert len(a)==len(g) and all(np.array_equal(a[k],g[k]) for k in ('y','w','on','barrier')) and np.array_equal(a['x'],g['x'][:,:320])
            clock,f,m,y,w,on=clocks(q,refs);assert len(clock)==len(a),(name,len(clock),len(a));assert np.array_equal(y,a['y']) and np.array_equal(w,a['w']) and np.array_equal(on,a['on'])
            ok=q['t'][f]+36000<q['t'][-1];a=a[ok];g=g[ok];clock=clock[ok];f=f[ok];m=m[ok];assert np.all(clock<m) and np.all(m<cutoff)
            j=np.searchsorted(q['t'],r['fill'],'left');k=np.searchsorted(q['t'],r['t'],'right')-1;ok=r['fill']+36000<q['t'][-1];r=r[ok];j=j[ok];k=k[ok];assert np.all(j==k+1) and np.all(q['t'][j]==r['fill'])
            assert np.isfinite(a['x']).all() and np.isfinite(g['x']).all() and np.isfinite(r['struct']).all() and np.isfinite(r['geom']).all();env=ln15_context(a);heads=[]
            for i,h in enumerate(env['names']):
                ids=np.flatnonzero(a['y']>0)[::2] if i==2 else np.arange(len(a))[::8];labels=np.asarray(env['labels'][i])[ids];assert len(ids) and len(np.unique(labels))==(3 if env['classes'][i]==3 else 2),(name,h,np.unique(labels));inspect.signature(fit_ln15).bind(a,i);heads.append(dict(head=h,rows=len(ids),width=len(env['cols'][i]),classes=np.unique(labels).tolist()))
            gg=extract(LN/'grid_fit.py',('names','cols','params'),dict(np=np,a=g));assert set(g['y'][::8])=={0,1,2}
            for i,h in enumerate(gg['names']):inspect.signature(fit_ln16).bind(g,i);heads.append(dict(head=h,rows=len(g[::8]),width=len(gg['cols'][i]),classes=[0,1,2]))
            assert set(r['y'])=={0,1,2};inspect.signature(fit_r1).bind(r,out/'UNEXECUTED');heads.extend([dict(head='LN04_R1',rows=len(r),width=360),dict(head='LN12_R1',rows=len(r),width=112)])
            for kind in ('specialists','hybrid'):inspect.signature(fit_fusion).bind(None,None,None,kind,None,None,out/'UNEXECUTED')
            # All future reference-event labels are eligible only after the explicit
            # completed training frontier. A barrier clock alone is not a full
            # virtual reference-label clock. Recreate each chronological split.
            batch=LNBookBatch(name,a,g,r,{'frontier':cutoff,'reference_events':refs,'reference_maturity':mt,'ln15_clock':clock,'r1_clock':k})
            for method,args in [(batch.train_ln15,(0,)),(batch.train_ln16,(0,)),(batch.train_r1,(out/'UNEXECUTED',)),(batch.train_fusion,(None,None,None,'specialists',None,None,out/'UNEXECUTED'))]:inspect.signature(method).bind(*args)
            if on_book is not None:on_book(batch)
            np.savez_compressed(out/(name+'_reference_contract.npz'),training_frontier=cutoff,refs=refs,ref_maturity=mt,ln15_clock=clock,ln15_fill=f,ln15_barrier_maturity=m,ln15_labels=np.column_stack([a[k] for k in ('y','w','on','barrier')]),r1_clock=k,r1_fill=j,r1_labels=np.column_stack([r[x] for x in ('y','w')]))
            receipt['books'][name]=dict(reference_events=len(refs),matured_reference_sides=np.bincount((refs[:,4]<0).astype('i4'),minlength=2).tolist(),ln15_rows=len(a),ln16_rows=len(g),r1_rows=len(r),exact_shared_ln_coordinates=len(a)*320,bindings=heads,forward_only_fusion_callables=['specialists','hybrid'],scanner_logs=logs);print(name,len(refs),len(a),len(r),flush=True)
    e=c.outcomes;ready=(e[...,7]>0)&(e[...,8]<cutoff);counts=[int((ready[:,t,:,:,None,None]&ready[:,r,None,None,:,:]).sum()) for t,r in EDGES];receipt['native_pair_counts']=counts;assert min(counts)>0
    receipt['label_contract']='reference-event imitation domain; independent original market barrier head; book-specific reference identity; all labels admitted only at explicit matured training frontier, regenerate for each OOF split';receipt['registered_tree_heads']=sum(len(b['bindings']) for b in receipt['books'].values());receipt['registered_fusion_callables']=6;(out/'receipt.json').write_text(json.dumps(receipt,indent=2));return receipt
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('bank');p.add_argument('native');p.add_argument('quotes');p.add_argument('output');p.add_argument('--cutoff',type=int);a=p.parse_args();c=NativeTraining(a.bank,a.native);print(json.dumps(validate(c,a.quotes,a.cutoff or c.cutoff,a.output),indent=2))
