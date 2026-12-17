from pathlib import Path
p=Path('aovl_native.hpp');s=p.read_text()
s=s.replace('using HistFn', '''using R3 = std::array<float,6>; // four original execution predictions, two calibrated scores
using R4 = std::array<float,8>; // six original analog memory coordinates, two scores
using R3Fn = int(*)(const float*,float*);
using ExecFn = int(*)(const Q*,int,int,const float*,float*,int32_t*);
using MemFn = int(*)(const Q*,int,const float*,int,const int64_t*,const float*,const float*,const int32_t*,float*);
using HistFn''')
s=s.replace('bool r2_ready=false;};','bool r2_ready=false;R3 r3{};R4 r4{};bool r3_ready=false,r4_ready=false;};')
s=s.replace('bool r1_valid=false;','bool r1_valid=false;std::array<float,4> exec{};std::array<int32_t,4> exits{};bool exec_ready=false;')
s=s.replace('R1Fn r2=nullptr;','R1Fn r2=nullptr;R3Fn r3=nullptr;ExecFn exec=nullptr;MemFn mem=nullptr;')
s=s.replace('std::array<int32_t,2> meta{};};','std::array<int32_t,2> meta{};R3 r3{};R4 r4{};std::array<float,4> exec{};std::array<int32_t,4> exits{};};')
s=s.replace('public:\n bool enabled()', '''void memory(const Q*q,int d,const R2&x,R4&out) const {
   std::vector<int64_t> m; std::vector<float> features, labels;std::vector<int32_t> exits;
   for(const auto&p:probes){if(p.ready<0||p.ready>d||p.fill<0||q[p.fill].t+30000>=q[d].t)continue;
    m.insert(m.end(),{p.decision,p.fill,p.kind,p.ready,p.meta[0],p.meta[1]});features.insert(features.end(),p.x.begin(),p.x.begin()+228);labels.insert(labels.end(),p.y.begin(),p.y.end());labels.push_back(p.exec[1]);labels.push_back(p.exec[3]);exits.push_back(p.exits[1]);exits.push_back(p.exits[3]);}
   if(mem(q,d+1,x.data(),int(m.size()/6),m.data(),features.data(),labels.data(),exits.data(),out.data())!=1)throw std::logic_error("R4 original memory failed");
 }
public:
 void bind_r3(R3Fn f,ExecFn e,MemFn m){if(!r2||r3||!f||!e||received>=0||!probes.empty())throw std::logic_error("R3 bind");r3=f;exec=e;mem=m;}
 bool extended_read(size_t k,int64_t c,float*x,float*y)const{if(!r3||k>=frames.size()||c>received||!x||!y)return false;auto&f=frames[k];if(!f.r3_ready||f.decision>c)return false;std::copy(f.r3.begin(),f.r3.end(),x);std::fill(y,y+8,std::numeric_limits<float>::quiet_NaN());if(f.r4_ready)std::copy(f.r4.begin(),f.r4.end(),y);return true;}
 bool exec_read(size_t k,int64_t c,float*x,int32_t*e)const{if(!r3||k>=records.size()||c>received||!x||!e)return false;auto&z=records[k];if(!z.exec_ready||z.path_ready>=c)return false;std::copy(z.exec.begin(),z.exec.end(),x);std::copy(z.exits.begin(),z.exits.end(),e);return true;}
 bool probe_extended(size_t k,int64_t c,float*x,float*y,float*z,int32_t*e)const{if(!r3||k>=probes.size()||c>received||!x||!y||!z||!e)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.r3.begin(),p.r3.end(),x);std::fill(y,y+8,std::numeric_limits<float>::quiet_NaN());if(mem)std::copy(p.r4.begin(),p.r4.end(),y);std::fill(z,z+4,std::numeric_limits<float>::quiet_NaN());std::fill(e,e+4,-1);if(p.ready>=0&&p.ready<c){std::copy(p.exec.begin(),p.exec.end(),z);std::copy(p.exits.begin(),p.exits.end(),e);}return true;}
 bool enabled()''')
s=s.replace('f.r2_ready=true;}for(auto&student','f.r2_ready=true;}if(r3){if(r3(f.r2.data(),f.r3.data())!=1)throw std::logic_error("R3 heads failed");f.r3_ready=true;if(mem){memory(q,d,f.r2,f.r4);f.r4_ready=true;}}for(auto&student')
s=s.replace('p.ready=j;it=probe_pending.erase(it);','if(exec&&exec(q,j+1,p.fill,p.x.data(),p.exec.data(),p.exits.data())!=1)throw std::logic_error("R3 probe execution failed");p.ready=j;it=probe_pending.erase(it);')
s=s.replace('probe_pending.insert(probes.size());probes.push_back(p);','if(r3){if(r3(p.x.data(),p.r3.data())!=1)throw std::logic_error("R3 probe heads failed");if(mem)memory(q,j,p.x,p.r4);}probe_pending.insert(probes.size());probes.push_back(p);')
s=s.replace('z.path_ready=j;z.raw_valid=z.meta[0]>0;','z.path_ready=j;z.raw_valid=z.meta[0]>0;if(exec){if(exec(q,j+1,a.fill,frames.at(a.id/2).r2.data(),z.exec.data(),z.exits.data())!=1)throw std::logic_error("R3 anchor execution failed");z.exec_ready=true;}')
p.write_text(s)
p=Path('engine_aovl.cpp');s=p.read_text();s+='''\nextern "C" int hg_aovl_r34_bind(void*p,hgaovl::R1Fn f,hgaovl::R3Fn r,hgaovl::ExecFn e,hgaovl::MemFn m){try{if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j)return 0;auto&c=a.reciprocal.aovl();c.bind_r2(f);c.bind_r3(r,e,m);for(int j=0;j<a.start_j;j++)c.observe_probes(a.q,j);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_r34_read(void*p,int k,int64_t c,float*x,float*y){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().extended_read(k,c,x,y);}catch(...){return 0;}}
extern "C" int hg_aovl_r3_exec(void*p,int k,int64_t c,float*x,int32_t*e){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().exec_read(k,c,x,e);}catch(...){return 0;}}
extern "C" int hg_aovl_r34_probe(void*p,int k,int64_t c,float*x,float*y,float*z,int32_t*e){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().probe_extended(k,c,x,y,z,e);}catch(...){return 0;}}
''';p.write_text(s)
