"""Original LN30 learner preparation on matured native book populations.
Frozen source-reference inference remains separate. No lgb.train invocation.
Source sampling arithmetic is preserved; the native eligibility mask is additive.
A bounded journal is not a complete historical fold or training authorization.
"""
import ast,inspect
import numpy as np,lightgbm as lgb
from ln26_29_connection import R,func
DAY=86400000
NEAR=func('LN30','research.py','near');ASSIGN=func('LN30','research.py','assign',jit=True)

def cfg(file,fn,var):
    tree=ast.parse((R/'LN30'/file).read_text());f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==fn)
    node=next(n.value for n in ast.walk(f) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==var for t in n.targets) and isinstance(n.value,ast.Call))
    return {k.arg:ast.literal_eval(k.value) for k in node.keywords if k.arg!='objective' or isinstance(k.value,ast.Constant)}

def binding(x,y,w,params,rounds,ready,group=None,**extra):
    x=np.asarray(x,'f4');y=np.asarray(y);ready=np.asarray(ready,'i8');assert len(x)==len(y)==len(ready)
    if w is not None:assert len(w)==len(y)
    if group is not None:assert sum(group)==len(y)
    ds=lgb.Dataset(x,label=y,weight=w,group=group) if len(y) else None
    return dict(features=x,labels=y,weights=w,maturity=ready,groups=group,params=params,rounds=rounds,callable=lgb.train,arguments=inspect.signature(lgb.train).bind(params,ds,num_boost_round=rounds) if ds is not None else None,fit_allowed=False,**extra)

def pairs(r,b,cut):
    z=r.books[b];a=z['refs'];t,f=r.t,r.f;known=z['known'].all(1)&(z['ready'].max(1)<cut);ready=z['ready'].max(1)
    if not len(a):return None
    k,dist=NEAR(f,a);u=ASSIGN(f,a);return a,t,f,known,ready,k,dist,u

def sameside(f,a,sign):
    z=np.flatnonzero(a[:,4]==sign)
    if not len(z):return np.full(len(f),-1,'i8'),np.full(len(f),np.iinfo('i8').max,'i8')
    k,d=NEAR(f,a[z]);return z[k],d

def top(q,mask,p):
    return q>=np.quantile(q[mask],p) if mask.any() else np.zeros(len(q),bool)

def day(t,f,n,res,eq=True):
    v=(t//DAY%n==res)&(f//DAY%n==res) if eq else (t//DAY%n!=res)&(f//DAY%n!=res)
    return v&(t%DAY>=5000)&(f%DAY<DAY-5000)

def rank_groups(x,a,t,f,known,ready,k,dist,u,fit,chosen=None):
    gi=np.flatnonzero(fit&((dist<=4000)|(u>=0))) if chosen is None else np.flatnonzero(fit&(dist<=4000)&np.isin(k,chosen));gid=np.where(u[gi]>=0,u[gi],k[gi]) if chosen is None else k[gi];order=np.argsort(gid,kind='stable');gi=gi[order];gid=gid[order];good=[];sizes=[]
    if len(gi):
        for l,h in zip(np.r_[0,np.flatnonzero(gid[1:]!=gid[:-1])+1],np.r_[np.flatnonzero(gid[1:]!=gid[:-1])+1,len(gi)]):
            zz=gi[l:h];j=gid[l]
            if len(zz)<2 or not np.any(u[zz]==j) or not known[zz].all():continue
            good.extend(zz.tolist());sizes.append(len(zz)*2)
    gi=np.asarray(good,'i8');gid=np.where(u[gi]>=0,u[gi],k[gi]) if chosen is None else k[gi];xx=np.empty((len(gi)*2,x.shape[-1]),'f4');yy=np.zeros(len(gi)*2,'i1')
    for j,s in enumerate((1,-1)):
        xx[j::2]=x[gi,j];yy[j::2]=np.where(a[gid,4]==s,np.where(u[gi]==gid,2,np.where(abs(f[gi]-a[gid,2])<=1000,1,0)),0)
    return xx,yy,np.repeat(ready[gi],2),sizes

def mil_objective(gid,w):
    pos=gid>=0;pi=np.flatnonzero(pos);_,groups=np.unique(gid[pos],return_inverse=True);groups=groups.astype('i4');ng=int(groups.max())+1 if len(groups) else 0
    tree=ast.parse((R/'LN30'/'mil.py').read_text());train=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='train');node=next(n for n in train.body if isinstance(n,ast.FunctionDef) and n.name=='objective');env=dict(np=np,WW=w,pi=pi,groups=groups,ng=ng);exec(compile(ast.Module(body=[node],type_ignores=[]),str(R/'LN30'/'mil.py'),'exec'),env);return env['objective']

