"""Apply resident packet design to the protected source, using previous plane as base."""
from pathlib import Path
import sys,subprocess
root=Path(sys.argv[1]);out=Path(sys.argv[2])
old=Path(__file__).resolve().parent.parent/'shared_source_plane'
subprocess.run([sys.executable,str(old/'generate.py'),str(root),str(out)],check=True)
p=out/'aovl_native.hpp';s=p.read_text();original=(root/'aovl_native.hpp').read_text()
# Canonical maturity transport: a bounded 256-record packet, with a second
# 256-record reserve for one-frontier retrospective queries/rollback.
mark=' std::vector<Probe,tlspool::Allocator<Probe>> probes;'
assert s.count(mark)==1
s=s.replace(mark,''' template<int M,int R,int S,int Y,int E,class T,class U>struct MaturityPacket {
  size_t cursor=0;int base=0,last=-1;
  std::vector<int64_t> ready,due,meta;
  std::vector<T> data,seq;
  std::vector<U> label;
  std::vector<int32_t> exits;
  void compact(){if(ready.size()<=512)return;int k=256;ready.erase(ready.begin(),ready.begin()+k);due.erase(due.begin(),due.begin()+k);meta.erase(meta.begin(),meta.begin()+M*k);data.erase(data.begin(),data.begin()+R*k);if constexpr(S)seq.erase(seq.begin(),seq.begin()+S*k);label.erase(label.begin(),label.begin()+Y*k);if constexpr(E)exits.erase(exits.begin(),exits.begin()+E*k);base+=k;}
  int visible(int d,int64_t t)const{return base+int(std::min(std::upper_bound(ready.begin(),ready.end(),d)-ready.begin(),std::upper_bound(due.begin(),due.end(),t)-due.begin()));}
  int offset(int n)const{int k=std::max(0,n-256)-base;if(k<0)throw std::logic_error("maturity packet rewind beyond reserve");return k;}
 };
 mutable MaturityPacket<6,228,0,26,2,float,float> matureR4;
 MaturityPacket<3,30,210,12,0,double,int32_t> matureV5;
'''+mark)
a=s.index('void memory(const Q*q');b=s.index('\npublic:',a)
s=s[:a]+'''void memory(const Q*q,int d,const R2&x,R4&out) const {
 auto& w=matureR4;
 for(;w.cursor<probes.size();++w.cursor){auto&p=probes[w.cursor];
  if(p.fill<0||p.ready<0||p.ready>d||q[p.fill].t+30000>=q[d].t)break;
  w.ready.push_back(p.ready);w.due.push_back(q[p.fill].t+30001);
  w.meta.insert(w.meta.end(),{p.decision,p.fill,p.kind,p.ready,p.meta[0],p.meta[1]});
  w.data.insert(w.data.end(),p.x.begin(),p.x.begin()+228);w.label.insert(w.label.end(),p.y.begin(),p.y.end());w.label.push_back(p.exec[1]);w.label.push_back(p.exec[3]);w.exits.push_back(p.exits[1]);w.exits.push_back(p.exits[3]);w.compact();
 }
 int n=w.visible(d,q[d].t),k=w.offset(n);if(mem(q,d+1,x.data(),n,w.meta.empty()?nullptr:w.meta.data()+6*k,w.data.empty()?nullptr:w.data.data()+228*k,w.label.empty()?nullptr:w.label.data()+26*k,w.exits.empty()?nullptr:w.exits.data()+2*k,out.data())!=1)throw std::logic_error("resident R4 evidence");
 }
'''+s[b:]
# V5 and Local Authority use the same matured source packet (the original
# unique fill identity and exact 32-second evidence gate).
a=s.index(' void compute_local(');b=s.index('\n',a)
oldline=s[a:b]
s=s[:a]+''' void receive_mature_v5(const Q*q,int d){auto&w=matureV5;for(;w.cursor<probes.size();++w.cursor){auto&p=probes[w.cursor];if(p.fill<0||p.fill>d||q[p.fill].t+32000>q[d].t||p.v4path.h30<0||p.v4path.h30>d)break;if(p.fill==w.last)continue;w.last=p.fill;w.ready.push_back(p.v4path.h30);w.due.push_back(q[p.fill].t+32000);w.meta.insert(w.meta.end(),{q[p.decision].t,q[p.fill].t,p.fill});w.data.insert(w.data.end(),p.v5.begin()+342,p.v5.begin()+372);w.seq.insert(w.seq.end(),p.v5.begin()+132,p.v5.begin()+342);w.label.insert(w.label.end(),p.v4path.a30.begin(),p.v4path.a30.end());w.compact();}}
 void compute_local(const Q*q,int d,const V5&v,V5Local&out){receive_mature_v5(q,d);auto&w=matureV5;int n=w.visible(d,q[d].t),k=w.offset(n);if(!local(q[d].t,d,v.data()+342,v.data()+132,n,w.meta.empty()?nullptr:w.meta.data()+3*k,w.data.empty()?nullptr:w.data.data()+30*k,w.seq.empty()?nullptr:w.seq.data()+210*k,w.label.empty()?nullptr:w.label.data()+12*k,out.data()))throw std::logic_error("resident local evidence");}
'''+s[b:]
a=s.index(' void compute_v5(');b=s.index('\n }',a)+3
s=s[:a]+''' void compute_v5(const Q*q,int d,const R2&x,const V4&v,V5&out){
  std::array<float,210>seq{};if(!aovl5_sequence_received(q,d+1,seq.data()))throw std::logic_error("sequence scanner");receive_mature_v5(q,d);auto&w=matureV5;int n=w.visible(d,q[d].t),k=w.offset(n);
  if(!v5(q[d].t,d,x.data(),seq.data(),v.data(),n,w.meta.empty()?nullptr:w.meta.data()+3*k,w.data.empty()?nullptr:w.data.data()+30*k,w.label.empty()?nullptr:w.label.data()+12*k,out.data()))throw std::logic_error("resident V5 evidence");
  for(int i=0;i<210;i++)if(out[132+i]!=seq[i])throw std::logic_error("V5 sequence parity");
 }'''+s[b:]
