"""Original V17 history/HTF training arrays from a maturity-gated recipient read; never fit."""
import numpy as np
from v17_source import OriginalV17,WIDTH,POLICIES,TARGETS

def received_inputs(ref,read,cnt,h,b,s,cut,q,ptr):
    m=np.empty(8,'i8');x=np.empty(WIDTH,'f8');o=np.empty(POLICIES,'i4');y=np.empty(3,'i4');p=np.empty(2,'i4');tg=np.empty(TARGETS,'f8');rows=[]
    for k in range(cnt(h,b,s,-2,0)):
        if read(h,b,s,-2,0,k,cut,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg)):
            d,f,teacher,ready,pop,mask,month,_=map(int,m);rows.append((d,f,teacher,ready,pop,month,x.copy(),y.copy(),p.copy(),tg.copy()))
    assert rows and len(set(r[5] for r in rows))==1
    a=dict(dt=np.array([q[r[0]]['t'] for r in rows],'i8'),t=np.array([q[r[1]]['t'] for r in rows],'i8'),f=np.array([r[1] for r in rows],'i4'),pop=np.array([r[4] for r in rows],'i4'),x=np.array([r[6][:156] for r in rows],'f4'),y=np.array([r[7] for r in rows],'i4'),p=np.array([r[8] for r in rows],'i1'))
    reg=np.array([r[6][156:240] for r in rows],'f4');branch=np.array([r[9] for r in rows],'f8');eligible=(a['dt']<a['dt'][-1]-125000)&(a['t']-a['dt']<=2000);assert all(r[2]>=0 and r[3]>=0 for r,e in zip(rows,eligible) if e);assert np.isfinite(branch[eligible]).all()
    # Noneligible branch fields must be defined for original masks but never enter fitting arrays.
    branch=np.nan_to_num(branch,nan=-1);m=rows[0][5];out=[]
    for mode in (0,1):
        v=a['y'][:,0]>0;Y=a['y'][:,1:3].astype('f4');w=v[:,None]&(Y>0);known=np.where(v[:,None],Y,0)/100;co=branch[:,mode*6:mode*6+4].astype('f4');st=branch[:,mode*6+4].astype('i4');own=branch[:,mode*6+5].astype('i1');p=a['p'][:,mode].copy();b0=ref.r['history'](a,p,own,co,st,m,mode)[s];g0=ref.g['hist'](a,reg,p,mode,m)[s]
        # The bounded fixture is smaller than each original stratified sampling cap.
        ix=np.concatenate([np.flatnonzero(eligible&(a['pop']==k)) for k in range(4)]);ac=np.flatnonzero(eligible&(own==s));vi=np.flatnonzero(eligible&(own>=0)&v&(Y.max(1)>0)&(Y[:,0]!=Y[:,1]));br=np.concatenate([np.flatnonzero(eligible&(st>=0)&(a['pop']==k)) for k in range(4)]);tar=np.column_stack([w[ix,s],known[ix,s],w[ix,s].astype('f4')-w[ix,1-s],np.clip(known[ix,s]-known[ix,1-s],-10,10),w[ix,s]&~w[ix,1-s],v[ix]&(Y[ix,s]>20)]).astype('f4');gain=np.column_stack([known[br,s]-co[br,0]/100,w[br,s].astype('f4')-co[br,1],1-co[br,2],(~v[br]).astype('f4')-co[br,3]]).astype('f4');assert max(map(len,(ix,ac,vi,br)))<5000
        basis=ref.r['basis'];b1=(basis(a,s,ix),tar,basis(a,s,ac),np.column_stack([w[ac,s],known[ac,s]]).astype('f4'),basis(a,s,vi),(Y[vi].argmax(1)==s).astype('f4')[:,None],ref.r['statefeat'](basis(a,s,br),st[br]),gain)
        known=np.where(v[:,None],a['y'][:,1:3],0)/100;ac=np.flatnonzero(eligible&(p==s));vi=np.flatnonzero(eligible&(p>=0)&v&(Y.max(1)>0)&(Y[:,0]!=Y[:,1]));pa=np.flatnonzero(eligible&(p==1-s)&v);tar=np.column_stack([w[ix,s],np.clip(known[ix,s],-5,20),w[ix,s]&~w[ix,1-s],v[ix]&(Y[ix,s]>20)]).astype('f4');diff=np.column_stack([w[pa,s].astype('f4')-w[pa,1-s],np.clip(known[pa,s]-known[pa,1-s],-10,10)]).astype('f4');hx=ref.g['hx'];g1=(hx(a,s,ix,reg),tar,hx(a,s,ac,reg),np.column_stack([w[ac,s],np.clip(known[ac,s],-5,20)]).astype('f4'),hx(a,s,vi,reg),(Y[vi].argmax(1)==s).astype('f4')[:,None],hx(a,s,pa,reg),diff)
        for x,z in zip((*b0,*g0),(*b1,*g1)):np.testing.assert_array_equal(x,z)
        out.append(dict(book=b,side=s,schedule=mode,eligible=int(eligible.sum()),structural_shapes=[list(x.shape) for x in b0],regime_shapes=[list(x.shape) for x in g0],coordinates=int(sum(x.size for x in (*b0,*g0))),fit_called=False))
    return out
