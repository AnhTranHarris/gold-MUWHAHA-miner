from pathlib import Path
p=Path('aovl_native.hpp');s=p.read_text().replace('struct Frame {Transitions transitions{};', 'using V5Local=std::array<double,129>;\nusing LocalFn=int(*)(int64_t,int,const double*,const double*,int,const int64_t*,const double*,const double*,const int32_t*,double*);\nstruct Frame {V5Local local{};Transitions transitions{};').replace('struct Probe {Transitions transitions{};','struct Probe {V5Local local{};Transitions transitions{};').replace('TransitionFn transition=nullptr;','TransitionFn transition=nullptr;LocalFn local=nullptr;');i=s.index(' void compute_v5(');s=s[:i]+''' void bind_local(LocalFn fn){if(!transition||!fn||local||received>=0)throw std::logic_error("local bind");local=fn;}
 void compute_local(const Q*q,int d,const V5&v,V5Local&out){std::vector<int64_t> m;std::vector<double> raw,seq;std::vector<int32_t> labels;int64_t last=-1;for(const auto&p:probes){if(p.fill<0||p.fill>d||p.fill==last||q[p.fill].t+32000>q[d].t||p.v4path.h30<0||p.v4path.h30>d)continue;last=p.fill;m.insert(m.end(),{q[p.decision].t,q[p.fill].t,p.fill});raw.insert(raw.end(),p.v5.begin()+342,p.v5.begin()+372);seq.insert(seq.end(),p.v5.begin()+132,p.v5.begin()+342);labels.insert(labels.end(),p.v4path.a30.begin(),p.v4path.a30.end());}if(local(q[d].t,d,v.data()+342,v.data()+132,int(m.size()/3),m.data(),raw.data(),seq.data(),labels.data(),out.data())!=1)throw std::logic_error("local authority failed");}
 bool local_read(size_t k,int64_t c,double*x)const{if(!local||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c||!f.v5_ready)return false;std::copy(f.local.begin(),f.local.end(),x);return true;}
 template<class Students> bool local_decision(const Students&ss,int r,int s,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return local_read(v[i],c,x);}
 template<class Students> bool local_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return local_read(z.id/2,c,x);}
 bool local_probe(size_t k,int64_t c,double*x)const{if(!local||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.local.begin(),p.local.end(),x);return true;}
'''+s[i:];s=s.replace('f.v5_ready=true;if(transition)','if(local)compute_local(q,d,f.v5,f.local);f.v5_ready=true;if(transition)').replace('if(v5)compute_v5(q,j,p.x,p.v4,p.v5);','if(v5){compute_v5(q,j,p.x,p.v4,p.v5);if(local)compute_local(q,j,p.v5,p.local);}');p.write_text(s)
p=Path('cooperative_learning.hpp');s=p.read_text();i=s.index('    bool aovl_transition_decision');s=s[:i]+'''    bool aovl_local_decision(int r,int s,int i,int64_t c,double*x)const{return source_aovl.local_decision(students,r,s,i,c,x);}
    bool aovl_local_lane(int r,int s,int t,int ts,int i,int64_t c,double*x)const{return source_aovl.local_lane(students,r,s,t,ts,i,c,x);}
'''+s[i:];p.write_text(s)
p=Path('engine_aovl.cpp');s=p.read_text();s+='''\nextern "C" int hg_aovl_local_bind(void*p,hgaovl::LocalFn a){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_local(a);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_local_decision(void*p,int r,int s,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_local_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_local_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_local_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_local_probe(void*p,int k,int64_t c,double*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().local_probe(k,c,x);}catch(...){return 0;}}
''';p.write_text(s)
p=Path('run_native.py');s=p.read_text().replace("ENABLE_TRANSITION=MODE=='v5transition';", "ENABLE_LOCAL=MODE=='v5full'; ENABLE_TRANSITION=MODE in ('v5transition','v5full');");i=s.index('lib=C.CDLL(');s=s[:i]+'''if ENABLE_LOCAL:
 from v5_local_source import OriginalLocal
 lc=OriginalLocal(W/'original_v5',W/'original_v4');LCB=C.CFUNCTYPE(I,L,I,P,P,I,P,P,P,P,P)
 @LCB
 def lc_cb(dt,d,raw,seq,n,m,r,s,y,out):
  try:
   x=arr(raw,'f8',30).reshape(1,30);z=arr(seq,'f8',210).reshape(1,210);meta=arr(m,'i8',n*3).reshape(n,3) if n else np.empty((0,3),'i8');pr=arr(r,'f8',n*30).reshape(n,30) if n else np.empty((0,30),'f8');ps=arr(s,'f8',n*210).reshape(n,210) if n else np.empty((0,210),'f8');yy=arr(y,'i4',n*12).reshape(n,12) if n else np.empty((0,12),'i4');yy=np.vstack((yy,np.zeros((1,12),'i4')));arr(out,'f8',129)[:]=lc.calculate(np.vstack((pr,x)),np.vstack((ps,z)),np.vstack((meta,[dt,dt,d+1])),yy[:,:10].reshape(-1,2,5),yy[:,10:].astype(bool))[-1];return 1
  except BaseException:errors.append(traceback.format_exc());return 0

'''+s[i:];s=s.replace("if ENABLE_TRANSITION:assert B('hg_aovl_transition_bind',[P,TRCB])(h,tr_cb)","if ENABLE_TRANSITION:assert B('hg_aovl_transition_bind',[P,TRCB])(h,tr_cb)\n if ENABLE_LOCAL:assert B('hg_aovl_local_bind',[P,LCB])(h,lc_cb)");i=s.index(" (W/(MODE+'_receipt.json'))");s=s[:i]+'''  if ENABLE_LOCAL:
   rd=B('hg_aovl_local_decision',[P,I,I,I,L,P]);rl=B('hg_aovl_local_lane',[P,I,I,I,I,I,L,P]);rp=B('hg_aovl_local_probe',[P,I,L,P]);expected=lc.calculate(raw5,seq,meta5,horizon,valid5);buf=np.zeros(129,'f8');received_rows=[];indices=[];peer=np.zeros((3,3),'i8');early=0
   def get(fn,args,k,cut):
    assert fn(h,*args,cut,ptr(buf));received_rows.append(buf.copy());indices.append(k)
   for b in range(3):
    for side in range(2):
     for i,d in enumerate(f0-1):
      assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);get(rd,(b,side,i),ix[(int(f0[k]),0,k)],int(d));assert not rd(h,b,side,i,int(d)-1,ptr(buf));early+=1
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);get(rl,(b,side,t,ts,i),ix[(int(f0[k]),0,k)],n-1);assert not rl(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(buf));early+=1
        if t>=0:peer[t,b]+=1
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    get(rp,(i,),ix[(f,k,-1)],n-1);assert not rp(h,i,d-1,ptr(buf));early+=1
   got=np.stack(received_rows);want=expected[indices];np.testing.assert_allclose(got,want,rtol=6e-5,atol=1e-5);cols=[106,*range(119,124),*range(125,129)];exact(got[:,cols],want[:,cols]);assert all(peer[t,b]>0 for t,b in edges);result['v5_local']=dict(rows=len(got),features=len(got)*106,output_checks=len(got)*23,exact_discrete=len(got)*len(cols),max_abs=float(np.max(np.abs(got-want))),nondefault_adaptive_rows=int(np.sum(np.any(np.abs(expected[:,115:119]-expected[:,111:115])>1e-12,axis=1))),peer_counts={f'{t}->{b}':int(peer[t,b]) for t,b in edges},early_rejected=early,fit_called=False);print('v5 local authority passed',flush=True);MODE='v5full'
'''+s[i:];p.write_text(s)