def prepare(r,b,cut,rng=None,prior=None):
    """Prepare source-specific learner inputs; preserve unknown/cutoff masks.
    Pass persistent RNGs per original learner across ordered months for a full fold.
    The result retains original reference-forecast dependencies, not a fitted new bank.
    """
    if b not in r.books:return {}
    z=pairs(r,b,cut)
    if z is None:return {}
    a,t,f,known,ready,k,dist,u=z;c=r.c;out={};calprior,shadowprior=r.prior_features(b,prior) if prior is not None else (None,None);calx=r.calx if calprior is None else calprior;shadow=r.shadow if shadowprior is None else shadowprior;rng=rng or {n:np.random.default_rng(s) for n,s in [('sequence',3030),('mil',3034),('calibration',3044),('shadow',3046),('trajectory',3045),('base',3001),('economic',3043)]}
    pp,_=c.asof(t,c.ft,c.p);op,_=c.asof(t,c.ot,c.op);mx=np.maximum(pp.max((1,2)),op.max(1));counts=np.bincount(k[dist<=1000],minlength=len(a))
    # Exact source day masks and weights. Unknown native windows are never negatives.
    if r.month>=5:
        fit=day(t,f,10,0);pr=np.where(u>=0,1.,np.where(dist<=4000,.55,np.where(top(mx,fit,.94),.35,.015)));i=np.flatnonzero(fit&known&(rng['sequence'].random(len(t))<pr));base=cfg('sequence.py','fitseq','base')
        xx=[];yy=[];ww=[];rr=[]
        for j,s in enumerate((1,-1)):
            h=(dist[i]<=1000)&(a[k[i],4]==s);xx.append(r.seq[i,j]);yy.append(h.astype('i1'));ww.append((1/pr[i]*np.where(h,1/np.maximum(counts[k[i]],1),1)).astype('f4'));rr.append(ready[i])
        out['sequence_global']=binding(np.concatenate(xx),np.concatenate(yy),np.concatenate(ww),dict(base,objective='binary'),64,np.concatenate(rr))
        x,y,rd,g=rank_groups(r.seq,a,t,f,known,ready,k,dist,u,fit);out['sequence_rank']=binding(x,y,None,dict(base,objective='lambdarank',metric='ndcg',label_gain=[0,1,3]),64,rd,g)
    fit=day(t,f,5,0,False);best=top(mx,fit,.95);X=[];G=[];Wg=[];Rd=[]
    for j,s in enumerate((1,-1)):
        gid,d=sameside(f,a,s);pos=d<=1000;bad=np.unique(gid[pos&~known]);complete=~np.isin(gid,bad)|~pos;pr=np.where(pos,1.,np.where(dist<=4000,.16,np.where(best,.07,.004)));i=np.flatnonzero(fit&known&complete&(rng['mil'].random(len(t))<pr));X.append(r.mil[i,j]);G.append(np.where(pos[i],gid[i]+1000000*r.month,-1));Wg.append((1/pr[i]).astype('f4'));Rd.append(ready[i])
    x=np.concatenate(X);g=np.concatenate(G);w=np.concatenate(Wg);rd=np.concatenate(Rd);p=cfg('mil.py','train','p');p['objective']=mil_objective(g,w)
    out['mil']=binding(x,(g>=0).astype('i1'),None,p,80,rd,bag_ids=g,sample_weights=w,requires_complete_bags=True)
    if r.month>=5:
        fit=day(t,f,5,1);mp,ep=(r.milscore,r.old) if calprior is None else (np.asarray(prior['calibration']['mil']),np.asarray(prior['calibration']['expert']));best=top(np.maximum(mp.max(1),ep.max(1)),fit,.85);X=[];Y=[];Wg=[];Rd=[]
        for j,s in enumerate((1,-1)):
            gid,d=sameside(f,a,s);h=d<=1000;cnt=np.bincount(gid[h],minlength=len(a));pr=np.where(h,1.,np.where(dist<=4000,.45,np.where(best,.20,.012)));i=np.flatnonzero(fit&known&(rng['calibration'].random(len(t))<pr));X.append(calx[i,j]);Y.append(h[i].astype('i1'));Wg.append((1/pr[i]*np.where(h[i],1/np.maximum(cnt[np.maximum(gid[i],0)],1),1)).astype('f4'));Rd.append(ready[i])
        x=np.concatenate(X);y=np.concatenate(Y);w=np.concatenate(Wg);rd=np.concatenate(Rd);p=cfg('calibration.py','fit','b')
        for ph in (0,1):out[f'calibration_phase{ph}']=binding(x if ph else x[:,:-2],y,w,p,64,rd,requires_book_specific_prior_forecasts=calprior is None)
    fit=day(t,f,5,0,False);best=top(pp.max((1,2)),fit,.94);X=[];Y=[];Wg=[];Rd=[]
    for j,s in enumerate((1,-1)):
        gid,d=sameside(f,a,s);h=d<=1000;cnt=np.bincount(gid[h],minlength=len(a));pr=np.where(h,.45,np.where(dist<=4000,.12,np.where(best,.06,.004)));i=np.flatnonzero(fit&known&(rng['shadow'].random(len(t))<pr));X.append(shadow[i,j]);Y.append(h[i].astype('i1'));Wg.append((1/pr[i]*np.where(h[i],1/np.maximum(cnt[np.maximum(gid[i],0)],1),1)).astype('f4'));Rd.append(ready[i])
    x=np.concatenate(X);y=np.concatenate(Y);w=np.concatenate(Wg);rd=np.concatenate(Rd);p=cfg('shadow_state.py','fit','params')
    for st in (0,1):out[f'shadow_{st}']=binding(x if st else x[:,:15],y,w,p,48,rd,requires_book_specific_prior_admissions=shadowprior is None)
    out.update(prepare_path_learners(r,b,cut,rng))
    # Do not confuse a masked bounded source population with a fully prepared fit.
    for v in out.values():
        v.update(book=b,complete_native_fold=False,reference_forecasts_only=True,fit_allowed=False)
        if v.get('requires_book_specific_prior_forecasts') or v.get('requires_book_specific_prior_admissions'):
            v['reference_arguments']=v['arguments'];v['arguments']=None
    return out


