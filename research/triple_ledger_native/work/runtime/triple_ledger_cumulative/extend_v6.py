from pathlib import Path
p=Path('aovl_native.hpp');s=p.read_text();s=s.replace('namespace hgaovl {','''extern "C" int aovl6_geometry_received(const Q*,int,float*);
namespace hgaovl {
struct V6Row{int64_t dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];};static_assert(sizeof(V6Row)==112);
struct V6Feature{float x[54];};
extern "C" int aovl6_policy_received(const V6Row*,const V6Feature*,int,float*);
using V6=std::array<double,524>;
using V6Fn=int(*)(const double*,const float*,const float*,double*);
''');s=s.replace('struct Frame {V5Local','struct Frame {V6 v6{};V5Local').replace('struct Probe {V5Local','struct Probe {V6 v6{};V5Local').replace('LocalFn local=nullptr;','LocalFn local=nullptr;V6Fn v6=nullptr;double v6_threshold=0;');i=s.index(' void bind_local(');s=s[:i]+''' void bind_v6(V6Fn fn,double threshold){if(!local||!fn||v6||received>=0||!std::isfinite(threshold))throw std::logic_error("v6 bind");v6=fn;v6_threshold=threshold;}
 void compute_v6(const Q*q,int d,const R2&x,const V5&v,V6&out){
  std::array<float,180> g{};if(aovl6_geometry_received(q,d+1,g.data())!=1||v6(v.data()+132,x.data(),g.data(),out.data())!=1)throw std::logic_error("V6 original features");
  std::vector<V6Row> rows;std::vector<V6Feature> fs;int64_t slots[3]={-1,-1,-1};int last=-1;
  auto add=[&](int decision,int fill,const V6&z,const V4Horizon*path){V6Row r{};V6Feature f{};r.dt=q[decision].t;r.t=fill<=d?q[fill].t:r.dt;r.f=fill;r.base_side=z[443]>.5;for(int k=0;k<12;k++)r.p[k]=z[443+k];for(int k=0;k<5;k++)r.g[k]=int(z[455+k]);for(int k=0;k<54;k++)f.x[k]=z[389+k];
   if(path&&path->h30>=0&&path->h30<=d&&r.t+32000<=q[d].t){r.valid=path->a30[11];r.y[0]=path->a30[1];r.y[1]=path->a30[6];}
   if(r.p[1+r.base_side]>=v6_threshold){for(int k=0;k<3;k++)if(slots[k]<r.dt){if(r.t-r.dt>2000)slots[k]=r.dt+2000;else{r.sel=1;slots[k]=r.t+30000;}break;}}
   rows.push_back(r);fs.push_back(f);};
  for(const auto&p:probes){if(p.fill<0||p.fill>d||p.fill==last)continue;last=p.fill;add(p.decision,p.fill,p.v6,&p.v4path);}
  add(d,d+1,out,nullptr);std::array<float,64> a{};if(!aovl6_policy_received(rows.data(),fs.data(),int(rows.size()),a.data()))throw std::logic_error("V6 policy prefix");std::copy(a.begin(),a.end(),out.begin()+460);
 }
 bool v6_read(size_t k,int64_t c,double*x)const{if(!v6||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c||!f.v5_ready)return false;std::copy(f.v6.begin(),f.v6.end(),x);return true;}
 template<class Students> bool v6_decision(const Students&ss,int r,int s,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v6_read(v[i],c,x);}
 template<class Students> bool v6_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v6_read(z.id/2,c,x);}
 bool v6_probe(size_t k,int64_t c,double*x)const{if(!v6||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.v6.begin(),p.v6.end(),x);return true;}
'''+s[i:];s=s.replace('if(local)compute_local(q,d,f.v5,f.local);f.v5_ready=true;', 'if(local)compute_local(q,d,f.v5,f.local);if(v6)compute_v6(q,d,f.r2,f.v5,f.v6);f.v5_ready=true;').replace('if(local)compute_local(q,j,p.v5,p.local);}', 'if(local)compute_local(q,j,p.v5,p.local);if(v6)compute_v6(q,j,p.x,p.v5,p.v6);}') ;p.write_text(s)
p=Path('cooperative_learning.hpp');s=p.read_text();i=s.index('    bool aovl_local_decision');s=s[:i]+'''    bool aovl_v6_decision(int r,int s,int i,int64_t c,double*x)const{return source_aovl.v6_decision(students,r,s,i,c,x);}
    bool aovl_v6_lane(int r,int s,int t,int ts,int i,int64_t c,double*x)const{return source_aovl.v6_lane(students,r,s,t,ts,i,c,x);}
'''+s[i:];p.write_text(s)
p=Path('engine_aovl.cpp');s=p.read_text();s+='''
extern "C" int hg_aovl_v6_bind(void*p,hgaovl::V6Fn a,double threshold){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v6(a,threshold);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v6_decision(void*p,int r,int s,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v6_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v6_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v6_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v6_probe(void*p,int k,int64_t c,double*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v6_probe(k,c,x);}catch(...){return 0;}}
''';p.write_text(s)
p=Path('run_native.py');s=p.read_text().replace("MODE=sys.argv[1]; ENABLE_LOCAL=MODE=='v5full'; ENABLE_TRANSITION=MODE in ('v5transition','v5full');", "MODE=sys.argv[1]; ENABLE_V6=MODE=='v6'; MODE='v5full' if ENABLE_V6 else MODE; ENABLE_LOCAL=MODE=='v5full'; ENABLE_TRANSITION=MODE in ('v5transition','v5full');");i=s.index('lib=C.CDLL(');s=s[:i]+'''if ENABLE_V6:
 from v6_source import OriginalV6
 v6=OriginalV6(W/'original_v6',W/'original_v4',W/'original_v5');V6CB=C.CFUNCTYPE(I,P,P,P,P)
 @V6CB
 def v6_cb(v,x,g,out):
  try:
   raw=arr(v,'f8',240)[210:].reshape(1,30);seq=arr(v,'f8',210).astype('f4').reshape(1,210);xx=arr(x,'f4',228).reshape(1,228);d=arr(g,'f4',180).reshape(1,180);arr(out,'f8',460)[:]=v6.calculate(raw,xx,seq,d)[0];return 1
  except BaseException:errors.append(traceback.format_exc());return 0

'''+s[i:];s=s.replace("if ENABLE_LOCAL:assert B('hg_aovl_local_bind',[P,LCB])(h,lc_cb)","if ENABLE_LOCAL:assert B('hg_aovl_local_bind',[P,LCB])(h,lc_cb)\n if ENABLE_V6:assert B('hg_aovl_v6_bind',[P,V6CB,F])(h,v6_cb,v6.threshold)");i=s.index(" (W/(MODE+'_receipt.json'))");s=s[:i]+'''  if ENABLE_V6:
   subprocess.run([str(W/'v6_geometry_original'),str(W/'quotes.bin'),str(W/'original_rows.bin'),str(W/'v6_geometry_expected.bin')],check=True);geo=np.fromfile(W/'v6_geometry_expected.bin','f4').reshape(-1,180);ref=v6.calculate(raw5,X,seq,geo);assert len(ref)==len(allrows)
   rd=B('hg_aovl_v6_decision',[P,I,I,I,L,P]);rl=B('hg_aovl_v6_lane',[P,I,I,I,I,I,L,P]);rp=B('hg_aovl_v6_probe',[P,I,L,P]);buf=np.zeros(524,'f8');received_rows=[];indices=[];peer=np.zeros((3,3),'i8');early=0
   def get6(fn,args,k,cut):
    assert fn(h,*args,cut,ptr(buf));received_rows.append(buf.copy());indices.append(k)
   for b in range(3):
    for side in range(2):
     for i,d in enumerate(f0-1):
      assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);get6(rd,(b,side,i),ix[(int(f0[k]),0,k)],int(d));assert not rd(h,b,side,i,int(d)-1,ptr(buf));early+=1
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);get6(rl,(b,side,t,ts,i),ix[(int(f0[k]),0,k)],n-1);assert not rl(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(buf));early+=1
        if t>=0:peer[t,b]+=1
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    get6(rp,(i,),ix[(f,k,-1)],n-1);assert not rp(h,i,d-1,ptr(buf));early+=1
   got=np.stack(received_rows);want=ref[indices];exact(got[:,209:389],want[:,209:389]);np.testing.assert_allclose(got[:,:455],want[:,:455],rtol=7e-5,atol=2e-5);exact(got[:,455:460],want[:,455:460]);assert np.isfinite(got).all();assert all(peer[t,b]>0 for t,b in edges)
   # Source policy comparison on the same received prefix, independent from the host row packing.
   dt=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('g','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True);assert dt.itemsize==112
   policy=C.CDLL(str(W/'v6_policy.so'));pc=policy.aovl6_policy_received;pc.argtypes=[P,P,I,P];pc.restype=I;unique=np.flatnonzero(~forbidden);pred=np.empty((len(ref),64),'f4');checked=set()
   for k in sorted(set(indices)):
    d=int(allrows['f'][k])-1;hist=unique[allrows['f'][unique]<=d];j=np.r_[hist,k];r=np.zeros(len(j),dt);r['dt']=allrows['decision_t'][j];r['t']=allrows['t'][j];r['t'][-1]=r['dt'][-1];r['f']=allrows['f'][j];r['p']=ref[j,443:455];r['g']=ref[j,455:460];r['base_side']=r['p'][:,0]>.5;r['valid']=valid5[j,1] & (r['t']+32000<=q['t'][d]);r['valid'][-1]=0;r['y']=horizon[j,:,1];r['y'][~r['valid'].astype(bool)]=0
    aa=dict(base=r['p'][:,0],opp=r['p'][:,1:3],t=r['t'],dt=r['dt']);# fixed source threshold uses the unrounded upstream probability
    aa['base']=raw5[j,5];aa['opp']=raw5[j,6:8];_,_,r['sel']=v6.f['fixed'](aa);features=np.ascontiguousarray(ref[j,389:443],'f4');assert pc(ptr(r),ptr(features),len(r),ptr(pred[k]));checked.add(k)
   target6=pred[indices];np.testing.assert_allclose(got[:,460:],target6,rtol=1e-4,atol=3e-5);exact(got[:,460::4],target6[:,::4]);result['v6']=dict(rows=len(got),feature_checks=len(got)*389,stream_feature_checks=len(got)*54,frozen_head_and_group_checks=len(got)*17,policy_checks=len(got)*64,independent_policy_prefixes=len(checked),early_rejected=early,peer_counts={f'{t}->{b}':int(peer[t,b]) for t,b in edges},original_stream_gradient_updates='locked',policy_admission='provisional at decision; no actual order authority',fit_called=False,max_abs=float(np.max(np.abs(got[:,:460]-want))));print('v6 recipient connection passed',flush=True);MODE='v6'
'''+s[i:];p.write_text(s)
