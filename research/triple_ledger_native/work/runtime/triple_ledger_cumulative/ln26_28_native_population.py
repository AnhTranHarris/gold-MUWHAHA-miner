"""Native admission-journal populations for original LN26–28 learners.
No fit or authority changes. Original target roles cannot be inferred from ordinal.
"""
import numpy as np
from ln27_28_competing_learning import packet, side_hit, occurrence, nearest_labels, source_functions
from ln26_29_connection import func


def window(j,b,lo,hi):
    """Observed complete interval with the existing 32s book-maturity contract.
    Generalizes the journal's +/-5s coverage to the original LN28 future windows.
    """
    lo=np.asarray(lo,'i8');hi=np.asarray(hi,'i8');q=j.q['t'];z=j.books[b]
    a=np.searchsorted(j.times,lo,'left');c=np.searchsorted(j.times,hi,'right')
    bad=np.r_[0,np.cumsum(z['state']==-2)];known=(lo<=hi)&(lo>=q[0])&(hi+32000<j.cutoff)&(bad[a]==bad[c]);ready=hi+32000
    gaps=np.r_[0,np.cumsum(np.diff(q)>2000)];l=np.maximum(0,np.searchsorted(q,lo,'right')-1);r=np.minimum(len(q)-1,np.searchsorted(q,hi,'left'));known&=gaps[l]==gaps[r]
    for i in np.flatnonzero(known):
        if c[i]>a[i]:ready[i]=max(ready[i],z['ready'][a[i]:c[i]].max())
    k=np.searchsorted(q,ready,'right');known&=k<len(q);ready=q[np.minimum(k,len(q)-1)];known&=ready<j.cutoff
    return known,np.where(known,ready,-1)


def matched(j,b,t,f):
    y,_,k,r=j.labels(b,t,f)
    return y,k,r


def replace(p,y,k,r):
    return packet(p['X'],p['decision_ms'],p['fill_ms'],y,k,r)


def role_negative(p,hit,k,r,weighted=False):
    # If no target of this side exists, neither original role can be positive.
    # A positive target without genuine original leg metadata remains unknown.
    v=replace(p,np.zeros(len(hit),'i1'),k&~hit,r)
    if weighted:v['weight']=np.ones(len(hit),'f4')
    return v


def ln26(receiver,b):
    j=receiver.journal;c=receiver.c;ref=j.references(b);r=c['r'];t=r['t'];f=r['fill'];s=r['side'];p=receiver.labels(ref,None,complete=False,frontier=j.cutoff)
    y,k,rd=matched(j,b,t,f);ix=np.arange(len(t));si=(s==-1).astype(int);hit=y[ix,si];known=k[ix,si];ready=rd[ix,si];tim=y.any(1);tk=k.all(1);tr=rd.max(1)
    for name in ('pooled','direction',*(f'expert{i}' for i in range(6))):
        key=('base',name);mask=known.copy()
        if name=='direction':mask&=tk&tim
        elif name.startswith('expert'):mask&=r['X'][:,int(name[6:])]>0
        p[key]=replace(p[key],hit,mask,np.maximum(ready,tr) if name=='direction' else ready)
    p['base','timing']=replace(p['base','timing'],tim,tk,tr);p['full','pooled']=replace(p['full','pooled'],hit,known,ready)
    # Exact future_label on observed positives. A negative requires every
    # candidate inside the original 1500ms window to be known, and source coverage.
    w=func('LN26','research.py','future_label',jit=True)(t,(hit&known).astype('i1')).astype(bool)
    lo=np.searchsorted(t,t,'right');hi=np.searchsorted(t,t+1500,'right');wk,wr=window(j,b,t,t+2500)
    for i in np.flatnonzero(wk):
        if hi[i]>lo[i]:
            sl=slice(lo[i],hi[i]);pos=hit[sl]&known[sl]
            if w[i]:wr[i]=max(wr[i],ready[sl][pos].min())
            elif not known[sl].all():wk[i]=False
            else:wr[i]=max(wr[i],ready[sl].max())
    p['base','wait']=replace(p['base','wait'],w,wk,wr)
    for group,name in receiver.heads:
        if group not in ('rank','full') or name=='pooled':continue
        i=int(name.rsplit('_',1)[1]);mask=known if i<0 else known&(r['X'][:,i]>0)
        p[group,name]=role_negative(p[group,name],hit,mask,ready,group=='full')
    return p


