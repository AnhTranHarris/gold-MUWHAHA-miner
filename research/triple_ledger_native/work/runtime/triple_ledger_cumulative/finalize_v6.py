from pathlib import Path
p=Path('aovl_native.hpp');s=p.read_text().replace('V6 v6{};V5Local','V6 v6{};std::array<float,64> v6_final{};int64_t v6_filled=-1;V5Local').replace('double v6_threshold=0;','double v6_threshold=0;std::set<size_t> v6_pending_frames;');s=s.replace('  std::vector<V6Row> rows;std::vector<V6Feature> fs;', '''  std::array<float,64> a{};v6_policy(q,d,d,out,a);std::copy(a.begin(),a.end(),out.begin()+460);
 }
 void v6_policy(const Q*q,int d,int frontier,const V6&out,std::array<float,64>&a){
  std::vector<V6Row> rows;std::vector<V6Feature> fs;''');s=s.replace('r.t=fill<=d?q[fill].t:r.dt;', 'r.t=fill<=frontier?q[fill].t:r.dt;');s=s.replace('add(d,d+1,out,nullptr);std::array<float,64> a{};if(!aovl6_policy_received(rows.data(),fs.data(),int(rows.size()),a.data()))throw std::logic_error("V6 policy prefix");std::copy(a.begin(),a.end(),out.begin()+460);','add(d,d+1,out,nullptr);if(!aovl6_policy_received(rows.data(),fs.data(),int(rows.size()),a.data()))throw std::logic_error("V6 policy prefix");');s=s.replace('if(v6)compute_v6(q,d,f.r2,f.v5,f.v6);','if(v6){compute_v6(q,d,f.r2,f.v5,f.v6);v6_pending_frames.insert(k);}');s=s.replace('if(p.fill<0)p.fill=j;advance_v4path','if(p.fill<0){p.fill=j;if(v6){v6_policy(q,p.decision,j,p.v6,p.v6_final);p.v6_filled=j;}}advance_v4path');s=s.replace(' observe_probes(q,j);',''' if(v6)for(auto it=v6_pending_frames.begin();it!=v6_pending_frames.end();){auto&f=frames[*it];if(f.decision+1>j){++it;continue;}if(f.decision+1!=j)throw std::logic_error("V6 fill frontier");v6_policy(q,f.decision,j,f.v6,f.v6_final);f.v6_filled=j;it=v6_pending_frames.erase(it);}
 observe_probes(q,j);''');# expose final admission for actual and probe
idx=s.index(' void bind_local(');s=s[:idx]+''' bool v6_final_read(size_t k,int64_t c,float*x)const{if(!v6||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.v6_filled<0||f.v6_filled>c)return false;std::copy(f.v6_final.begin(),f.v6_final.end(),x);return true;}
 template<class Students> bool v6_final_decision(const Students&ss,int r,int s,int i,int64_t c,float*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v6_final_read(v[i],c,x);}
 template<class Students> bool v6_final_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,float*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v6_final_read(z.id/2,c,x);}
 bool v6_final_probe(size_t k,int64_t c,float*x)const{if(!v6||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.v6_filled<0||p.v6_filled>c)return false;std::copy(p.v6_final.begin(),p.v6_final.end(),x);return true;}
'''+s[idx:];p.write_text(s)
p=Path('cooperative_learning.hpp');s=p.read_text();i=s.index('    bool aovl_v6_decision');s=s[:i]+'''    bool aovl_v6_final_decision(int r,int s,int i,int64_t c,float*x)const{return source_aovl.v6_final_decision(students,r,s,i,c,x);}
    bool aovl_v6_final_lane(int r,int s,int t,int ts,int i,int64_t c,float*x)const{return source_aovl.v6_final_lane(students,r,s,t,ts,i,c,x);}
'''+s[i:];p.write_text(s)
p=Path('engine_aovl.cpp');s=p.read_text();s+='''
extern "C" int hg_aovl_v6_final_decision(void*p,int r,int s,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v6_final_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v6_final_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v6_final_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v6_final_probe(void*p,int k,int64_t c,float*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v6_final_probe(k,c,x);}catch(...){return 0;}}
''';p.write_text(s)
p=Path('run_native.py');s=p.read_text();s=s.replace("pred=np.empty((len(ref),64),'f4');checked=set()", "pred=np.empty((len(ref),64),'f4');final=np.empty_like(pred);checked=set()");s=s.replace("checked.add(k)\n   target6=", "checked.add(k)\n    r['t'][-1]=allrows['t'][k];aa['t']=r['t'];_,_,r['sel']=v6.f['fixed'](aa);assert pc(ptr(r),ptr(features),len(r),ptr(final[k]))\n   target6=");s=s.replace(";print('v6 recipient connection passed',flush=True);MODE='v6'", """
   fdec=B('hg_aovl_v6_final_decision',[P,I,I,I,L,P]);flane=B('hg_aovl_v6_final_lane',[P,I,I,I,I,I,L,P]);fprobe=B('hg_aovl_v6_final_probe',[P,I,L,P]);fb=np.zeros(64,'f4');admission=[];expected_admission=[];blocked=0
   def finalget(fn,args,k,cut):
    nonlocal_unused=None
    assert fn(h,*args,cut,ptr(fb));admission.append(fb.copy());expected_admission.append(final[k])
   for b in range(3):
    for side in range(2):
     for i,d in enumerate(f0-1):
      assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);assert not fdec(h,b,side,i,int(d),ptr(fb));blocked+=1;finalget(fdec,(b,side,i),ix[(int(f0[k]),0,k)],int(d+1))
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);finalget(flane,(b,side,t,ts,i),ix[(int(f0[k]),0,k)],n-1);assert not flane(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(fb));blocked+=1
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    assert not fprobe(h,i,d,ptr(fb));blocked+=1;finalget(fprobe,(i,),ix[(f,k,-1)],f)
   ad=np.stack(admission);exad=np.stack(expected_admission);np.testing.assert_allclose(ad,exad,rtol=1e-4,atol=3e-5);exact(ad[:,::4],exad[:,::4]);result['v6'].update(final_fill_policy_checks=ad.size,final_fill_discrete_checks=len(ad)*16,final_fill_early_rejected=blocked,policy_admission='provisional at decision; original final admission recorded only after received next quote; no actual order authority')
   print('v6 recipient connection and final fill passed',flush=True);MODE='v6'
""");p.write_text(s)
