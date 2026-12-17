"""Original V12 independent-population sampling and prior windows, connection only.
Historical selected reference peaks are NOT account settlements. New strict-book
histories are separate. Bind original callable arguments without executing a fit.
"""
from pathlib import Path
from dataclasses import dataclass
import inspect,io,zipfile
import numpy as np
from v9_source import ROW,load
from v12_source import OriginalV12,ROOT
from r66_r68_connection import QT,digest
from v12_book_inputs import ro
from scipy.linalg import solve
E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True)

class OriginalSampling:
    def __init__(self):
        self.probe_rng=np.random.default_rng(5728);self.path_rng=np.random.default_rng(6301);self.next_month=1
    def take(self,month,valid,g,t,end,parents):
        if month!=self.next_month:raise ValueError('chronological source months starting January required')
        eligible=(valid>0)&(t+32000<end)
        def group_sample(rng,cap):
            a=[rng.choice(j,min(len(j),cap),False) for k in range(4) if len(j:=np.flatnonzero(eligible&(g==k)))]
            return np.concatenate(a).astype('i4') if a else np.empty(0,'i4')
        probe=group_sample(self.probe_rng,18000);books=[]
        for base in parents:
            j=np.flatnonzero(eligible&(base>=0));books.append(self.probe_rng.choice(j,min(len(j),24000),False).astype('i4'))
        path=group_sample(self.path_rng,14000);self.next_month+=1
        return dict(probe=probe,path=path,book0=books[0],book1=books[1])

@dataclass(frozen=True)
class ReferenceMonth:
    month:int;end:int;f:np.ndarray;dt:np.ndarray;t:np.ndarray;ready:np.ndarray;g:np.ndarray;y:np.ndarray;valid:np.ndarray;parents:tuple;selected:dict;native_n:int