def union_complete(j,b,refs,policies):
    # Reuse existing LN29 matching-component completeness; original one-to-one
    # LN27 match is still the label producer.
    from ln29_expert_learning_connection import baseline_union
    return baseline_union({'baseline_policies':policies},refs,j,b)


def ln2728(receiver,b):
    j=receiver.journal;c=receiver.c;ref=j.references(b);a,p=receiver.labels(ref,None,complete=False,frontier=j.cutoff);f=c['clock'];t=f['t'];ft=f['fill'];y,_,idx=nearest_labels(ft,ref,None);_,k,r=matched(j,b,t,ft);known=k.all(1);ready=r.max(1);pos=y>0
    a['direct']=replace(a['direct'],y,known,ready);a['arrival']=replace(a['arrival'],pos,known,ready);a['direction']=replace(a['direction'],y==1,known&pos,ready);a['role']=replace(a['role'],np.zeros(len(y),'i1'),np.zeros(len(y),bool),ready)
    pt,pf,ps,_=c['parent'];h,uk,ur=union_complete(j,b,ref,[(pt,pf,ps)])
    ni=np.maximum(idx,0);nov=np.where(pos&~h[ni],y,0) if len(ref) else np.zeros(len(y),'i1');nk=known&(~pos|uk[ni]) if len(ref) else known.copy();nr=np.maximum(ready,np.where(pos,ur[ni],-1)) if len(ref) else ready
    ci=c['context_indices'];a['context_joint']=replace(a['context_joint'],y[ci],known[ci],ready[ci]);a['context_novel']=replace(a['context_novel'],nov[ci],nk[ci]&(nr[ci]<j.cutoff),nr[ci])
    yy,kk,rr=matched(j,b,pt,pf);si=(ps==-1).astype(int);i=np.arange(len(pf));hit=yy[i,si];pk=kk[i,si];pr=rr[i,si]
    for name in ('parent_reliability','context_parent'):a[name]=replace(a[name],hit,pk,pr)
    h,uk,ur=union_complete(j,b,ref,c['incumbents'][:4]);v=c['compete'];tt=v['t'];ff=v['f'];yy,kk,rr=matched(j,b,tt,ff)
    wait,_=occurrence(tt,ref,tt+2000,tt+8000);wk,wr=window(j,b,tt+2000,tt+8000)
    start=np.maximum(tt+1000,ff+1001);im,_=occurrence(tt,ref,start,tt+3500);imk,imr=window(j,b,start,tt+3500)
    # Empty imminent interval is deterministically negative, after the original horizon.
    empty=start>tt+3500;ek,er=window(j,b,tt,tt+3500);imk=np.where(empty,ek,imk);imr=np.where(empty,er,imr)
    for si,side in enumerate((1,-1)):
        d=p[side];hit,ids=side_hit(ff,ref,side);assert np.array_equal(hit,yy[:,si]);known=kk[:,si];ready=rr[:,si];ii=np.maximum(ids,0)
        nov=hit&~h[ii] if len(ref) else np.zeros(len(hit),bool);nk=known&(~hit|uk[ii]) if len(ref) else known.copy();nr=np.maximum(ready,np.where(hit,ur[ii],-1)) if len(ref) else ready
        d['correct']=replace(d['correct'],hit,known,ready);d['novel']=replace(d['novel'],nov,nk&(nr<j.cutoff),nr);d['wait']=replace(d['wait'],wait,wk,wr);d['imminent']=replace(d['imminent'],im,imk,imr)
        for name in ('first','subsequent'):d[name]=role_negative(d[name],hit,known,ready)
    return a,p