def prepare_path_learners(r,b,cut,rng):
    """Original independent 500ms trajectory and executable first-passage domain.
    The native observation mask is an eligibility guard, not a new market formula.
    Actual targets require the actual side and a sufficiently observed lifecycle.
    Virtual negative first touch is independently computed, never 1-profit probability.
    """
    a=r.books[b]['refs'];t,f=r.train_t,r.train_f;x=r.train_traj
    if not len(a):return {}
    y,near,known,ready=r.journal.labels(b,t,f);known=known.all(1)&(ready.max(1)<cut);ready=ready.max(1)
    u=ASSIGN(f,a);k,d=NEAR(f,a);mask=day(t,f,5,0,False);counts=np.bincount(k[d<=1000],minlength=len(a));pr=np.where(u>=0,.30,np.where(d<=4000,.10,.004));ix=np.flatnonzero(mask&known&(rng['trajectory'].random(len(t))<pr));X=[];Y=[];Wg=[];Rd=[]
    for j,s in enumerate((1,-1)):
        h=(d[ix]<=1000)&(a[k[ix],4]==s);X.append(x[ix,j]);Y.append(h.astype('i1'));Wg.append((1/pr[ix]*np.where(h,1/np.maximum(counts[k[ix]],1),1)).astype('f4'));Rd.append(ready[ix])
    p=cfg('trajectory_rank.py','fit','b');out={'trajectory_global':binding(np.concatenate(X),np.concatenate(Y),np.concatenate(Wg),dict(p,objective='binary'),60,np.concatenate(Rd))}
    chosen=np.unique(u[(u>=0)&mask]);chosen=rng['trajectory'].choice(chosen,min(2200,len(chosen)),replace=False);chosen.sort();xx,yy,rd,g=rank_groups(x,a,t,f,known,ready,k,d,u,mask,chosen=chosen)
    out['trajectory_rank']=binding(xx,yy,None,dict(p,objective='lambdarank',metric='ndcg',label_gain=[0,1,3]),60,rd,g)
    # Original economic sampling first uses the original fast source population, then its 30k cap.
    cal=func('LN30','research.py','cal',dict(DAY=DAY))(t,f);pr=np.where(u>=0,1.,np.where(d<=1000,.22,np.where(d<=4000,.14,.009)))
    i=np.flatnonzero(~cal&(t%DAY>=5000)&(f%DAY<DAY-5000)&(rng['base'].random(len(t))<pr)&known)
    # Original A/B/C/D fast learner inputs, sharing the source sample exactly.
    ii=i;fast=r.train_fast[ii];hit=d[ii]<=1000;mass=np.where(hit,1/np.maximum(counts[k[ii]],1),0).astype('f4');w=(1/pr[ii]).astype('f4');yy=np.where(u[ii]>=0,np.where(a[np.maximum(u[ii],0),4]>0,1,2),0).astype('i1')
    base=cfg('research.py','fit','base');out['unique']=binding(fast,yy,w,dict(base,objective='multiclass',num_class=3),80,ready[ii]);out['mass']=binding(fast,hit.astype('i1'),w*np.where(hit,mass,1),dict(base,objective='binary'),100,ready[ii]);sel=yy>0;out['direction']=binding(fast[sel],(yy[sel]==1).astype('i1'),None,dict(base,objective='binary',num_leaves=127,max_depth=11,min_data_in_leaf=25),120,ready[ii][sel])
    # The native admission journal does not establish original R9 leg identity.
    # Only the source-defined no-hit class is known; never fit a role bank on it alone.
    for n,fx,p0,rounds in [('role',r.train_role,cfg('role.py','fitrole','p'),60),('structural',r.train_struct,cfg('structural.py','fit_struct','p'),80)]:
        v=~hit;z=binding(fx[ii[v]],np.zeros(v.sum(),'i1'),w[v],p0,rounds,ready[ii][v],requires_original_leg_identity=True);z['arguments']=None;out[n]=z
    i=i[rng['economic'].choice(len(i),size=min(30000,len(i)),replace=False)]
    q=r.q;qt=np.ascontiguousarray(q['t']);qb=np.ascontiguousarray(q['b']);qa=np.ascontiguousarray(q['a']);fo=np.searchsorted(qt,f[i]);assert np.array_equal(qt[fo],f[i]);end=np.searchsorted(qt,f[i]+30000,'right')-1
    gaps=np.r_[0,np.cumsum(np.diff(qt)>2000)];eligible=(end>fo)&(qt[end]>=f[i]+29000)&(gaps[end]==gaps[fo])&(f[i]+30000<cut)
    paths=func('LN30','path_study.py','paths',jit=True);vals=[paths(qt,qb,qa,fo,np.full(len(fo),s,'i1')) for s in (1,-1)]
    eligible&=np.isfinite(vals[0]).all(1)&np.isfinite(vals[1]).all(1)
    p=cfg('economic.py','fit','base')
    actual={}
    if b==0:
        for rec in r.journal.records:
            i0,book,side=map(int,rec['identity'])
            if book==0:actual[(int(rec['fill']),side)]=(int(rec['exit']),int(rec['ready']))
    for j,sign in enumerate((1,-1)):
        v=eligible.copy()
        if b==0:
            v &= np.array([actual.get((int(k0),j),(-1,-1))[0]>=int(e0) and 0<=actual.get((int(k0),j),(-1,-1))[1]<len(q) and qt[actual.get((int(k0),j),(-1,-1))[1]]<cut for k0,e0 in zip(fo,end)],bool)
        lab=(vals[j][:,3]==(-1 if b==2 else 1)).astype('i1');rd=np.maximum(ready[i],qt[end]);out[f'economic_{"buy" if j==0 else "sell"}']=binding(r.train_fast[i[v]],lab[v],(1/pr[i[v]]).astype('f4'),p,40,rd[v],source_first_touch= -1 if b==2 else 1,actual_observation_censored=b==0)
    return out


