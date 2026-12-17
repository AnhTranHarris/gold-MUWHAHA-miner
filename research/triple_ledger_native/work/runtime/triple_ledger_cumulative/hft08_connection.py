"""HFT08 native hierarchical and progressive recipient adapters. No fitting.
Guard eligibility, strict reference and frozen requests remain reference-only.
The recorded-path endpoint is a censoring boundary, never an observed signal.
"""
from hft06_connection import *
B8=D/'HFT08';U8={};P8={};G8={}
A7=namespace(D/'HFT07/run07.py',('prefix',),())
for loss in (False,True):
    for variant,a,f in [('hierarchy',65,88),('progression',81,90)]:
        l=lib(W/f'hft08_{variant}_{"loss" if loss else "original"}.so',{'anchors':[P,I,P,P,I,P,P],'scan':[P,I,P,P,P,P,I]+[P]*13})
        U8[loss,variant]=namespace(B8/'run08.py',('scan','anchors','fill','base','teacher','design','labels','fit','predict','replay','baseline','subset'),('LAT','T','W'),A=a,F=f,L=l,V=V[loss],heapq=heapq,collections=collections)
    u=U8[loss,'progression'];ac=np.arange(81);P8[loss]=namespace(B8/'progress08.py',('events','labels','fit','pred','choose','commit'),(),U=u,A=81,V=V[loss],act=ac,cush=(ac-1)//8%5,hori=(ac-1)//2%4)
    G8[loss]=namespace(B8/'guard08.py',('elig','ylabels','predict','select','replay'),(),U=u,G=P8[loss],V=V[loss],LAT=u.LAT,heapq=heapq,collections=collections)

class Frozen8:
    def __init__(self,m):
        self.h=pin_bank(B8,f'model_{m}.npz');self.p=pin_bank(B8,f'progress_model_{m}.npz');self.g=pin_bank(B8,f'guard_model_{m}.npz')
    def requests(self,q,pre,packet):
        h=U8[False,'hierarchy'];p=P8[False];g=G8[False];f=packet['f'];s=packet['s'];strict=packet['strict'];z=packet['hierarchy']['signed'];zp=packet['progression']['signed'];ix=np.zeros(len(zp['f']),'i4');out={}
        a=self.h;pp0=h.predict(z,a['teacher'],a['co0'],0);pp1=h.predict(z,a['teacher'],a['co1'],1)
        for nm,pp,th,pr,mode,cm,pen in [('native',pp0,.05,.20,1,2,.15),('ledger',pp1,.05,.20,1,2,.15),('zero_cushion',pp1,.05,.20,1,0,.15),('fixed15',pp1,.05,.20,1,1,.15),('protected',pp1,.15,.25,1,2,1.),('actual',pp1,.05,.20,2,2,.15),('dual',pp1,.05,.20,3,2,.15),('calibrated',pp1,*a['gate'],1,2,1.)]:out[nm]=h.replay(q,z,pp,th,pr,mode,cm,pen)[0]
        a=self.p;pp0=p.pred(zp,a['teacher'],a['co0'],0);pp1=p.pred(zp,a['teacher'],a['co1'],1);gt=a['gate'];specs=[('native',pp0,0,.05,.15,0,.5,True,False,False),('ledger',pp1,1,.05,.15,0,.5,True,False,False),('fixed15',pp1,1,.05,.15,1,.5,True,False,False),('vol_adapt',pp1,1,.05,.15,2,.5,True,False,False),('quantile_adapt',pp1,1,.05,.15,3,.5,True,False,False),('multi_adapt',pp1,1,.05,.15,4,.5,True,False,False),('renew',pp1,1,.05,.15,0,.5,True,True,False),('veto',pp1,1,.05,.15,0,.5,True,False,True),('calibrated',pp1,1,float(gt[0]),float(gt[1]),int(gt[2]),float(gt[3]),bool(gt[4]),False,False)]
        for nm,pp,k,th,pr,mode,pen,high,renew,veto in specs:out['progress_'+nm]=p.commit(q,pre,f,s,strict,zp,ix,pp,a['teacher'],a[f'co{k}'],k,th,pr,mode,pen,high,renew,veto)[0]
        # Original lower-tier guard training proxy; not an HFT07 live-parent handoff.
        zg=packet['guard']['signed'];st=np.repeat(strict,len(zg['f']));a=self.g;pp0=g.predict(zg,a['teacher'],a['co0'],0);pp1=g.predict(zg,a['teacher'],a['co1'],1)
        for nm,pp,th,pr,mode in [('native',pp0,.05,.10,0),('ledger',pp1,.05,.10,0),('tail25',pp1,.10,.25,0),('actual',pp1,.05,.10,1),('dual',pp1,.05,.10,2),('calibrated',pp1,*a['gate'],0)]:out['guard_'+nm]=g.replay(q,gaps(q),zg,st,pp,th,pr,mode)[0]
        return out

def guard_fit(z,y,k,tc,kind,u,v):
    """Original guard08.fitmonth side-specific ridge body, separated from I/O."""
    X=u.design(z,tc,kind);co=[]
    for side in (0,1):
        mask=z['s']==side;w=mask&k;coef=v.ridge(X[w],y[w]);coef[:,6]=v.ridge(X[mask],y[mask,6:7])[:,0];co.append(coef)
    return np.array(co)

class HFT8Receiver:
    def __init__(self,parent):
        self.parent=parent;self.q=parent.q;self.bank=Frozen8(parent.month);self.packets={};self.lanes={};self.pre=None
    def packet(self,j):
        if j in self.packets:return self.packets[j]
        p=self.parent.packet(j);m=p['meta'];b=p['book'];s=p['side'];q=self.q[:p['end']];f=np.array([m['fill']],'i4');side=np.array([s],'i1');r=p['signed']['r'];strict=U8[False,'hierarchy'].baseline(q,f,r)
        if self.pre is None:self.pre=A7.prefix(self.q[:max(int(x['ready'])+1 for x in self.parent.records)])
        pre=tuple(x[:len(q)] for x in self.pre);out=dict(meta=m,book=b,side=s,ready=p['ready'],end=p['end'],comparator=p['comparator'],f=f,s=side,strict=strict,hierarchy={},progression={},guard={})
        for loss in (False,True) if b==2 else (False,):
            key='objective' if loss else 'signed'
            for v in ('hierarchy','progression'):
                u=U8[loss,v];an=u.anchors(q,f,side);ii,kk=np.where(an>=0);zz=u.scan(q,pre,f[ii],side[ii],an[ii,kk]);out[v][key]=zz
            u=U8[loss,'progression'];pg=out['progression'][key];# native observed lower-tier candidate vs the strict reference, as in source guard fitting
            jj=pg['j'];good=(pg['x'][:,0]>=.5)&(pg['x'][:,0]<5);zz=u.scan(q,pre,pg['f'][good],pg['s'][good],jj[good]);out['guard'][key]=zz
        for v in ('hierarchy','progression','guard'):out[v].setdefault('objective',out[v]['signed'])
        # Every comparator is evaluated at a bounded endpoint, not at the future virtual extremum.
        out['reference_requests']=self.bank.requests(q,pre,out);self.packets[j]=out;return out
    def connect(self):
        stats=Counter();bybook=Counter()
        for l in self.parent.lane_map:
            key=ast.literal_eval(l['key']);ps=[self.packet(j) for j in l['paths']];b,s=l['teacher'];assert all((p['book'],p['side'])==(b,s) for p in ps)
            if not ps:continue
            ev=sum(len(p[v]['objective']['j']) for p in ps for v in ('hierarchy','progression','guard'));known=sum(int(p[v]['objective']['k'].sum()) for p in ps for v in ('hierarchy','progression','guard'));self.lanes[key]=dict(paths=ps,teacher=(b,s));stats.update(paths=len(ps),events=ev,known_labels=known,nonempty=int(ev>0),policy_interfaces=len(ps[0]['reference_requests']),reference_requests=sum(len(x) for p in ps for x in p['reference_requests'].values()));bybook[b]+=known
        return dict(stats,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),labels_by_book=dict(bybook),fit_called=False,authority_changed=False)
    def fit_arguments(self,key,frontier_ms,prior=None):
        h=self.lanes[key];b,s=h['teacher'];ps=[p for p in h['paths'] if self.q['t'][p['ready']]<frontier_ms];out={}
        if not ps:return out
        role='frozen-reference-signature-only' if prior is None else 'caller-supplied-book-prior';u=U8[b==2,'hierarchy'];p=P8[b==2];hs,pr=(self.bank.h,self.bank.p) if prior is None else prior
        def agg(v):return {k:ro(np.concatenate([p0[v]['objective'][k] for p0 in ps])) for k in ps[0][v]['objective']}
        z=agg('hierarchy');zp=agg('progression');bv=[];bk=[]
        for p0 in ps:
            q=self.q[:p0['end']];v=p0['progression']['objective'];vv,kk,*_=U8[False,'progression'].fill(q,gaps(q),v['f'],v['s'],np.repeat(p0['strict'],len(v['f'])));bv.append(-vv if b==2 else vv);bk.append(kk)
        # Guard fitmonth's original lower-tier proxy population; real prior-parent
        # override eligibility is a separate required live handoff, not fabricated.
        zg=agg('guard');yg=[];kg=[];gu=U8[b==2,'progression'];gg=G8[b==2]
        def fill(q,g,f,s,r):
            v,k,e,age,cov=U8[False,'progression'].fill(q,g,f,s,r);return (-v if b==2 else v),k,e,age,cov
        u0=SimpleNamespace(**vars(gu));u0.fill=fill;yl=clone(gg.ylabels,U=u0)
        for p0 in ps:
            q=self.q[:p0['end']];v=p0['guard']['objective'];y,k,*_=yl(q,gaps(q),v,np.repeat(p0['strict'],len(v['f'])));yg.append(y);kg.append(k)
        for k in (0,1):out[f'guard_proxy_{k}']=DeferredCall.bind(guard_fit,zg,np.concatenate(yg),np.concatenate(kg),self.bank.g['teacher'],k,gu,V[b==2],prior_role=role)
        # Source teacher labels only when the original endpoint is observed and mature.
        for variant in ('hierarchy','progression'):
            a=U8[b==2,variant];rows=[];rec=[]
            for p0 in ps:
                rr=p0['comparator'];f0=int(p0['f'][0]);end=f0+rr+1
                if rr<=0 or end>=p0['end']:continue
                q=self.q[:end+1];pre=tuple(x[:len(q)] for x in self.pre);stop=np.array([end],'i4');an=a.anchors(q,p0['f'],p0['s'],stop);i,j=np.where(an>=0);rows.append(a.scan(q,pre,p0['f'][i],p0['s'][i],an[i,j],stop[i]));rec.extend([end]*len(i))
            if rows:
                src={k:ro(np.concatenate([v[k] for v in rows])) for k in rows[0]};fn=oriented_teacher(a.teacher,B8/'run08.py','v',b==2);out[variant+'_native_teacher']=DeferredCall.bind(fn,self.q[:np.searchsorted(self.q['t'],frontier_ms,side='left')],src,np.array(rec,'i4'),prior_role='native-mature-comparator')
        for k in (0,1):
            out[f'hierarchy_{k}']=DeferredCall.bind(u.fit,z,hs['teacher'],k,prior_role=role);out[f'progression_{k}']=DeferredCall.bind(p.fit,zp,np.concatenate(bv),np.concatenate(bk),pr['teacher'],k,prior_role=role)
        return out
    def fit(self,*a,**k):raise PermissionError('Training disabled')
