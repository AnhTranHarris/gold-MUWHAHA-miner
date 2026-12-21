"""Scalar source-event kernels; preserve separate frozen heads and exact references."""
from pathlib import Path
from collections import Counter
import ctypes as C, os
import numpy as np
P=C.c_void_p;I=C.c_int;ptr=lambda x:x.ctypes.data
D=Path(__file__).resolve().parent
class Heads:
    def __init__(self,ns,check=False):
        self.check=check;self.work=Counter();self.lib=C.CDLL(str(D/'packet.so'))
        for name,n in [('v5_sequence_pack',4),('v5_basis_pack',2),('v5_local_pack',4),('v6_feature_pack',5),('v7_feature_pack',4),('v8_feature_pack',5),('v10_basis_input',5),('v10_basis_pack',2),('v11_analog_normalize',1)]:
            f=getattr(self.lib,name);f.argtypes=[P]*n;f.restype=I
        self.basis_key=None;self.basis_value=None
        self.v5(ns['v5']);self.local(ns['lc']);self.v6(ns['v6']);self.v7(ns['v7']);self.v8(ns['v8']);self.v10(ns['v10']);self.v11(ns['v11'])
    def audit(self,k,a,b):
        if a.shape!=b.shape or a.dtype!=b.dtype or not np.array_equal(a,b,equal_nan=True):
            a=np.asarray(a);b=np.asarray(b);bad=np.flatnonzero(a.ravel()!=b.ravel())
            i=int(bad[0]) if len(bad) else -1
            raise RuntimeError(f'{k}: exact packet mismatch at {i}, {a.ravel()[i]} vs {b.ravel()[i]}, dtype {a.dtype}/{b.dtype}')
        self.work[k+'_checked']+=1
    def basis(self,raw):
        key=raw.tobytes()
        if key==self.basis_key:
            self.work['v5_shared_basis']+=1;return self.basis_value
        z=np.empty((1,19),'f8');assert self.lib.v5_basis_pack(ptr(raw),ptr(z))
        self.basis_key=key;self.basis_value=z;self.work['v5_native_basis']+=1;return z
    def v5(self,v):
        cols=np.ascontiguousarray(v.cols,'i4');feats=v.feats
        def feature(r,seq,i):
            if len(i)!=1 or seq.shape!=(1,210):return feats(r,seq,i)
            x=np.ascontiguousarray(r['x'][int(i[0])],'f4');out=np.empty((1,342),'f4')
            assert self.lib.v5_sequence_pack(ptr(x),ptr(seq),ptr(cols),ptr(out))
            if self.check:self.audit('v5_sequence',out,feats(r,seq,i))
            self.work['v5_sequence']+=1;return out
        v.feats=feature
        # Fixed experts and thresholds are immutable, never rebuilt per quote.
        au=v.au;scope=v.score.__globals__;ref=v.authority
        ew=np.array([e.coef_[0,0] for e in au['experts']]);eb=np.array([e.intercept_[0] for e in au['experts']])
        th=np.array([list(v.selection['thresholds'][k].values()) for k in v.names])
        assert th.shape==(12,4)
        def authority(X,raw,meta,y,valid):
            if len(raw)!=1:return ref(X,raw,meta,y,valid)
            a=v.unpack(raw,meta,y,valid);z=self.basis(raw);p=raw[0,:5];op=raw[0,6:8];ctx=raw[:,21:29]
            scaled=np.clip(au['scaler'].transform(z),-6,6);c=np.clip(au['ctxscale'].transform(ctx),-5,5)
            inter=np.column_stack([scaled,c,(scaled[:,:,None]*c[:,None,:4]).reshape(1,-1)])
            pstatic=au['fit']['Static_fusion'].predict_proba(scaled)[0,1];pctx=au['fit']['Context_authority'].predict_proba(inter)[0,1]
            pr=1/(1+np.exp(-np.clip(z*ew+eb,-40,40)))
            vol=np.digitize(ctx[:,0],au['volcuts']);tr=np.where(ctx[:,1]<-au['trendcut'],0,np.where(ctx[:,1]>au['trendcut'],2,1));group=(a['hour']//4)*9+vol*3+tr
            ok=valid[:,1]&(a['t']-a['dt']<=2000);ex=(y[:,:,1]>0).sum(1)==1
            pad=scope['online'](pr,a['t'],a['dt'],ok,ex,y[:,1,1]>0,group)[0]
            prob=np.array([raw[0,5],p[0],p[1],p[2],.5*p[0]+.25*p[1]+.25*p[2],pstatic,pctx,pad,.5*pctx+.5*pad])
            dirs=(prob>.5).astype('i4');extra=dirs[[6,8,4]];dirs=np.r_[dirs,extra]
            opp=np.empty(12,'f8');opp[:9]=op[dirs[0]];opp[9:]=.6*op[extra]+.4*p[3+extra]
            out=np.empty((1,492),'f8');o=out[0];o[:342]=X[0];o[342:372]=raw[0];o[372:391]=z[0];o[391:410]=pr[0];o[410]=group[0];o[411:420]=prob;o[420:432]=dirs;o[432:444]=opp;o[444:]=(opp[:,None]>=th).ravel()
            if self.check:self.audit('v5_authority',out,ref(X,raw,meta,y,valid))
            self.work['v5_authority']+=1;return out
        v.authority=authority
    def local(self,v):
        ref=v.calculate;cols=np.ascontiguousarray(v.seqcols,'i4');th=np.array(list(v.th.values()));assert len(th)==4
        def calculate(raw,seq,meta,y,valid):
            if len(raw)!=1:return ref(raw,seq,meta,y,valid)
            z=self.basis(raw);f=np.empty((1,105),'f8');f[:,:19]=z;f[:,19:27]=raw[:,21:29];f[:,27:]=seq[:,cols]
            X=np.empty((1,106),'f8');X[0,0]=1;X[:,1:]=np.clip(v.sc.transform(f),-5,5)
            g=v.groups.predict(X[:,1:]);globalp=X@v.w;p=X@v.local[int(g[0])]
            p2=v.online(p,meta[:,1],meta[:,0],valid[:,1]&(meta[:,1]-meta[:,0]<=2000),v.targets(y),g)
            prob=v.au['fit']['Static_fusion'].predict_proba(np.clip(v.au['scaler'].transform(z),-6,6))[0,1]
            side=int(raw[0,5]>.5);opp=raw[0,6+side]
            def delta(p):return .65*(p[0,2]-p[0,0])+.35*(p[0,3]-p[0,1])
            d2=delta(p2);out=np.empty((1,129),'f8');o=out[0];o[:106]=X[0];o[106]=g[0];o[107:111]=globalp[0];o[111:115]=p[0];o[115:119]=p2[0];o[119:124]=[side,delta(globalp)>0,delta(p)>0,d2>0,d2+.35*(prob-.5)>0];o[124]=opp;o[125:]=opp>=th
            if self.check:self.audit('v5_local',out,ref(raw,seq,meta,y,valid))
            self.work['v5_local']+=1;self.work['v5_empty_cluster_products_avoided']+=31;return out
        v.calculate=calculate
    def v6(self,v):
        ref=v.calculate
        dc=np.array([0,1,6,7,12,13,76,77,80,81,130,131,134,135,166,167])
        qc=np.array([a+b for a in (0,35,175) for b in (0,3,5,6,8,11)])
        scale=np.array([8,2,1,1,20,1,1,5])
        def calculate(raw,x,q,d):
            if len(raw)!=1:return ref(raw,x,q,d)
            raw=np.ascontiguousarray(raw,'f8');x=np.ascontiguousarray(x,'f4');q=np.ascontiguousarray(q,'f4');d=np.ascontiguousarray(d,'f4')
            features=np.empty((1,389),'f4');assert self.lib.v6_feature_pack(ptr(raw),ptr(x),ptr(q),ptr(d),ptr(features))
            stream=np.clip(np.nan_to_num(np.column_stack([2*raw[:,5]-1,2*raw[:,:3]-1,raw[:,7]-raw[:,6],np.tanh(raw[:,8+np.array([0,1,2,6,9,10,11])]),np.tanh(raw[:,21:29]/scale),np.tanh(d[:,dc]),q[:,qc]]),nan=0,posinf=0,neginf=0),-1,1).astype('f4')
            z=v.f['transform'](features,v.h['scaler']);models=v.h['models'];aa=[z@models[f'a{k}'] for k in (0,1)];p=np.zeros((1,12),'f4');p[:,0]=raw[:,5];p[:,1:3]=raw[:,6:8];p[:,3:5]=np.clip(np.column_stack([u[:,0] for u in aa]),.01,.99);p[:,5:7]=np.column_stack([u[:,1] for u in aa]);p[:,7:9]=np.clip(np.column_stack([z@models[f'v{k}'] for k in (0,1)]),.01,.99);p[:,9]=v.au['fit']['Static_fusion'].predict_proba(np.clip(v.au['scaler'].transform(self.basis(raw)),-6,6))[:,1];p[:,10:12]=raw[:,:2]
            vol=int(np.digitize(raw[0,21],v.au['volcuts']));t=raw[0,22];tr=0 if t< -v.au['trendcut'] else 2 if t>v.au['trendcut'] else 1
            hour=int(raw[0,29]);g=np.zeros((1,5),'i4');g[0,1]=1+(hour//4)*9+vol*3+tr
            g[0,2]=55+v.h['clusters'].predict(z[:,1:111])[0]
            g[0,3]=119+vol*16+int(p[0,0]>.5)*8+int(p[0,9]>.5)*4+int(p[0,10]>.5)*2+int(p[0,11]>.5)
            g[0,4]=167+(hour//4)*16+int(p[0,0]>.5)*8+int(p[0,3]>p[0,4])*4+int(p[0,5]>p[0,6])*2+int(p[0,7]>p[0,8]);assert g.max()<263
            out=np.ascontiguousarray(np.column_stack((features,stream,p,g)),dtype='f8')
            if self.check:self.audit('v6_packet',out,ref(raw,x,q,d))
            self.work['v6_packet']+=1;self.work['v6_duplicate_scaler_avoided']+=1;return out
        v.calculate=calculate
    def v7(self,v):
        ref=v.calculate
        def calculate(raw,v6,geo):
            if len(raw)!=1:return ref(raw,v6,geo)
            x=np.empty((1,278),'f4');assert self.lib.v7_feature_pack(ptr(raw),ptr(v6),ptr(geo),ptr(x))
            o=v6[:,460:524].astype('f4').reshape(16,4);p=np.zeros((1,14),'f4');s=int(o[10,0] if o[10,0]>=0 else o[10,1]>0)
            for k in (0,1):
                c,sc,mod=v.h[f'actual{k}'];z=mod.predict(v.f['basis'](x[:,c],sc));p[:,k]=np.clip(z[:,0],.01,.99);p[:,2+k]=z[:,1]
                c,sc,mod=v.h[f'perfect{k}'];p[:,4+k]=np.clip(mod.predict(v.f['basis'](x[:,c],sc)),.01,.99)
            sc,mod=v.h[f'contrast{s}'];p[:,6:8]=mod.predict(v.f['basis'](x,sc));p[:,8:10]=np.column_stack([m.booster_.predict(x,num_threads=1) for m in v.h[f'tree{s}']]);p[:,10:14]=o[[10,6,14,11],1]
            b=v.b;idx,w=v.members['memberships'](x,b['sc'],b['km']);local=(b['masses'][idx]*w[:,:,None,None]).sum(1);g=b['glob'];q=np.zeros((1,14),'f4');bs=int(o[8,0] if o[8,0]>=0 else o[8,1]>0)
            for k in (0,1):
                z=local[:,k,:];q[:,k]=(z[:,1]+50*g[k,1]/g[k,0])/(z[:,0]+50);q[:,2+k]=(z[:,2]+50*g[k,2]/g[k,0])/(z[:,0]+50);q[:,4+k]=(z[:,4]+80*g[k,4]/g[k,3])/(z[:,3]+80)
            q[:,8:10]=np.column_stack([m.booster_.predict(x,num_threads=1) for m in b['mods'][bs]])
            q[:,6]=q[:,1-bs]-q[:,bs];q[:,7]=q[:,3-bs]-q[:,2+bs];q[:,10:14]=o[[8,10,14,11],1]
            order=np.argsort(idx,axis=1);idx=np.take_along_axis(idx,order,1);w=np.take_along_axis(w,order,1)
            out=np.ascontiguousarray(np.column_stack((x,p,q,idx,w)),dtype='f8')
            if self.check:self.audit('v7_packet',out,ref(raw,v6,geo))
            self.work['v7_native_packet']+=1;return out
        v.calculate=calculate
    def v8(self,v):
        ref=v.calculate;cols=np.ascontiguousarray(v.cols,'i4')
        def calculate(m,v6,v7,geo):
            if len(v6)!=1:return ref(m,v6,v7,geo)
            m=int(m);X=np.empty((2,187),'f4');assert self.lib.v8_feature_pack(ptr(v6),ptr(v7),ptr(geo),ptr(cols),ptr(X))
            p=v6[:,443:455].astype('f4');parents=v7[:,314:410].astype('f4').reshape(24,4);out=[]
            for mode in (0,1):
                b=parents[12*mode+3];s=int(b[0] if b[0]>=0 else b[1]>0);ss=np.array([s],'i4');x=X[mode:mode+1]
                z=v.phi(x);pred=v.heads(x,ss,v.H[mode,m]);rob=(z@v.R[mode,m]['buy' if s==0 else 'sell']).astype('f4')
                rs=np.column_stack((.55*rob[:,0]+.45*rob[:,1]+.10*rob[:,2],.45*rob[:,0]+.35*rob[:,1]+.15*rob[:,2]+.20*rob[:,3]))
                if m==1:scores=[b[1],b[1]];sides=[b[0],b[0]];th=np.zeros(2)
                else:
                    a=(z@v.O[mode,m]).reshape(1,2,4);win=np.clip(a[:,:,0],0,1);u=a[:,:,1];r=np.clip(a[:,:,2],0,1);worst=a[:,:,3];q=.50*win+.30*r+.10*np.tanh(u)+.10*np.tanh(worst)
                    sd=int(q[0,1]>q[0,0]) if abs(q[0,1]-q[0,0])>.045 else s
                    # Retain array dtype semantics of the original two score expressions.
                    scores=[(.60*p[:,1+s]+.40*q[:,s])[0],(.35*p[:,1+sd]+.65*q[:,sd])[0]];sides=[s,sd];th=v.th[mode,m]
                out.append(np.column_stack((x,pred,rob,rs,np.array([scores[0]]),np.array([scores[1]]),np.array([sides[0]]),np.array([sides[1]]),th[None,:])))
            result=np.ascontiguousarray(np.column_stack((*out,np.full(1,m),np.full(1,m>1))),dtype='f8')
            if self.check:self.audit('v8_packet',result,ref(m,v6,v7,geo))
            self.work['v8_native_packet']+=1;self.work['v8_distinct_opportunity_projection']+=2;return result
        v.calculate=calculate
    def v10(self,v):
        ref=v.static;denlib=C.CDLL(os.environ["TL_EVIDENCE_LIB"])
        den=denlib.density_tail;den.argtypes=[P,C.c_int64,I,P];den.restype=I
        def static(m,rows,parent,X,V9,geo,density=None):
            if len(X)!=1:return ref(m,rows,parent,X,V9,geo,density)
            if density is None:
                density=np.empty((1,4),'f4');dt=rows['dt'];assert den(ptr(dt),dt.strides[0],len(dt),ptr(density))
            inputs=np.empty((2,178),'f4');zall=np.empty((2,393),'f4')
            assert self.lib.v10_basis_input(ptr(X),ptr(geo),ptr(V9),ptr(density),ptr(inputs))
            np.tanh(inputs,out=inputs);assert self.lib.v10_basis_pack(ptr(inputs),ptr(zall))
            cov=np.full(1,.87,'f4') if m==1 else v.C[m].predict(geo[:,60:94],num_threads=1).astype('f4');out=[]
            for mode in (0,1):
                b=np.zeros(1,dtype=[('side','<i4'),('score','<f4')]);b['side']=parent[-1,2*mode];b['score']=parent[-1,2*mode+1];base=np.where(b['side']>=0,b['side'],b['score']>0).astype('i1')
                z=zall[mode:mode+1];w,wa,wv=v.W[mode,m];rank=v.R[mode,m]
                rn=z@w;ra=z@wa;rv=z@wv;raw=np.column_stack([rn,ra,rv]);rankp=np.tanh(z@rank)
                p=np.zeros(1,'f4');xx=np.column_stack([z[:,1:179],geo[:,60:94]]).astype('f4')
                if m>1:p[:]=v.H[mode,m][int(base[0])].predict(xx,num_threads=1)
                # Full-model and sliced native projection have separate BLAS
                # reduction contracts; retain both, share actual/virtual/rank.
                h=(z@w[:,:16]).reshape(1,2,8);g=z@w[:,16:]
                h[:,:,:3]=np.minimum.accumulate(np.clip(h[:,:,:3],0,1),axis=2);h[:,:,3:5]=np.clip(h[:,:,3:5],0,1);h[:,:,5]=np.clip(h[:,:,5],0,1);h[:,:,7]=np.clip(h[:,:,7],0,1)
                actual=ra.reshape(1,2,2);pr=h[:,:,0];op=rows['p'][-1:,1:3]
                tail=.35*pr+.20*h[:,:,1]+.15*h[:,:,2]+.12*h[:,:,3]+.10*h[:,:,4]+.08*h[:,:,5]
                cash=.30*pr+.20*h[:,:,1]+.16*h[:,:,2]+.16*h[:,:,3]+.12*np.tanh(h[:,:,6])+.06*h[:,:,7]
                adv=.5*(pr[:,1]-pr[:,0])+.25*np.tanh(h[:,1,6]-h[:,0,6])+.15*(actual[:,1,0]-actual[:,0,0])+.10*(rv[:,1]-rv[:,0]);d=.70*np.tanh(b['score']*3)+.30*adv
                joint=.50*tail+.35*cash+.15*np.clip(actual[:,:,0],0,1)
                g0=np.tanh(np.maximum(0,g[:,0]));g1=np.tanh(g[:,1:3])
                def pack(val,weight):return np.column_stack([(1-weight)*op+weight*val,pr,d,g0,g1]).astype('f4')
                t,c,j,k=pack(tail,.32),pack(cash,.32),pack(joint,.32),pack(joint,.25)
                packs=[t,c,t,t,j,j,j,j,k]
                for i in range(5):
                    s=(j if i in (1,3,4) else c).copy();sc=s[:,:2]
                    if i in (0,1):sc*=.80+.20*cov[:,None]
                    elif i==2:sc+=.10*rankp
                    else:sc[:]=sc*(.82+.18*cov[:,None])+.075*rankp
                    packs.append(s)
                s=c.copy();s[:,:2]*=.8+.2*cov[:,None];packs.append(s)
                th=v.th[mode,m];out.append(np.column_stack([z,raw,rankp,cov,p,*packs,th[None,:],v.c['flip'](base,p,th[14:16]),v.c['flip'](base,p,th[16:18])]))
            result=np.column_stack((geo,density,*out))
            if self.check:self.audit('v10_packet',result,ref(m,rows,parent,X,V9,geo,density))
            self.work['v10_native_packet']+=1;self.work['v10_projection_products_avoided']+=6;return result
        v.static=static
    def v11(self,v):
        if getattr(v.analog,"compact",False):
            from static_owner import install
            install(v,self.check);return
        ref=v.static;analog=v.analog.pred
        # The two analog libraries are genuinely different. Never pool them.
        def static(*args):
            memo={}
            def pred(q,fit):
                if len(q)!=1:return analog(q,fit)
                x,y,d,temp=fit
                if memo.get('q') is not q:memo.update(q=q,norm=(q*q).sum(1)[:,None])
                else:self.work['v11_query_norm_reused']+=1
                dist=np.maximum(0,memo['norm']+d[None,:]-2*q@x.T)
                w=np.exp(-np.minimum(80,(dist-dist.min(1)[:,None])/temp)).astype('f4');a=w@y
                assert a.dtype==np.float32 and a.flags.c_contiguous and self.lib.v11_analog_normalize(ptr(a))
                z=(a[:,:6],a[:,6:12][:,[0,3,1,4,2,5]],a[:,12:14])
                if self.check:
                    for got,want in zip(z,analog(q,fit)):self.audit('v11_analog',got,want)
                self.work['v11_analog_distinct']+=1;return z
            v.analog.pred=pred
            try:return ref(*args)
            finally:v.analog.pred=analog
        v.static=static
