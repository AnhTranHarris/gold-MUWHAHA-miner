"""LN31 book-owned candidate membership from the ordinary complete admission journal.
No reconstructed historical score files, no fitting, no policy authority.
Reference labels are same-side +/-1s; unknown anchors cannot become negatives.
The original geometry sampler additionally needs nearest-reference +/-5s coverage.
"""
import numpy as np

class NativeJournal:
    def __init__(self,q,anchors,sides,out,records,*,complete_journal):
        if not complete_journal: raise ValueError('complete ordinary admission journal required')
        self.q=q;self.cutoff=int(q['t'][-1]);self.records=records
        anchors=np.asarray(anchors);sides=np.asarray(sides);out=np.asarray(out)
        assert len(anchors)==len(sides)==len(out) and np.all(np.diff(anchors)>=0)
        ids=np.flatnonzero((out[:,0]==1)&(anchors<len(q)))
        ids=ids[np.lexsort((ids,anchors[ids]))];self.ids=ids;self.fill=anchors[ids];self.times=q['t'][self.fill].astype('i8')
        index={int(i):j for j,i in enumerate(ids)};groups={}
        for r in records:
            i,b,s=map(int,r['identity']);j=index.get(i)
            if j is None or int(r['ready'])>=len(q):continue
            assert int(r['fill'])==self.fill[j] and 0<=s<2 and 0<=b<3
            f,e,rd=map(int,(r['fill'],r['exit'],r['ready']))
            if not (0<=f<e<rd<len(q) and q['t'][e]-q['t'][f]<=30000):continue
            mark=int(q['b'][e])-int(q['a'][f])-2 if s==0 else int(q['b'][f])-int(q['a'][e])-2
            assert mark==int(r['cash'])
            if b==0:assert s==int(sides[i]) and out[i,14] and int(out[i,1])==e
            g=groups.setdefault((i,b),{});assert s not in g;g[s]=r
        self.books={}
        for b in range(3):
            # -2 unknown, -1 SELL, 0 no qualifying virtual target, +1 BUY.
            state=np.full(len(ids),-2,'i1');ready=np.full(len(ids),-1,'i8');refs=[]
            for j,i in enumerate(ids):
                g=groups.get((int(i),b),{})
                if b==0:
                    if len(g)!=1:continue
                    s,r=next(iter(g.items()))
                else:
                    if set(g)!={0,1}:continue
                    vals=np.array([g[k]['cash'] for k in range(2)])*(1 if b==1 else -1)
                    rd=max(int(v['ready']) for v in g.values())
                    if vals.max()<=0:state[j]=0;ready[j]=int(q['t'][rd]);continue
                    if vals[0]==vals[1]:continue # unique-side target not identifiable
                    s=int(np.argmax(vals));r=g[s]
                rd=max(int(v['ready']) for v in g.values());ready[j]=int(q['t'][rd]);state[j]=1 if s==0 else -1
                refs.append((int(i),int(r['fill']),int(q['t'][r['fill']]),int(q['t'][r['exit']]),int(state[j]),int(ready[j]),int(r['cash'])))
            self.books[b]=dict(state=state,ready=ready,refs=np.asarray(refs,'i8').reshape(-1,7))
    def references(self,b):return self.books[b]['refs']
    def labels(self,b,t,f):
        """Only known complete local +/-5s neighborhoods are sampleable.
        Readiness includes the future matching interval and 32s native maturity.
        Preserve unknown rather than supplying a fabricated negative.
        """
        z=self.books[b];state=z['state'];times=self.times;refs=z['refs'];f=np.asarray(f,'i8');t=np.asarray(t,'i8');y=np.zeros((len(f),2),bool);near=np.full(len(f),np.iinfo('i8').max,'i8')
        for k,sign in enumerate((1,-1)):
            r=refs[refs[:,4]==sign,2]
            if len(r):
                j=np.searchsorted(r,f);d=np.minimum(abs(f-r[np.maximum(j-1,0)]),abs(f-r[np.minimum(j,len(r)-1)]));y[:,k]=d<=1000;near=np.minimum(near,d)
        lo=np.searchsorted(times,f-5000,'left');hi=np.searchsorted(times,f+5000,'right');bad=np.r_[0,np.cumsum(state==-2)];known=(bad[hi]==bad[lo])&(f-5000>=int(self.q['t'][0]))&(f+37000<self.cutoff)&(t<f)
        ready=f+37000
        for i in np.flatnonzero(known):
            if hi[i]>lo[i]:ready[i]=max(ready[i],z['ready'][lo[i]:hi[i]].max())
        # Release at the first observed quote strictly beyond the required clock.
        qi=np.searchsorted(self.q['t'],ready,'right');known&=qi<len(self.q);ready=self.q['t'][np.minimum(qi,len(self.q)-1)].copy()
        known&=ready<self.cutoff
        # Time window can cross an unobserved market interval. Never call such a
        # window a complete native negative when the original max gap is broken.
        qt=self.q['t'];g=np.r_[0,np.cumsum(np.diff(qt)>2000)];l=np.maximum(0,np.searchsorted(qt,f-5000,'right')-1);h=np.minimum(len(qt)-1,np.searchsorted(qt,f+5000,'left'));known&=g[h]==g[l]
        return y,near,np.repeat(known[:,None],2,axis=1),np.repeat(np.where(known,ready,-1)[:,None],2,axis=1)
    def transitions(self,b):
        z=self.books[b];by={int(r[0]):r for r in z['refs']};rows=[];last=None
        for i,state in zip(self.ids,z['state']):
            if state==-2:last=None;continue
            if state==0:continue
            cur=by[int(i)]
            if last is not None:rows.append((int(last[0]),int(cur[0]),int(last[4]),int(cur[4]),int(cur[2]-last[2]),int(max(last[5],cur[5])),int(last[6]),int(cur[6])))
            last=cur
        return np.asarray(rows,'i8').reshape(-1,8)
