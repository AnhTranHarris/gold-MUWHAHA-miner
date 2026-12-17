"""R145 original competing-admission calibration. Preserve the original full
candidate universe, frozen renewal distributions, seven candidate quantiles,
three-slot capacity, and original four grade constraints. No new fit.
"""
import ast, ctypes as C, json, subprocess
from pathlib import Path
import numpy as np,pandas as pd
from v9_source import load
from r132_source_connection import ROOT, RAW, QT, pins, require, decode, sha
from v12_book_inputs import ro
SRC=ROOT/'original_v21';V20=ROOT/'original_v20'

class R145Source:
    def __init__(self,raw=RAW):
        self.raw=Path(raw);self.pins=pins(SRC/'SHA256SUMS');self.rawpins=pins(SRC/'RAW_QUOTES.sha256');self.v20pins=pins(V20/'SHA256SUMS');self.scores=load(SRC/'renewal_research.py',{'scores'})['scores'];self.metrics=load(V20/'research.py',{'metrics'})['metrics'];self.router=C.CDLL(str(ROOT/'v20_router.so'));self.router.route.argtypes=[C.c_int]+[C.c_void_p]*7;self.router.route.restype=None
        main=next(x for x in ast.parse((SRC/'renewal_research.py').read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='main');sel=next(x for x in ast.walk(main) if isinstance(x,ast.FunctionDef) and x.name=='select');sel.args.args.extend([ast.arg(arg='mode'),ast.arg(arg='prev')]);scope={'np':np};exec(compile(ast.fix_missing_locations(ast.Module(body=[sel],type_ignores=[])),str(SRC/'renewal_research.py'),'exec'),scope);self.select=scope['select']
    def archived_prior(self,m):
        if m<1: return None
        f=SRC/f'renewal_pred{m}.npz';require(f,self.pins[f.name]);return dict(np.load(f,allow_pickle=False))
    def threshold(self,m,mode,typ=0):
        if m not in range(1,10) or mode not in (0,1) or typ not in (0,1):raise ValueError('source month/schedule')
        # Original renewal source only starts history at month 2.
        prev=self.archived_prior(m-1) if m>=3 else None
        v=self.select(typ,mode,prev);f=SRC/f'renewal_calibration_{m}.csv';require(f,self.pins[f.name]);a=pd.read_csv(f);r=a[(a.schedule==mode)&(a.model==('R145_full_compete' if typ==0 else 'R146_wait'))];assert len(r)==1;np.testing.assert_equal(v,r.buy.iloc[0]);return v
    def route(self,q,d,el,offer):
        n=d.shape[1];o=np.empty(n,'i1');st=np.empty(n,'i1');v=[np.ascontiguousarray(d,'i4'),np.ascontiguousarray(q['t']),np.ascontiguousarray(offer,'i1'),np.ascontiguousarray(el,'u1'),np.ones(d.shape,'f4'),o,st];self.router.route(n,*[x.ctypes.data for x in v]);return o,st
    def offer(self,parent,score,eligible,th):
        c=parent.copy();quality=score.max(1);direction=score.argmax(1);mask=(parent<0)&(quality>th)&eligible;c[mask]=direction[mask];out=np.full((3,len(c)),-1,'i1');out[0]=c;return out
    def grid(self,q,d,el,y,v,parent,score,m,mode):
        # Original quantile grid and four grade deltas; no threshold invention.
        n=len(parent);assert d.shape==el.shape==(3,n) and y.shape==(3,n,2) and v.shape==(3,n) and score.shape==(n,2)
        b=np.full((3,n),-1,'i1');b[0]=parent;o,st=self.route(q,d,el,b);np.testing.assert_array_equal(o,parent);baseline=self.metrics(None,parent,q,d,y,v,o,st,mode,'parent',m);pool=score.max(1)[(parent<0)&(el[0]>0)];thresholds=np.quantile(pool,[.95,.98,.99,.995,.999,.9995,.9999]);stats=np.empty((7,4),'i8')
        for k,t in enumerate(thresholds):
            a0,b0=self.route(q,d,el,self.offer(parent,score,el[0]>0,t));r=self.metrics(None,parent,q,d,y,v,a0,b0,mode,'grid',m);stats[k]=[r['trades']-baseline['trades'],r['wins']-baseline['wins'],r['net_cents']-baseline['net_cents'],r['wins']*baseline['trades']-baseline['wins']*r['trades']]
        return thresholds,stats
    def restore(self,m,scratch):
        scratch=Path(scratch);scratch.mkdir(parents=True,exist_ok=True);raw=self.raw/f'month{m:02}.bin';require(raw,self.rawpins[raw.name]);q=np.memmap(raw,QT,'r');pfile=V20/f'packed{m}.npz';require(pfile,self.v20pins[pfile.name]);a=np.load(pfile,allow_pickle=False);f=a['f'];d=np.vstack([f-1,f-1+a['delta'].astype('i4')]);p=np.column_stack([decode(a,f'{mode}_parent')[0] for mode in (0,1)]);j=np.flatnonzero((p>=0).any(1));a.close();pf=SRC/f'renewal_pred{m}.npz';prev=self.archived_prior(m);np.testing.assert_array_equal(prev['p'],p[j]);df=SRC/f'renewal_decisions{m}.npz';require(df,self.pins[df.name]);dec=np.load(df,allow_pickle=False);np.testing.assert_array_equal(dec['f'],f[j]);n=len(f)
        # Frozen original renewal state table, no fresh Monte-Carlo fitting.
        if m>=2:
            tf=SRC/f'renewal_table{m}.npz';require(tf,self.pins[tf.name]);t=np.load(tf,allow_pickle=False);state=t['state'];ws=t['waitstate'];tab=t['table'];assert len(state)==len(ws)==n;score=self.scores(tab.mean(0))[state];np.testing.assert_array_equal(score[j],prev['sc'][:,2]);t.close()
        else:score=np.zeros((n,2),'f4');state=np.zeros(n,'u2');ws=state.copy()
        # Original audit computes independent 30-second reference labels.
        audit=scratch/'audit'
        if not audit.exists():subprocess.run(['g++','-O3','-std=c++17',str(V20/'audit.cpp'),'-o',str(audit)],check=True)
        fills=scratch/f'fills{m}.bin';labels=scratch/f'labels{m}.bin';f.astype('i4').tofile(fills);subprocess.run([str(audit),str(raw),str(fills),str(labels)],check=True,stdout=subprocess.DEVNULL);lab=np.fromfile(labels,'i4').reshape(-1,3);assert len(lab)==n;v0=lab[:,0]>0;y0=lab[:,1:];np.testing.assert_array_equal(v0[j],prev['v']);np.testing.assert_array_equal(y0[j][v0[j]],prev['y'][v0[j]])
        el=np.zeros((3,n),'u1');el[0]=q['t'][f]-q['t'][f-1]<=2000;ix=np.minimum(d[1]+1,len(q)-1);el[1]=(d[1]+1<len(q))&(q['t'][ix]-q['t'][d[1]]<=2000)&(q['t'][d[1]]-q['t'][d[0]]<=2000);y=np.zeros((3,n,2),'i4');y[0]=y0;v=np.zeros((3,n),bool);v[0]=v0;receipt=[]
        for mode in (0,1):
            th=self.threshold(m,mode);o,st=self.route(q,d,el,self.offer(p[:,mode],score,el[0]>0,th));expected=np.full(n,-1,'i1');stage=np.full(n,-1,'i1');key=f'{mode}_R145_full_compete';expected[dec[key+'_i']]=dec[key+'_s'];stage[dec[key+'_i']]=dec[key+'_k'];np.testing.assert_array_equal(o,expected);np.testing.assert_array_equal(st,stage)
            if m>=2:
                thresholds,stats=self.grid(q,d,el,y,v,p[:,mode],score,m,mode);np.testing.assert_allclose(thresholds,prev['thresholds'][mode,0],rtol=0,atol=1e-12);np.testing.assert_array_equal(stats,prev['stats'][mode,0])
            receipt.append(dict(schedule=mode,threshold=str(th),original_route_count=int((o>=0).sum()),new_candidates=int(((p[:,mode]<0)&(o>=0)).sum()),calibration_grid_rows=7 if m>=2 else 0))
        dec.close();return dict(month=m,quotes=len(q),anchors=n,source_parent_union=len(j),source_valid=int(v0.sum()),schedules=receipt,fit_called=False,raw_sha256=self.rawpins[raw.name],source_pack_sha256=self.v20pins[pfile.name],prior_sha256=self.pins[pf.name])