def prepare_reference_role_fold(r,archive,month,*,rng,cutoff_ms,complete_candidates=False):
    """Original LN30 C/D five-class teachers on the pinned historical target universe.

    The archived `leg` is original R9 reference metadata, not a native ledger
    admission counter. No fit, live use, or identity transfer to any native book.
    A prefix is a diagnostic only; its mass counts cannot certify a whole fold.
    The caller owns the original 3001 RNG stream in original month order.
    """
    from ln27_28_competing_learning import source_reference
    if month != r.month:raise ValueError('LN30 source month mismatch')
    a,leg,pin=source_reference(archive,month)
    t=np.asarray(r.train_t,'i8');f=np.asarray(r.train_f,'i8')
    if len(t)!=len(f) or not len(t) or not np.all(t<f):raise ValueError('invalid original candidate clock')
    if not np.all(np.diff(t)>0):raise ValueError('original candidate order')
    if len(a)==0:raise ValueError('missing original role reference')
    if np.any(leg<1):raise ValueError('invalid archived role identity')
    u=ASSIGN(f,a);k,dist=NEAR(f,a);hit=dist<=1000
    pr=np.where(u>=0,1.,np.where(hit,.22,np.where(dist<=4000,.14,.009)))
    cal=func('LN30','research.py','cal',dict(DAY=DAY))(t,f)
    sampled=(~cal)&(t%DAY>=5000)&(f%DAY<DAY-5000)&(rng.random(len(t))<pr)
    # Do not release a matched target before its original exit or a negative
    # before the matching window has elapsed. Source reference evidence remains
    # offline and separate from native cash/outcomes.
    maturity=np.maximum(f+1000,np.where(hit,a[k,3],-1))
    ix=np.flatnonzero(sampled&(maturity<cutoff_ms))
    counts=np.bincount(k[hit],minlength=len(a))
    mass=np.where(hit[ix],1/np.maximum(counts[k[ix]],1),0).astype('f4')
    w=(1/pr[ix]).astype('f4')*np.where(hit[ix],mass,1)
    y=np.where(hit[ix],np.where(leg[k[ix]]==1,0,2)+np.where(a[k[ix],4]>0,1,2),0).astype('i1')
    out={}
    for name,features,fn,rounds in [('role',r.train_role,'fitrole',60),('structural',r.train_struct,'fit_struct',80)]:
        width=177 if name=='role' else 278
        assert features.shape==(len(t),width),(name,features.shape)
        z=binding(features[ix],y,w,cfg('role.py' if name=='role' else 'structural.py',fn,'p'),rounds,maturity[ix],reference_only=True,source_archive_sha256=pin,complete_candidate_population=bool(complete_candidates),native_book=None,source_role_identity=True,source_candidate_rows=len(t),source_target_rows=len(a))
        # Bind the exact original learner for future authorized training, but
        # never mark diagnostic prefixes ready or execute fitting.
        z['fit_ready']=False;z['sample_indices']=ix;z['original_reference_ids']=np.where(hit[ix],a[k[ix],0],-1);out[name]=z
    return out