class ArchivePopulation:
    def __init__(self,source_dir,raw_dir,derived_dir,v11_archive):
        self.source=Path(source_dir);self.raw=Path(raw_dir);self.derived=Path(derived_dir);self.arc_path=Path(v11_archive)
        self.pins={Path(p).name:h for h,p in (x.split() for x in (ROOT/'original_v12/DEPENDENCIES.sha256').read_text().splitlines())}
        if digest(self.arc_path)!=self.pins['AOVL30_v11_trajectory_opportunity_research.zip']:raise ValueError('original V11 archive identity')
        self.arc=zipfile.ZipFile(self.arc_path);self.sampling=OriginalSampling();self.months={};self.provenance={}
        self.decode=load(ROOT/'original_v12/research.py',{'decode'})['decode'];self.source_math=OriginalV12();self.fit=load(ROOT/'original_v12/research.py',{'fit'},dict(solve=solve))['fit']
    def load_month(self,m):
        qpath=self.raw/f'month{m:02}.bin';ep=self.source/f'e{m}.events';npth=self.source/f'n{m}.bin';paths=[qpath,ep,npth,self.source/f'e{m}.native',self.source/f'e{m}.features']
        hashes={p.name:digest(p) for p in paths}
        for p in paths:
            if p!=npth and hashes[p.name]!=self.pins[p.name]:raise ValueError(f'original source hash {p}')
        q=np.memmap(qpath,QT,'r');a=np.fromfile(npth,ROW);e=np.fromfile(ep,E);n=len(a);ne=len(e)
        f=np.r_[a['f'],e['f']];dt=np.r_[a['dt'],e['dt']];t=np.r_[a['t'],e['t']];g=np.r_[np.zeros(n,'i4'),e['reason']];y=np.concatenate([a['y'],e['y']]);v=np.r_[a['valid'],e['valid']]
        if len(np.unique(f))!=len(f) or not np.array_equal(q['t'][f-1],dt) or not np.array_equal(q['t'][f],t):raise ValueError('source fill identity')
        parents=[]
        for mode in (0,1):
            fn=f'competitive_decisions_{mode}_{m}.npz' if mode==0 else f'event_decisions_{mode}_{m}.npz';name='R55_polarity' if mode==0 else 'R51_quality'
            with np.load(io.BytesIO(self.arc.read('AOVL30_v11/'+fn)),allow_pickle=False) as z:base=np.r_[self.decode(z,name+'_native',n),self.decode(z,name+'_event',ne)]
            with np.load(io.BytesIO(self.arc.read('AOVL30_v11/'+('R55_balanced_actual.npz' if mode==0 else 'R51_broad_actual.npz'))),allow_pickle=False) as z:rows=z['rows'];rows=rows[rows['month']==m]
            for pop,r in ((0,a),(1,e)):
                b=rows[rows['population']==pop];b=b[np.argsort(b['candidate'])];sub=base[:n] if pop==0 else base[n:];j=np.flatnonzero(sub>=0)
                for key,want in [('candidate',j),('entry_ordinal',r['f'][j]),('decision_ms',r['dt'][j]),('entry_ms',r['t'][j]),('side',sub[j]),('valid',r['valid'][j])]:np.testing.assert_array_equal(b[key],want)
                k=b['valid']>0;np.testing.assert_array_equal(b['net_cents'][k],r['y'][j[k],sub[j[k]]])
            parents.append(ro(base))
        end=int(dt.max());ready=np.searchsorted(q['t'],t+32000,side='left');sel=self.sampling.take(m,v,g,t,end,parents)
        for ids in sel.values():
            if len(ids) and (np.any(ready[ids]>=len(q)) or np.any(q['t'][ready[ids]]>end)):raise ValueError('source sample maturity not witnessed by month end')
        self.months[m]=ReferenceMonth(m,end,*map(ro,(f,dt,t,ready,g,y,v)),tuple(parents),{k:ro(z) for k,z in sel.items()},n);self.provenance[m]=hashes
        return self.months[m]
    def windows(self,query_month,query_ms):
        if not 2<=query_month<=10:raise ValueError('original prior month range')
        m=tuple(self.months[k] for k in range(max(1,query_month-4),query_month))
        if any(x.end>=query_ms for x in m):raise ValueError('reference source month not prior to query')
        return m
    def labels(self,m,ids):
        r=self.months[m];n=r.native_n;a=np.memmap(self.derived/f'path{m}.native','i4','r').reshape(-1,2,6);b=np.memmap(self.derived/f'path{m}.event','i4','r').reshape(-1,2,6)
        if len(a)!=n or len(a)+len(b)!=len(r.f):raise ValueError('original path population')
        out=np.empty((len(ids),2,6),'i4');k=ids<n;out[k]=a[ids[k]];out[~k]=b[ids[~k]-n];return out
    def basis(self,m,ids,side):
        r=self.months[m];n=r.native_n;d=self.derived if m==1 else self.source
        a=np.memmap(d/f'dc{m}.native','f4','r').reshape(-1,2,80);b=np.memmap(d/f'dc{m}.event','f4','r').reshape(-1,2,80);c=np.memmap(self.source/f'e{m}.native','f4','r').reshape(-1,60);e=np.memmap(self.source/f'e{m}.features','f4','r').reshape(-1,60)
        if len(a)!=n or len(c)!=n or len(b)!=len(e) or len(a)+len(b)!=len(r.f):raise ValueError('source feature population')
        dc=np.empty((len(ids),2,80),'f4');x=np.empty((len(ids),60),'f4');k=ids<n;dc[k]=a[ids[k]];dc[~k]=b[ids[~k]-n];x[k]=c[ids[k]];x[~k]=e[ids[~k]-n];z=self.source_math.r['basis'](dc,x,r.g[ids],side)
        if z.shape!=(len(ids),161) or not np.isfinite(z).all():raise ValueError('source exact basis')
        return z
    def original_fit_inputs(self,query_month,query_ms,mode,side):
        """Original historical *reference* jobs. No source row relabeled as Actual."""
        h=self.windows(query_month,query_ms);fit=inspect.signature(self.fit)
        def arrays(key):
            ids=[r.selected[key] for r in h];X=np.concatenate([self.basis(r.month,j,side) for r,j in zip(h,ids)]);Y=np.concatenate([r.y[j] for r,j in zip(h,ids)]);G=np.concatenate([r.g[j] for r,j in zip(h,ids)]);return ids,X,Y,G
        jobs={};_,X,Y,G=arrays('probe');jobs['probe']=fit.bind(X,self.source_math.r['targ'](Y,side),reg=100.)
        for k in range(4):
            i=G==k
            if i.sum()>500:jobs[f'local_{k}']=fit.bind(X[i],self.source_math.r['targ'](Y[i],side),reg=180.)
        ids,X,Y,G=arrays('book'+str(mode));S=np.concatenate([r.parents[mode][j] for r,j in zip(h,ids)]);k=S==side;ay=Y[k,side];jobs['reference_selected']=fit.bind(X[k],np.column_stack([ay>0,np.arcsinh(ay/100.),ay>20]).astype('f4'),reg=200.)
        k=(Y.max(1)>0)&(Y[:,0]!=Y[:,1]);jobs['reference_unique']=fit.bind(X[k],(Y[k].argmax(1)==side).astype('f4'),reg=200.)
        ids,X,Y,G=arrays('path');L=np.concatenate([self.labels(r.month,j) for r,j in zip(h,ids)]);jobs['path']=fit.bind(X,self.source_math.p['target'](Y,L,side),reg=150.);k=(Y>0).sum(1)==1;jobs['exclusive']=fit.bind(X[k],(Y[k,side]>0).astype('f4'),reg=180.)
        return jobs
