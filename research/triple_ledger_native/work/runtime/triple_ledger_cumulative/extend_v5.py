from pathlib import Path
p=Path('aovl_native.hpp');s=p.read_text().replace('namespace hgaovl {','extern "C" int aovl5_sequence_received(const Q*,int,float*);\nnamespace hgaovl {',1).replace('using V4 = std::array<float,329>;', '''using V4 = std::array<float,329>;
using V5 = std::array<double,492>;
using V5Fn = int(*)(int64_t,int,const float*,const float*,const float*,int,const int64_t*,const double*,const int32_t*,double*);''').replace('bool v4_ready=false;};','bool v4_ready=false;V5 v5{};bool v5_ready=false;};').replace('V4PathFn v4path=nullptr;', 'V4PathFn v4path=nullptr;V5Fn v5=nullptr;').replace('V4 v4{};V4Horizon v4path{};', 'V4 v4{};V5 v5{};V4Horizon v4path{};')
a=s.index(' void bind_v4(');b=s.index('\n',s.index(' bool v4_probe(',a));block=s[a:b].replace('v4','v5').replace('V4Fn','V5Fn').replace('V4PathFn path','V4PathFn path').replace('V5Fn a,V4PathFn path','V5Fn a').replace('if(!r5cde||!a||!path||v5||','if(!v4||!a||v5||').replace('v5=a;v5path=path;','v5=a;').replace('V4 bind','V5 bind').replace('float*x','double*x');assert 'v5path' not in block,block
extra='''
 void compute_v5(const Q*q,int d,const R2&x,const V4&v,V5&out){
  std::array<float,210> seq{};if(aovl5_sequence_received(q,d+1,seq.data())!=1)throw std::logic_error("original sequence scanner");
  std::vector<int64_t> m;std::vector<double> raw;std::vector<int32_t> labels;int64_t last=-1;
  for(const auto&p:probes){if(p.fill<0||p.fill>d||p.fill==last||q[p.fill].t+32000>q[d].t||p.v4path.h30<0||p.v4path.h30>d)continue;last=p.fill;m.insert(m.end(),{q[p.decision].t,q[p.fill].t,p.fill});raw.insert(raw.end(),p.v5.begin()+342,p.v5.begin()+372);labels.insert(labels.end(),p.v4path.a30.begin(),p.v4path.a30.end());}
  if(v5(q[d].t,d,x.data(),seq.data(),v.data(),int(m.size()/3),m.data(),raw.data(),labels.data(),out.data())!=1)throw std::logic_error("V5 original authority failed");
  for(int i=0;i<210;i++)if(out[132+i]!=seq[i])throw std::logic_error("V5 original sequence parity");
 }
'''
s=s[:b]+'\n'+block+extra+s[b:];s=s.replace('f.v4_ready=true;}for(auto&student','f.v4_ready=true;}if(v5){if(!f.v4_ready)throw std::logic_error("V5 V4 dependency");compute_v5(q,d,f.r2,f.v4,f.v5);f.v5_ready=true;}for(auto&student').replace('verify_v4_router(p.v4);}probe_pending','verify_v4_router(p.v4);}if(v5)compute_v5(q,j,p.x,p.v4,p.v5);probe_pending');p.write_text(s)
p=Path('cooperative_learning.hpp');s=p.read_text();a=s.index('    bool aovl_v4_decision(');b=s.index('\n',s.index('    bool aovl_v4_lane(',a));s=s[:b]+'\n'+s[a:b].replace('v4','v5').replace('float*x','double*x')+s[b:];p.write_text(s)
p=Path('engine_aovl.cpp');s=p.read_text();a=s.index('extern "C" int hg_aovl_v4_bind');b=s.index('\n',s.index('extern "C" int hg_aovl_v4_probe(',a));block=s[a:b].replace('v4','v5').replace('hgaovl::V4Fn a,hgaovl::V4PathFn path','hgaovl::V5Fn a').replace('.bind_v5(a,path)', '.bind_v5(a)').replace('float*x','double*x');s=s[:b]+'\n'+block+s[b:];p.write_text(s)
