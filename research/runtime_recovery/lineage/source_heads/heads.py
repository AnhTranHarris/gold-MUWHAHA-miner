"""Scalar source-event kernels; preserve separate frozen heads and exact references."""
from pathlib import Path
from collections import Counter
import ctypes as C, os
import numpy as np
from fast_tree import FastTrees
P=C.c_void_p;I=C.c_int;ptr=lambda x:x.ctypes.data
D=Path(__file__).resolve().parent
class Heads:
    def __init__(self,ns,check=False):
        self.check=check;self.work=Counter();self.trees=FastTrees(check);self.lib=C.CDLL(str(D/'packet.so'))
        for name,n in [('v5_sequence_pack',4),('v5_basis_pack',2),('v5_local_pack',4),('v6_feature_pack',5),('v7_feature_pack',4),('v8_feature_pack',5),('v10_basis_input',5),('v10_basis_pack',2),('v11_analog_normalize',1),('v10_score_owner',10),('v6_score_owner',8),('v7_score_owner',9),('v8_score_owner',9),('v5_context_owner',3),('v5_authority_owner',7),('v5_local_owner',5)]:
            f=getattr(self.lib,name);f.argtypes=[P]*n;f.restype=I
        self.basis_key=None;self.basis_value=None;self.static_key=None;self.static_value=None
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
    def static_probability(self,raw,au,scaled=None):
        key=raw.tobytes()
        if key==self.static_key:
            self.work['v5_shared_static_prediction']+=1
            return self.static_value
        if scaled is None:scaled=np.clip(au['scaler'].transform(self.basis(raw)),-6,6)
        self.static_value=au['fit']['Static_fusion'].predict_proba(scaled)[0,1]
        self.static_key=key;self.work['v5_static_prediction']+=1
        return self.static_value
    def v5(self,v):
        cols=np.ascontiguousarray(v.cols,'i4');feats=v.feats
        def feature(r,seq,i):
            if len(i)!=1 or seq.shape!=(1,210):return feats(r,seq,i)
            x=np.ascontiguousarray(r['x'][int(i[0])],'f4');out=np.empty((1,342),'f4')
            assert self.lib.v5_sequence_pack(ptr(x),ptr(seq),ptr(cols),ptr(out))
            if self.check:self.audit('v5_sequence',out,feats(r,seq,i))
            self.work['v5_sequence']+=1;return out
        v.feats=feature
        # Native resident tree configuration replaces five repeated Booster
        # prediction setups; raw coordinates remain the archived arithmetic.
        original_raw=v.raw
        diffs=np.array([v.v4names.index(k) for k in v.oldnames],'i4')
        def raw(x,seq,v4,dt):
            if len(x)!=1:return original_raw(x,seq,v4,dt)
            X=np.empty((1,342),'f4');assert self.lib.v5_sequence_pack(ptr(x),ptr(seq),ptr(cols),ptr(X))
            out=np.empty((1,30),'f8')
            for j,k in enumerate(v.modelnames):out[0,j]=self.trees.predict(v.models[k].booster_,X)
            prob=v4[0,131:148];out[0,5]=np.float32(.2)*prob[14]+np.float32(.3)*prob[15]+np.float32(.5)*prob[16]
            out[0,6:8]=.15*prob[[0,7]]+.25*prob[[2,9]]+.35*prob[[3,10]]+.25*prob[[4,11]]
            out[0,8:21]=v4[0,149+2*diffs]-v4[0,148+2*diffs]
            d=x[0];e=np.expm1(np.minimum(d[66:70],25));vol=np.log1p(np.sqrt(e[0]+e[1]+e[2]+e[3]))
            trend=(d[144]+d[145])/(1+np.exp(d[158]/2));hour=(int(dt[0])//3600000)%24
            out[0,21:29]=[vol,np.clip(trend,-4,4),np.sin(hour*np.pi/12),np.cos(hour*np.pi/12),d[225],d[72],d[73],d[226]]
            out[0,29]=hour
            if self.check:
                a,b=original_raw(x,seq,v4,dt);self.audit('v5_raw_features',X,a);self.audit('v5_raw',out,b)
            self.work['v5_native_raw']+=1
            return X,out
        v.raw=raw
        # Fixed experts and thresholds are immutable, never rebuilt per quote.
        au=v.au;scope=v.score.__globals__;ref=v.authority
        ew=np.array([e.coef_[0,0] for e in au['experts']]);eb=np.array([e.intercept_[0] for e in au['experts']])
        th=np.array([list(v.selection['thresholds'][k].values()) for k in v.names])
        assert th.shape==(12,4)
        def authority(X,raw,meta,y,valid):
            if len(raw)!=1:return ref(X,raw,meta,y,valid)
            a=v.unpack(raw,meta,y,valid);z=self.basis(raw);p=raw[0,:5];op=raw[0,6:8];ctx=raw[:,21:29]
            scaled=np.clip(au['scaler'].transform(z),-6,6);c=np.clip(au['ctxscale'].transform(ctx),-5,5)
            inter=np.empty((1,103),'f8');assert self.lib.v5_context_owner(ptr(scaled),ptr(c),ptr(inter))
            pstatic=self.static_probability(raw,au,scaled);pctx=au['fit']['Context_authority'].predict_proba(inter)[0,1]
            pr=1/(1+np.exp(-np.clip(z*ew+eb,-40,40)))
            vol=np.digitize(ctx[:,0],au['volcuts']);tr=np.where(ctx[:,1]<-au['trendcut'],0,np.where(ctx[:,1]>au['trendcut'],2,1));group=(a['hour']//4)*9+vol*3+tr
            ok=valid[:,1]&(a['t']-a['dt']<=2000);ex=(y[:,:,1]>0).sum(1)==1
            pad=scope['online'](pr,a['t'],a['dt'],ok,ex,y[:,1,1]>0,group)[0]
            pred=np.array([group[0],pstatic,pctx,pad],'f8');out=np.empty((1,492),'f8')
            assert self.lib.v5_authority_owner(*(ptr(a) for a in (X,raw,z,pr,pred,th,out)))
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
            prob=self.static_probability(raw,v.au)
            pred=np.empty(14,'f8');pred[0]=g[0];pred[1:5]=globalp[0];pred[5:9]=p[0];pred[9:13]=p2[0];pred[13]=prob
            out=np.empty((1,129),'f8');assert self.lib.v5_local_owner(*(ptr(a) for a in (X,raw,pred,th,out)))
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
            z=v.f['transform'](features,v.h['scaler']);models=v.h['models']
            aa=np.ascontiguousarray([z@models[f'a{k}'] for k in (0,1)],'f4');vv=np.ascontiguousarray([z@models[f'v{k}'] for k in (0,1)],'f4')
            context=np.array([self.static_probability(raw,v.au)],'f8')
            vol=int(np.digitize(raw[0,21],v.au['volcuts']));t=raw[0,22];tr=0 if t< -v.au['trendcut'] else 2 if t>v.au['trendcut'] else 1
            grp=np.array([vol,tr,v.h['clusters'].predict(z[:,1:111])[0]],'i4')
            out=np.empty((1,460),'f8');assert stream.size==54
            assert self.lib.v6_score_owner(*(ptr(a) for a in (raw,features,stream,aa,vv,context,grp,out)))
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
            sc,mod=v.h[f'contrast{s}'];p[:,6:8]=mod.predict(v.f['basis'](x,sc));p[:,8:10]=np.column_stack([np.array([self.trees.predict(m.booster_,x)]) for m in v.h[f'tree{s}']]);p[:,10:14]=o[[10,6,14,11],1]
            b=v.b;idx,w=v.members['memberships'](x,b['sc'],b['km']);local=np.ascontiguousarray((b['masses'][idx]*w[:,:,None,None]).sum(1),'f8');g=np.ascontiguousarray(b['glob'],'f8');bs=int(o[8,0] if o[8,0]>=0 else o[8,1]>0)
            trees=np.array([self.trees.predict(m.booster_,x) for m in b['mods'][bs]],'f8')
            idx=np.ascontiguousarray(idx,'i4');w=np.ascontiguousarray(w,'f4')
            out=np.empty((1,314),'f8')
            assert self.lib.v7_score_owner(*(ptr(a) for a in (x,p,local,g,trees,o,idx,w,out)))
            if self.check:self.audit('v7_packet',out,ref(raw,v6,geo))
            self.work['v7_native_packet']+=1;return out
        v.calculate=calculate
    def v8(self,v):
        ref=v.calculate;cols=np.ascontiguousarray(v.cols,'i4')
        packed={}
        for key,H in v.H.items():
            if H is None:continue
            packed[key]={k:(c,sc.mean_.astype('f4'),sc.scale_.astype('f4'),mod.coef_.T,mod.intercept_) for k,(c,sc,mod) in H.items()}
        def heads(x,side,key):
            h=packed.get(key);p=np.zeros((1,12),'f4')
            if h is None:return p
            def predict(k):
                c,mean,scale,w,b=h[k];z=np.clip((x[:,c]-mean)/scale,-5,5)
                features=np.concatenate((z,np.tanh(z),np.minimum(z*z,9)),axis=1)
                return features@w+b
            for j,t in ((0,'raw'),(3,'joint')):p[:,j:j+3]=predict(t+str(side))
            for k in (0,1):
                p[:,6+2*k:8+2*k]=predict('actual'+str(k));p[:,10+k]=predict('perfect'+str(k))
            p[:,:2]=np.clip(p[:,:2],0,1);p[:,3:5]=np.clip(p[:,3:5],0,1)
            return p
        def calculate(m,v6,v7,geo):
            if len(v6)!=1:return ref(m,v6,v7,geo)
            m=int(m);X=np.empty((2,187),'f4');assert self.lib.v8_feature_pack(ptr(v6),ptr(v7),ptr(geo),ptr(cols),ptr(X))
            p=v6[:,443:455].astype('f4');parents=v7[:,314:410].astype('f4').reshape(24,4);result=np.empty((1,424),'f8');month=np.array([m],'i4')
            for mode in (0,1):
                b=parents[12*mode+3];s=int(b[0] if b[0]>=0 else b[1]>0);x=X[mode:mode+1]
                z=v.phi(x);pred=heads(x,s,(mode,m));rob=(z@v.R[mode,m]['buy' if s==0 else 'sell']).astype('f4')
                if m==1:q=np.zeros(2,'f8');th=np.zeros(2,'f8')
                else:
                    a=(z@v.O[mode,m]).reshape(1,2,4);win=np.clip(a[:,:,0],0,1);u=a[:,:,1];r=np.clip(a[:,:,2],0,1);worst=a[:,:,3];q=.50*win+.30*r+.10*np.tanh(u)+.10*np.tanh(worst)
                    th=v.th[mode,m];q=np.ascontiguousarray(q,'f8')
                o=result[0,211*mode:211*(mode+1)]
                assert self.lib.v8_score_owner(*(ptr(a) for a in (x,pred,rob,b,p[0,1:3],q,th,month,o)))
            result[0,422:]=[m,m>1]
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
            tree=np.empty(3,'f4');tree[0]=.87 if m==1 else self.trees.predict(v.C[m],geo[:,60:94]);raw=np.empty((2,25),'f4');rankp=np.empty((2,2),'f4');th=np.empty((2,19),'f8')
            for mode in (0,1):
                z=zall[mode:mode+1];w,wa,wv=v.W[mode,m];rank=v.R[mode,m]
                raw[mode,:19]=(z@w)[0];raw[mode,19:23]=(z@wa)[0];raw[mode,23:]=(z@wv)[0];rankp[mode]=np.tanh(z@rank)[0]
                side=int(parent[-1,2*mode]);base=side if side>=0 else int(parent[-1,2*mode+1]>0)
                xx=np.empty((1,212),'f4');xx[:,:178]=z[:,1:179];xx[:,178:]=geo[:,60:94]
                tree[1+mode]=0 if m==1 else self.trees.predict(v.H[mode,m][base],xx);th[mode]=v.th[mode,m]
            result=np.empty((1,1224),'f8');op=np.ascontiguousarray(rows['p'][-1,1:3],'f4');parent_tail=np.ascontiguousarray(parent[-1],'f8')
            args=(zall,raw,rankp,op,geo,density,parent_tail,tree,th,result)
            assert self.lib.v10_score_owner(*(ptr(x) for x in args))
            if self.check:
                reference=ref(m,rows,parent,X,V9,geo,density)
                np.testing.assert_allclose(result,reference,rtol=3e-6,atol=3e-6,err_msg='v10 cooperative score owner')
                for off in (98,661):
                    np.testing.assert_array_equal(result[:,off+542:off+563],reference[:,off+542:off+563])
                self.work['v10_native_score_checked']+=1
            self.work['tree_fast_calls']=self.trees.calls;self.work['tree_fast_checks']=self.trees.checked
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