# If prefill advances to the next tick before an actual frame is requested,
# do not let a later cached prefix enter an earlier decision.
for v in (9,10,11):
 a=original.index(f' void compute_v{v}(');b=original.index('\n }',a)+3
 oldfn=original[a:b].replace(f'compute_v{v}(',f'compute_v{v}_earlier(',1)
 a=s.index(f' void compute_v{v}(');s=s[:a]+oldfn+'\n'+s[a:]
 a=s.index(f'auto& pc=prefix{v};')
 args={9:'q,d,z,y,x,out',10:'q,d,z,y,x,w,out',11:'q,d,z,y,w,out'}[v]
 s=s[:a]+s[a:].replace(f'auto& pc=prefix{v};pc.select(month);',f'auto& pc=prefix{v};if(d<pc.frontier)return compute_v{v}_earlier({args});pc.frontier=d;pc.select(month);',1)
s=s.replace('int month=-1,last=-1;size_t cursor=0,mature=0;', 'int month=-1,last=-1,frontier=-1;size_t cursor=0,mature=0;')
# Native source packet is evaluated once when two independent probe clocks
# request the identical decision ordinal. Identities and publication remain
# separate, including separate maturity and transition records.
a='auto add_probe=[&](int kind){Probe p;p.decision=j;p.kind=kind;'
b='auto add_probe=[&](int kind){if(!probes.empty()&&probes.back().decision==j){Probe p=probes.back();p.kind=kind;if(v8)v8_probes.insert(probes.size());probe_pending.insert(probes.size());if(transition)transition_probes.insert(probes.size());probes.push_back(std::move(p));return;}Probe p;p.decision=j;p.kind=kind;'
assert s.count(a)==1;s=s.replace(a,b)
# Reuse an immutable already-computed same-frontier probe packet for the
# actual source frame, not its labels, teacher records or settlement.
a=s.index('if(r2){if(r2(q,d+1,f.r2.data())',s.index('template<class Students> void decision('))
b=s.index('if(v11_event_cb){auto&e=f.v11_event',a)
old=s[a:b]
shared='''const Probe* source=nullptr;for(auto it=probes.rbegin();it!=probes.rend();++it){if(it->decision<d)break;if(it->decision==d){source=&*it;break;}}
 if(source&&r2){const auto&p=*source;f.r2=p.x;f.r2_ready=true;if(r3){f.r3=p.r3;f.r3_ready=true;if(mem){f.r4=p.r4;f.r4_ready=true;}}
 if(r5a){f.r5a=p.r5a;f.r5a_ready=true;}if(r5b){f.r5b=p.r5b;f.r5b_ready=true;}if(r5cde){f.r5cde=p.r5cde;f.r5cde_ready=true;}if(v4){f.v4=p.v4;f.v4_ready=true;}
 if(v5){f.v5=p.v5;f.v5_ready=true;if(local)f.local=p.local;if(v6){f.v6=p.v6;v6_pending_frames.insert(k);if(v7){f.v7=p.v7;if(v8){f.v8=p.v8;if(v9){f.v9=p.v9;v9_pending_frames.insert(k);if(v10){f.v10=p.v10;v10_pending_frames.insert(k);if(v11)f.v11=p.v11;}}v8_frames.insert(k);}}}if(transition)transition_frames.insert(k);}
 }else{'''+old+'''}'''
s=s[:a]+shared+s[b:]
p.write_text(s)
