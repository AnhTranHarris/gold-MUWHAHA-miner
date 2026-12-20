#pragma once
// Source-native AOVL V1 and optional V2 R1 evidence. Additive connection to
// the existing hg3 recipient-owned states; not an alternative decision rule.
// Original source calculators are called at received quote frontiers. No fit.
#include <map>
#include <memory>
#include <type_traits>
#include <cstdio>
#include <cstdlib>
#include <set>
#include "native_file_spool.hpp"
#include "original_v4/router.hpp"
#include "source_month.hpp"
#include "window.hpp"
#include "catalog.hpp"
#include "v11_event_clock.hpp"
#include "v12_received.hpp"
#include "v13_received.hpp"
#include "v14_received.hpp"
#include "v15_received.hpp"
#include "v16_received.hpp"
#include "v17_received.hpp"
#include "v18_received.hpp"
#include "v19_received.hpp"
#include "v20_received.hpp"
#include "v21_received.hpp"
#include "observed_received.hpp"
extern "C" int aovl5_sequence_received(const Q*,int,float*);
extern "C" int aovl5_transition_trigger(const Q*,int,int,int,float*);
extern "C" int aovl5_transition_path(const Q*,int,int,int32_t*);
extern "C" int aovl6_geometry_received(const Q*,int,float*);
extern "C" int aovl7_geometry_received(const Q*,int,float*);
extern "C" int aovl8_event_received(const Q*,int,float*);
extern "C" int aovl8_peak_received(const Q*,int,int,int32_t*);
extern "C" int aovl9_event_received(const Q*,int,float*);
extern "C" int aovl9_path_received(const Q*,int,int,int32_t*);
extern "C" int aovl10_event_received(const Q*,int,float*);
extern "C" int aovl10_path_received(const Q*,int,int,int32_t*);
extern "C" int aovl11_event_received(const Q*,int,float*);
extern "C" int aovl11_peak_received(const Q*,int,int,int32_t*);
namespace hgaovl {
struct V7Head{float p[14];};struct V7Out{int32_t side;float score,actual,virt;};
using V7=std::array<double,410>;using V7Fn=int(*)(const double*,const double*,const float*,double*);

struct V6Row{int64_t dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];};static_assert(sizeof(V6Row)==112);
extern "C" int aovl7_policy_received(const V6Row*,const V7Head*,const V7Head*,const V7Out*,const V7Out*,int,float*);
using V9Static=std::array<double,942>;using V9=std::array<double,1020>;using V9Final=std::array<int32_t,18>;using V9Path=std::array<int32_t,8>;using V9StaticFn=int(*)(int,const double*,const float*,double*);using V9PolicyFn=int(*)(int,int,const V6Row*,const int32_t*,const double*,const int32_t*,double*);
using V10=std::array<double,1258>;using V10Final=std::array<int32_t,34>;using V10Path=std::array<int32_t,12>;using V10StaticFn=int(*)(int,int,const V6Row*,const float*,const double*,const double*,const float*,double*);using V10PolicyFn=int(*)(int,int,const V6Row*,const float*,const float*,double*);
using V11=std::array<double,1219>;using V11Final=std::array<int32_t,18>;using V11StaticFn=int(*)(int,const V6Row*,const float*,const double*,const float*,double*);using V11PolicyFn=int(*)(int,int,const V6Row*,const float*,const float*,double*);
using V11EventStatic=std::array<double,131>;using V11Union=std::array<int32_t,14>;using V11EventFn=int(*)(int,int,const float*,double*);using V11UnionFn=int(*)(int,int,int,int,const V6Row*,const float*,const void*,const float*,int32_t*);
struct V11NativeEvent {int kind=0;std::array<float,64> x{};V11Union proposal{},final{};int64_t filled=-1;};
struct V8Head{float p[12];}; struct V8Feature{float f[72];};
using V8=std::array<double,520>;using V8Fn=int(*)(int,const double*,const double*,const float*,double*);
struct V8Stress{int64_t fill=-1,ready=-1;std::array<int32_t,3> grade{};};using V8Stresses=std::array<V8Stress,3>;
extern "C" int aovl8_router_received(const V6Row*,const V8Head*,const V7Out*,int,float*);
extern "C" int aovl8_experts_received(const V6Row*,const V8Head*,const V8Feature*,const V7Out*,const V7Out*,const V7Out*,const V7Out*,int,float*);
struct V6Feature{float x[54];};
#include "source_policy.hpp"
extern "C" int aovl6_policy_received(const V6Row*,const V6Feature*,int,float*);
extern "C" int aovl6_policy_source_replay_received(const V6Row*,const V6Feature*,int,float*);
using V6=std::array<double,524>;
using V6Fn=int(*)(const double*,const float*,const float*,double*);

using History = std::array<double,300>;
using Path = std::array<double,24>;
using Meta = std::array<int64_t,5>;
using R2 = std::array<float,234>; // 228 original features, four heads, two scores
using R1 = std::array<float,134>; // 128 original coordinates, 4 frozen predictions, 2 scores
using R3 = std::array<float,6>; // four original execution predictions, two calibrated scores
using R4 = std::array<float,8>; // six original analog memory coordinates, two scores
using R5A = std::array<float,224>;
using R5B = std::array<float,383>;
using R5CDE = std::array<float,146>;
using V4 = std::array<float,329>;
using V5 = std::array<double,492>;
using V5Fn = int(*)(int64_t,int,const float*,const float*,const float*,int,const int64_t*,const double*,const int32_t*,double*);
using V4Path = std::array<int32_t,12>;
using V4Fn = int(*)(int,const float*,const float*,const float*,const float*,const float*,const float*,float*);
using V4PathFn = int(*)(const Q*,int,int,int32_t*);
struct V4Horizon {int64_t h15=-1,h30=-1;V4Path a15{},a30{};};
using R5CDEFn = int(*)(const Q*,int,const float*,const float*,float*);
using R5Fn = int(*)(const Q*,int,const float*,float*);
using R3Fn = int(*)(const float*,float*);
using ExecFn = int(*)(const Q*,int,int,const float*,float*,int32_t*);
using MemFn = int(*)(const Q*,int,const float*,int,const int64_t*,const float*,const float*,const int32_t*,float*);
using HistFn = int(*)(const Q*,int,double*);
using OracleFn = int(*)(const Q*,int,int,double*,int64_t*);
using GradeFn = int(*)(int64_t,int,int,int64_t,int64_t,int64_t,int64_t,const double*,const int64_t*,double*);
using R1Fn = int(*)(const Q*,int,float*);
using R1LabelFn = int(*)(const Q*,int,int,float*,int32_t*);
using TransitionFn=int(*)(const double*,int64_t,int64_t,const float*,int,double*);
struct Transition {int64_t trigger=-1,fill=-1,expiry=-1;std::array<double,163> score{};V4Horizon path{};};
using Transitions=std::array<Transition,3>;
using V5Local=std::array<double,129>;
using LocalFn=int(*)(int64_t,int,const double*,const double*,int,const int64_t*,const double*,const double*,const int32_t*,double*);
struct Frame {V11NativeEvent v11_event{};V11 v11{};V11Final v11_final{};int64_t v11_filled=-1;V10 v10{};V10Final v10_final{};V10Path v10_path{};int64_t v10_filled=-1,v10_ready=-1;V9 v9{};V9Final v9_final{};V9Path v9_path{};int64_t v9_filled=-1,v9_ready=-1;V8 v8{};std::array<float,96> v8_final{};int64_t v8_filled=-1;V8Stresses v8_stress{};V7 v7{};std::array<float,96> v7_final{};int64_t v7_filled=-1;V6 v6{};std::array<float,64> v6_final{};int64_t v6_filled=-1;V5Local local{};Transitions transitions{};int64_t decision=-1;History history{};R1 r1{};bool r1_ready=false;R2 r2{};bool r2_ready=false;R3 r3{};R4 r4{};bool r3_ready=false,r4_ready=false;R5A r5a{};bool r5a_ready=false;R5B r5b{};bool r5b_ready=false;R5CDE r5cde{};bool r5cde_ready=false;V4 v4{};bool v4_ready=false;V5 v5{};bool v5_ready=false;};
struct Record {
 hgobserved::Path observed{};
 int64_t id=-1, fill=-1, decision=-1, actual_ready=-1, path_ready=-1, grade_ready=-1, actual_side=-1, units=0, actual_cash=0;
 Path path{}; std::array<int64_t,2> strict_profit{},strict_loss{};bool strict_valid=false;Meta meta{};std::array<double,11> grade{};bool raw_valid=false;
 int64_t r1_label_ready=-1;std::array<float,24> r1_label{};std::array<int32_t,2> r1_meta{};bool r1_valid=false;std::array<float,4> exec{};std::array<int32_t,4> exits{};bool exec_ready=false;V4Horizon v4path{};
};
struct Lane {std::vector<int64_t> range05_source_inputs,range05_source_targets;std::vector<int64_t> v21_inputs,v21_own;std::array<std::array<std::vector<int64_t>,2>,3> v21_incoming;std::vector<int64_t> v20_inputs,v20_own;std::array<std::array<std::vector<int64_t>,2>,3> v20_incoming;std::vector<int64_t> v19_inputs,v19_own;std::array<std::array<std::vector<int64_t>,2>,3> v19_incoming;std::vector<int64_t> v18_inputs,v18_own;std::array<std::array<std::vector<int64_t>,2>,3> v18_incoming;std::vector<int64_t> v17_inputs,v17_own;std::array<std::array<std::vector<int64_t>,2>,3> v17_incoming;std::vector<int64_t> event_inputs,event_own;std::array<std::array<std::vector<int64_t>,2>,3> event_incoming;std::vector<int64_t> decisions;std::vector<int64_t> own;std::array<std::array<std::vector<int64_t>,2>,3> incoming;};
struct Recipient {std::array<Lane,2> sides;};
class Connection {
public:
 ~Connection(){profiling.report();fprintf(stderr,"SHARED_EVIDENCE path_hits=%llu path_scans=%llu partial=%llu expired=%llu peak=%llu topology_hits=%llu topology_scans=%llu morphology_hits=%llu morphology_scans=%llu rewinds=%llu,%llu,%llu\n",(unsigned long long)evidence.path_hits,(unsigned long long)evidence.path_scans,(unsigned long long)evidence.partial_scans,(unsigned long long)evidence.expired,(unsigned long long)evidence.max_resident,(unsigned long long)evidence.topology_hits,(unsigned long long)evidence.topology_scans,(unsigned long long)evidence.morphology_hits,(unsigned long long)evidence.morphology_scans,(unsigned long long)evidence.rewinds[0],(unsigned long long)evidence.rewinds[1],(unsigned long long)evidence.rewinds[2]);if(source_plane)fprintf(stderr,"EVENT_POLICY commits=%llu previews=%llu mature=%llu peak_pending=%llu fallback=%llu check6=%llu check7=%llu check8=%llu\n",(unsigned long long)source_plane->commits,(unsigned long long)source_plane->previews,(unsigned long long)source_plane->matures,(unsigned long long)source_plane->maxpending,(unsigned long long)source_fallback,(unsigned long long)source_checks[0],(unsigned long long)source_checks[1],(unsigned long long)source_checks[2]);}
private:
 HistFn history=nullptr;OracleFn oracle=nullptr;GradeFn grade=nullptr;R1Fn r1=nullptr;R1LabelFn r1label=nullptr;
 R1Fn r2=nullptr;R3Fn r3=nullptr;ExecFn exec=nullptr;MemFn mem=nullptr;R5Fn r5a=nullptr,r5b=nullptr;R5CDEFn r5cde=nullptr;V4Fn v4=nullptr;V4PathFn v4path=nullptr;V5Fn v5=nullptr;TransitionFn transition=nullptr;LocalFn local=nullptr;V6Fn v6=nullptr;V7Fn v7=nullptr;V8Fn v8=nullptr;hgaovl_event::Clock v11_clock;mutable tlevidence::Profile profiling;hgaovl12::Evidence evidence;hgaovl12::Connection v12;hgaovl13::Connection v13;hgaovl14::Connection v14;hgaovl15::Connection v15;hgaovl16::Connection v16;hgaovl17::Connection v17;hgaovl18::Connection v18;hgaovl19::Connection v19;hgaovl20::Connection v20;hgaovl21::Connection v21;size_t v21_published=0,v21_matured=0;size_t v20_published=0,v20_matured=0;size_t v19_published=0,v19_matured=0;size_t v18_published=0,v18_matured=0;size_t v17_published=0,v17_matured=0;size_t v16_published=0,v16_matured=0;std::array<int64_t,3> v16_v4_slots{-1,-1,-1};int v16_v4_month=-1;size_t v15_published=0,v15_matured=0;size_t v14_published=0,v14_matured=0;size_t v13_published=0,v13_matured=0;V11EventFn v11_event_cb=nullptr;V11UnionFn v11_union_cb=nullptr;
 struct EventRow {int64_t dt,t;int32_t f,valid,reason,native,y[2];};static_assert(sizeof(EventRow)==40);
 struct Event {int64_t decision=-1,fill=-1,ready=-1,teacher=-1;int reason=0,valid=0;std::array<int32_t,2> y{{-100000,-100000}};V11EventStatic x{};V11Union proposal{},final{};V4Horizon path{};};
 std::vector<Event> v11_events;std::set<size_t> v11_event_pending,v11_event_publish_ready;size_t v11_published=0;
 V11StaticFn v11=nullptr;V11PolicyFn v11policy=nullptr;V10StaticFn v10=nullptr;V10PolicyFn v10policy=nullptr;std::set<size_t> v10_pending_frames;V9StaticFn v9=nullptr;V9PolicyFn v9policy=nullptr;std::set<size_t> v9_pending_frames;std::set<size_t> v8_frames,v8_probes;double v6_threshold=0;bool v6_source_state_replay=false;std::set<size_t> v6_pending_frames;std::set<size_t> transition_frames,transition_probes;
 struct Probe {V11NativeEvent v11_event{};V11 v11{};V11Final v11_final{};int64_t v11_filled=-1;V10 v10{};V10Final v10_final{};V10Path v10_path{};int64_t v10_filled=-1,v10_ready=-1;V9 v9{};V9Final v9_final{};V9Path v9_path{};int64_t v9_filled=-1,v9_ready=-1;V8 v8{};std::array<float,96> v8_final{};int64_t v8_filled=-1;V8Stresses v8_stress{};V7 v7{};std::array<float,96> v7_final{};int64_t v7_filled=-1;V6 v6{};std::array<float,64> v6_final{};int64_t v6_filled=-1;V5Local local{};Transitions transitions{};int64_t decision=-1,fill=-1,ready=-1;int kind=0;R2 x{};std::array<float,24> y{};std::array<int32_t,2> meta{};R3 r3{};R4 r4{};R5A r5a{};R5B r5b{};R5CDE r5cde{};V4 v4{};V5 v5{};V4Horizon v4path{};std::array<float,4> exec{};std::array<int32_t,4> exits{};};
 tlhistorical::Recent recent_sources;
 struct RecentScratch {
  std::vector<V6Row> rows;std::vector<int32_t> parent9,paths;
  std::vector<double> stat9;std::vector<float> parent,stat;
 } recent_scratch;
 template<int M,int R,int S,int Y,int E,class T,class U>struct MaturityPacket {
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
 struct V5MaturityDelta {size_t cursor=0;int last=-1,frontier=-1;std::vector<int64_t> meta;std::vector<double> data,seq;std::vector<int32_t> label;void clear(){meta.clear();data.clear();seq.clear();label.clear();frontier=-1;}} matureV5;
 std::vector<Probe,tlspool::Allocator<Probe>> probes;tlevidence::ProbeAgenda probe_agenda;int64_t bucket=-1,last_event=INT64_MIN/2;int event_mid=0;
 std::vector<Frame,tlspool::Allocator<Frame>> frames;tl_rolling::Book<Record> records;tl_rolling::Audit<Record> record_report;std::set<size_t> pending;
 size_t seen=0;int64_t received=-1;int64_t source_received=-1;
 bool available(const Record&r,int b,int s)const{return b==0?r.actual_ready>=0&&r.actual_side==s:r.path_ready>=0&&r.raw_valid;}
 int64_t maturity(const Record&r,int b)const{return b==0?r.actual_ready:r.path_ready;}
void memory(const Q*q,int d,const R2&x,R4&out) const {auto timing=profiling.time(0);
 auto& w=matureR4;
 for(;w.cursor<probes.size();++w.cursor){auto&p=probes[w.cursor];
  if(p.fill<0||p.ready<0||p.ready>d||q[p.fill].t+30000>=q[d].t)break;
  w.ready.push_back(p.ready);w.due.push_back(q[p.fill].t+30001);
  w.meta.insert(w.meta.end(),{p.decision,p.fill,p.kind,p.ready,p.meta[0],p.meta[1]});
  w.data.insert(w.data.end(),p.x.begin(),p.x.begin()+228);w.label.insert(w.label.end(),p.y.begin(),p.y.end());w.label.push_back(p.exec[1]);w.label.push_back(p.exec[3]);w.exits.push_back(p.exits[1]);w.exits.push_back(p.exits[3]);w.compact();
 }
 int n=w.visible(d,q[d].t),k=w.offset(n);if(mem(q,d+1,x.data(),n,w.meta.empty()?nullptr:w.meta.data()+6*k,w.data.empty()?nullptr:w.data.data()+228*k,w.label.empty()?nullptr:w.label.data()+26*k,w.exits.empty()?nullptr:w.exits.data()+2*k,out.data())!=1)throw std::logic_error("resident R4 evidence");
 }

public:

 void bind_r5(R5Fn a){if(!r1||!a||r5a||received>=0||!probes.empty())throw std::logic_error("R5 bind");r5a=a;}
 bool r5_read(size_t k,int64_t c,float*x)const{if(k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c||!f.r5a_ready)return false;std::copy(f.r5a.begin(),f.r5a.end(),x);return true;}
 template<class Students> bool r5_decision(const Students&students,int r,int s,int i,int64_t c,float*x)const{if(r<0||r>=3||s<0||s>=2||i<0)return false;auto&v=students[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return r5_read(v[i],c,x);}
 template<class Students> bool r5_lane(const Students&students,int r,int s,int t,int ts,int i,int64_t c,float*x)const{if(r<0||r>=3||s<0||s>=2||t<-1||t>=3||t==r||ts<0||ts>=2||i<0)return false;auto&lane=students[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return r5_read(z.id/2,c,x);}
 bool r5_probe(size_t k,int64_t c,float*x)const{if(!r5a||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.r5a.begin(),p.r5a.end(),x);return true;}
 void bind_r5b(R5Fn a){if(!r5a||!a||r5b||received>=0||!probes.empty())throw std::logic_error("R5 bind");r5b=a;}
 bool r5b_read(size_t k,int64_t c,float*x)const{if(k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c||!f.r5b_ready)return false;std::copy(f.r5b.begin(),f.r5b.end(),x);return true;}
 template<class Students> bool r5b_decision(const Students&students,int r,int s,int i,int64_t c,float*x)const{if(r<0||r>=3||s<0||s>=2||i<0)return false;auto&v=students[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return r5b_read(v[i],c,x);}
 template<class Students> bool r5b_lane(const Students&students,int r,int s,int t,int ts,int i,int64_t c,float*x)const{if(r<0||r>=3||s<0||s>=2||t<-1||t>=3||t==r||ts<0||ts>=2||i<0)return false;auto&lane=students[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return r5b_read(z.id/2,c,x);}
 bool r5b_probe(size_t k,int64_t c,float*x)const{if(!r5b||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.r5b.begin(),p.r5b.end(),x);return true;}
 void bind_r5cde(R5CDEFn a){if(!r5b||!a||r5cde||received>=0||!probes.empty())throw std::logic_error("R5CDE bind");r5cde=a;}
 bool r5cde_read(size_t k,int64_t c,float*x)const{if(k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c||!f.r5cde_ready)return false;std::copy(f.r5cde.begin(),f.r5cde.end(),x);return true;}
 template<class Students> bool r5cde_decision(const Students&students,int r,int s,int i,int64_t c,float*x)const{if(r<0||r>=3||s<0||s>=2||i<0)return false;auto&v=students[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return r5cde_read(v[i],c,x);}
 template<class Students> bool r5cde_lane(const Students&students,int r,int s,int t,int ts,int i,int64_t c,float*x)const{if(r<0||r>=3||s<0||s>=2||t<-1||t>=3||t==r||ts<0||ts>=2||i<0)return false;auto&lane=students[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return r5cde_read(z.id/2,c,x);}
 bool r5cde_probe(size_t k,int64_t c,float*x)const{if(!r5cde||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.r5cde.begin(),p.r5cde.end(),x);return true;}
 void bind_v4(V4Fn a,V4PathFn path){if(!r5cde||!a||!path||v4||received>=0||!probes.empty())throw std::logic_error("V4 bind");v4=a;v4path=path;}
 bool v4_read(size_t k,int64_t c,float*x)const{if(k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c||!f.v4_ready)return false;std::copy(f.v4.begin(),f.v4.end(),x);return true;}
 template<class Students> bool v4_decision(const Students&students,int r,int s,int i,int64_t c,float*x)const{if(r<0||r>=3||s<0||s>=2||i<0)return false;auto&v=students[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v4_read(v[i],c,x);}
 template<class Students> bool v4_lane(const Students&students,int r,int s,int t,int ts,int i,int64_t c,float*x)const{if(r<0||r>=3||s<0||s>=2||t<-1||t>=3||t==r||ts<0||ts>=2||i<0)return false;auto&lane=students[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v4_read(z.id/2,c,x);}
 bool v4_probe(size_t k,int64_t c,float*x)const{if(!v4||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.v4.begin(),p.v4.end(),x);return true;}
 void bind_v5(V5Fn a){if(!v4||!a||v5||received>=0||!probes.empty())throw std::logic_error("V5 bind");v5=a;}
 bool v5_read(size_t k,int64_t c,double*x)const{if(k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c||!f.v5_ready)return false;std::copy(f.v5.begin(),f.v5.end(),x);return true;}
 template<class Students> bool v5_decision(const Students&students,int r,int s,int i,int64_t c,double*x)const{if(r<0||r>=3||s<0||s>=2||i<0)return false;auto&v=students[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v5_read(v[i],c,x);}
 template<class Students> bool v5_lane(const Students&students,int r,int s,int t,int ts,int i,int64_t c,double*x)const{if(r<0||r>=3||s<0||s>=2||t<-1||t>=3||t==r||ts<0||ts>=2||i<0)return false;auto&lane=students[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v5_read(z.id/2,c,x);}
 bool v5_probe(size_t k,int64_t c,double*x)const{if(!v5||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.v5.begin(),p.v5.end(),x);return true;}
 void bind_transition(TransitionFn fn){if(!v5||!fn||transition||received>=0)throw std::logic_error("transition bind");transition=fn;}
 bool advance_transition(const Q*q,int j,int d,const V5&v,Transitions&ts){bool pending=false;for(int k=0;k<3;k++){auto&t=ts[k];if(t.expiry>=0||t.path.h30>=0)continue;if(j<=d){pending=true;continue;}if(t.trigger<0){std::array<float,105>x{};int r=aovl5_transition_trigger(q,d,j,k,x.data());if(r==-2)throw std::logic_error("transition trigger");if(r==-1){t.expiry=j;continue;}if(r==1){t.trigger=j;if(transition(v.data()+342,q[d].t,q[j].t,x.data(),k,t.score.data())!=1)throw std::logic_error("transition heads");}}else if(t.fill<0)t.fill=j;
 if(t.fill>=0){if(t.path.h15<0&&q[j].t>q[t.fill].t+15000){if(!aovl5_transition_path(q,j+1,t.fill,t.path.a15.data()))throw std::logic_error("transition path15");t.path.h15=j;}if(t.path.h30<0&&q[j].t>q[t.fill].t+30000){if(!aovl5_transition_path(q,j+1,t.fill,t.path.a30.data()))throw std::logic_error("transition path30");t.path.h30=j;}}if(t.path.h30<0)pending=true;}return pending;}
 void advance_transitions(const Q*q,int j){if(!transition)return;for(auto i=transition_frames.begin();i!=transition_frames.end();){auto&f=frames[*i];if(!advance_transition(q,j,f.decision,f.v5,f.transitions))i=transition_frames.erase(i);else ++i;}for(auto i=transition_probes.begin();i!=transition_probes.end();){auto&p=probes[*i];if(!advance_transition(q,j,p.decision,p.v5,p.transitions))i=transition_probes.erase(i);else ++i;}}
 bool transition_read(const Transitions&ts,int d,int k,int64_t c,int64_t*m,double*x,int32_t*y)const{if(!transition||k<0||k>2||c<d||c>received||!m||!x||!y)return false;auto&t=ts[k];m[0]=d;m[1]=t.trigger>=0&&t.trigger<=c?t.trigger:-1;m[2]=t.fill>=0&&t.fill<=c?t.fill:-1;m[3]=t.expiry>=0&&t.expiry<=c?t.expiry:-1;m[4]=t.path.h15>=0&&t.path.h15<c?t.path.h15:-1;m[5]=t.path.h30>=0&&t.path.h30<c?t.path.h30:-1;std::fill(x,x+163,std::numeric_limits<double>::quiet_NaN());std::fill(y,y+12,-100000);if(m[1]>=0)std::copy(t.score.begin(),t.score.end(),x);if(m[5]>=0)std::copy(t.path.a30.begin(),t.path.a30.end(),y);else if(m[4]>=0){for(int a:{0,3,5,8,10})y[a]=t.path.a15[a];y[11]=0;}return true;}
 template<class Students> bool transition_decision(const Students&ss,int r,int s,int i,int k,int64_t c,int64_t*m,double*x,int32_t*y)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;auto&f=frames[v[i]];return transition_read(f.transitions,f.decision,k,c,m,x,y);}
 template<class Students> bool transition_lane(const Students&ss,int r,int s,int t,int ts,int i,int k,int64_t c,int64_t*m,double*x,int32_t*y)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;auto&f=frames[z.id/2];return transition_read(f.transitions,f.decision,k,c,m,x,y);}
 bool transition_probe(size_t i,int k,int64_t c,int64_t*m,double*x,int32_t*y)const{return i<probes.size()&&transition_read(probes[i].transitions,probes[i].decision,k,c,m,x,y);}
 void bind_v7(V7Fn fn){if(!v6||!fn||v7||received>=0)throw std::logic_error("V7 bind");v7=fn;}
 void compute_v7_reference(const Q*q,int d,const V5&v,const V6&z,V7&out){
  std::array<float,192> geo{};if(aovl7_geometry_received(q,d+1,geo.data())!=1||v7(v.data()+342,z.data(),geo.data(),out.data())!=1)throw std::logic_error("V7 original head binding");
  std::vector<V6Row> rows;std::vector<V7Head> narrow,broad;std::vector<V7Out> np,bp;int last=-1;
  auto add=[&](int dd,int fill,const V6&v6z,const V7&zz,const float*parent,const V4Horizon*path){V6Row r{};r.dt=q[dd].t;r.t=fill<=d?q[fill].t:r.dt;r.f=fill;r.base_side=v6z[443]>.5;for(int k=0;k<12;k++)r.p[k]=v6z[443+k];for(int k=0;k<5;k++)r.g[k]=int(v6z[455+k]);if(path&&path->h30>=0&&path->h30<=d&&r.t+32000<=q[d].t){r.valid=path->a30[11];r.y[0]=path->a30[1];r.y[1]=path->a30[6];}
   V7Head h{},b{};for(int k=0;k<14;k++){h.p[k]=zz[278+k];b.p[k]=zz[292+k];}auto o=[&](int k){return V7Out{int(parent[k*4]),parent[k*4+1],parent[k*4+2],parent[k*4+3]};};rows.push_back(r);narrow.push_back(h);broad.push_back(b);np.push_back(o(10));bp.push_back(o(8));};
  for(const auto&p:probes){if(p.fill<0||p.fill>d||p.fill==last)continue;last=p.fill;if(p.v6_filled!=p.fill||p.v7_filled!=p.fill)throw std::logic_error("V7 parent fill not received");add(p.decision,p.fill,p.v6,p.v7,p.v6_final.data(),&p.v4path);}
  std::array<float,64>parent{};std::copy(z.begin()+460,z.end(),parent.begin());add(d,d+1,z,out,parent.data(),nullptr);std::array<float,96>result{};if(!aovl7_policy_received(rows.data(),narrow.data(),broad.data(),np.data(),bp.data(),int(rows.size()),result.data()))throw std::logic_error("V7 original policy prefix");std::copy(result.begin(),result.end(),out.begin()+314);
 }
 static void v7_finalize(const Q*q,int d,int j,const V7&z,std::array<float,96>&a){if(j!=d+1)throw std::logic_error("V7 next quote");std::copy(z.begin()+314,z.end(),a.begin());if(q[j].t-q[d].t>2000)for(int k=0;k<24;k++)a[4*k]=-1;}
 bool v7_read(size_t k,int64_t c,double*x)const{if(!v7||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c||!f.v5_ready)return false;std::copy(f.v7.begin(),f.v7.end(),x);return true;}
 template<class Students> bool v7_decision(const Students&ss,int r,int s,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v7_read(v[i],c,x);}
 template<class Students> bool v7_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v7_read(z.id/2,c,x);}
 bool v7_probe(size_t k,int64_t c,double*x)const{if(!v7||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.v7.begin(),p.v7.end(),x);return true;}
 bool v7_final_read(size_t k,int64_t c,float*x)const{if(!v7||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.v7_filled<0||f.v7_filled>c)return false;std::copy(f.v7_final.begin(),f.v7_final.end(),x);return true;}
 template<class Students> bool v7_final_decision(const Students&ss,int r,int s,int i,int64_t c,float*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v7_final_read(v[i],c,x);}
 template<class Students> bool v7_final_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,float*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v7_final_read(z.id/2,c,x);}
 bool v7_final_probe(size_t k,int64_t c,float*x)const{if(!v7||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.v7_filled<0||p.v7_filled>c)return false;std::copy(p.v7_final.begin(),p.v7_final.end(),x);return true;}
 void bind_v9(V9StaticFn a,V9PolicyFn b){if(!v8||!a||!b||v9||received>=0)throw std::logic_error("V9 bind");v9=a;v9policy=b;}

 void compute_v9(const Q*q,int d,const V6&z,const V7&y,const V8&x,V9&out){auto timing=profiling.time(6);
  const int month=strict_source_bundle(q[d].t),m=month%12+1;std::array<float,64>g{};if(!aovl9_event_received(q,d+1,g.data())||!v9(m,x.data(),g.data(),out.data()))throw std::logic_error("V9 feature binding");
  auto&rows=recent_scratch.rows;auto&parent=recent_scratch.parent9;auto&paths=recent_scratch.paths;auto&stat=recent_scratch.stat9;rows.clear();parent.clear();paths.clear();stat.clear();
  auto add=[&](int dd,int f,const V6&zz,const float*yy,const V9&vv,const V4Horizon*hp,const V9Path*path,int64_t ready){V6Row r{};r.dt=q[dd].t;r.t=f<=d?q[f].t:r.dt;r.f=f;for(int k=0;k<12;k++)r.p[k]=zz[443+k];for(int k=0;k<5;k++)r.g[k]=int(zz[455+k]);r.sel=yy[4*3+1]>0;r.base_side=yy[4*15+1]>0;parent.push_back(int(yy[4*3]));parent.push_back(int(yy[4*15]));V9Path empty{};if(hp&&path&&ready>=0&&ready<=d&&hp->h30>=0&&hp->h30<=d&&r.t+32000<=q[d].t){r.valid=hp->a30[11];r.y[0]=(*path)[0];r.y[1]=(*path)[4];if(r.valid)empty=*path;}rows.push_back(r);paths.insert(paths.end(),empty.begin(),empty.end());for(int mode=0;mode<2;mode++)stat.insert(stat.end(),vv.begin()+64+439*mode+419,vv.begin()+64+439*(mode+1));};
  recent_sources.each(q,d,probes,[&](const auto&p){if(aovl_source_month(q[p.decision].t)!=month)return false;if(p.v9_filled!=p.fill)throw std::logic_error("V9 parent fill");add(p.decision,p.fill,p.v6,p.v7_final.data(),p.v9,&p.v4path,&p.v9_path,p.v9_ready);return true;});
  std::array<float,96> pp{};std::copy(y.begin()+314,y.end(),pp.begin());add(d,d+1,z,pp.data(),out,nullptr,nullptr,-1);
  if(!v9policy(m,int(rows.size()),rows.data(),parent.data(),stat.data(),paths.data(),out.data()+942))throw std::logic_error("V9 original route");
 }
 void bind_v10(V10StaticFn a,V10PolicyFn b){if(!v9||!a||!b||v10||received>=0)throw std::logic_error("V10 bind");v10=a;v10policy=b;}

 void compute_v10(const Q*q,int d,const V6&z,const V7&y,const V8&x,const V9&w,V10&out){auto timing=profiling.time(7);
  int month=strict_source_bundle(q[d].t),m=month%12+1;std::array<float,94>geo{};if(!aovl10_event_received(q,d+1,geo.data()))throw std::logic_error("V10 geometry");
  auto&rows=recent_scratch.rows;auto&parent=recent_scratch.parent;auto&stat=recent_scratch.stat;rows.clear();parent.clear();stat.clear();
  auto add=[&](int dd,int f,const V6&zz,const float*yy,const V10&vv,const V4Horizon*hp,const V10Path*path,int64_t ready){V6Row r{};r.dt=q[dd].t;r.t=f<=d?q[f].t:r.dt;r.f=f;for(int k=0;k<12;k++)r.p[k]=zz[443+k];for(int k=0;k<5;k++)r.g[k]=int(zz[455+k]);r.sel=yy[13]>0;r.base_side=yy[61]>0;for(int i:{12,13,60,61})parent.push_back(yy[i]);if(hp&&path&&ready>=0&&ready<=d&&hp->h30>=0&&hp->h30<=d&&r.t+32000<=q[d].t){r.valid=hp->a30[11];r.y[0]=(*path)[0];r.y[1]=(*path)[6];}rows.push_back(r);if(m>1)for(int mode=0;mode<2;mode++){int a=98+563*mode;for(int k=422;k<542;k++)stat.push_back(vv[a+k]);stat.push_back(vv[a+561]);stat.push_back(vv[a+562]);}};
  recent_sources.each(q,d,probes,[&](const auto&p){if(aovl_source_month(q[p.decision].t)!=month)return false;if(p.v10_filled!=p.fill)throw std::logic_error("V10 parent fill");add(p.decision,p.fill,p.v6,p.v7_final.data(),p.v10,&p.v4path,&p.v10_path,p.v10_ready);return true;});
  std::array<float,96>pp{};std::copy(y.begin()+314,y.end(),pp.begin());add(d,d+1,z,pp.data(),out,nullptr,nullptr,-1);
  int n=int(rows.size());if(!v10(m,n,rows.data(),parent.data(),x.data(),w.data(),geo.data(),out.data()))throw std::logic_error("V10 original static");
  if(m>1)for(int mode=0;mode<2;mode++){int a=98+563*mode;for(int k=422;k<542;k++)stat[stat.size()-244+122*mode+k-422]=out[a+k];stat[stat.size()-244+122*mode+120]=out[a+561];stat[stat.size()-244+122*mode+121]=out[a+562];}
  if(!v10policy(m,n,rows.data(),parent.data(),stat.data(),out.data()+1224))throw std::logic_error("V10 original route");
 }
 void bind_v12(hgaovl12::StaticFn a,hgaovl12::PolicyFn b,hgaovl12::TeachFn c){if(!v11_event_cb||received>=0)throw std::logic_error("V12 requires V11 union");v12.bind(a,b,c);}
 void bind_v13(hgaovl13::StaticFn a,hgaovl13::PolicyFn b,hgaovl13::TeachFn c){if(!v12.enabled()||received>=0)throw std::logic_error("V13 requires V12");v13.bind(a,b,c);}
 template<class Students> void publish_v13(Students&){if(v13.enabled()){v13_published=v13.count(false);v13_matured=v13.count(true);}}
 template<class Students> size_t v13_count(const Students&ss,int r,int s,int t,int ts)const{if(!v13.enabled()||r<0||r>2||s<0||s>1||t<-2||t>2||t==r||ts<0||ts>1)return 0;return v13.count(t!=-2);}
 template<class Students> bool v13_read(const Students&ss,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*near,double*tg)const{if(k<0||size_t(k)>=v13_count(ss,r,s,t,ts))return false;return v13.read(t!=-2,k,c,m,x,o,y,near,tg);}
 void bind_v14(hgaovl14::StaticFn a,hgaovl14::PolicyFn b,hgaovl14::TeachFn c){if(!v13.enabled()||received>=0)throw std::logic_error("V14 requires V13");v14.bind(a,b,c);}
 template<class Students> void publish_v14(Students&){if(v14.enabled()){v14_published=v14.count(false);v14_matured=v14.count(true);}}
 template<class Students> size_t v14_count(const Students&ss,int r,int s,int t,int ts)const{if(!v14.enabled()||r<0||r>2||s<0||s>1||t<-2||t>2||t==r||ts<0||ts>1)return 0;return v14.count(t!=-2);}
 template<class Students> bool v14_read(const Students&ss,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*parent,double*tg)const{if(k<0||size_t(k)>=v14_count(ss,r,s,t,ts))return false;return v14.read(t!=-2,k,c,m,x,o,y,parent,tg);}
 void bind_v15(hgaovl15::StaticFn a,hgaovl15::PolicyFn b,hgaovl15::TeachFn c){if(!v14.enabled()||received>=0)throw std::logic_error("V15 requires V14");v15.bind(a,b,c);}
 template<class Students> void publish_v15(Students&){if(v15.enabled()){v15_published=v15.count(false);v15_matured=v15.count(true);}}
 template<class Students> size_t v15_count(const Students&ss,int r,int s,int t,int ts)const{if(!v15.enabled()||r<0||r>2||s<0||s>1||t<-2||t>2||t==r||ts<0||ts>1)return 0;return v15.count(t!=-2);}
 template<class Students> bool v15_read(const Students&ss,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*parent,double*tg)const{if(k<0||size_t(k)>=v15_count(ss,r,s,t,ts))return false;return v15.read(t!=-2,k,c,m,x,o,y,parent,tg);}
 bool native_offer_enabled()const{return v16.enabled()&&!v16.archived();}
 bool native_r99_decision(int j,int&out)const{return v16.source_decision(j-1,j,out);}
 void grow_forward_frames(size_t n){if(!enabled()||n<frames.size())throw std::logic_error("forward source growth");frames.resize(n);}
 void enable_native_forward_state(){if(!v16.enabled()||v16.archived()||!v6||received>=0)throw std::logic_error("native forward state configuration");v6_source_state_replay=true;}
 bool native_offer(int j)const{int32_t p[2];return v16.source_parent(j-1,j,p);}
 void bind_v16(hgaovl16::OfferFn a,hgaovl16::StaticFn b,hgaovl16::PolicyFn c,hgaovl16::TeachFn d){if(!v15.enabled()||received>=0)throw std::logic_error("V16 requires V15");v16.bind(a,b,c,d);}
 template<class Students> void publish_v16(Students&){if(v16.enabled()){v16_published=v16.count(false);v16_matured=v16.count(true);}}
 template<class Students> size_t v16_count(const Students&ss,int r,int s,int t,int ts)const{if(!v16.enabled()||r<0||r>2||s<0||s>1||t<-2||t>2||t==r||ts<0||ts>1)return 0;return v16.count(t!=-2);}
 template<class Students> bool v16_read(const Students&ss,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*parent,double*tg)const{if(k<0||size_t(k)>=v16_count(ss,r,s,t,ts))return false;return v16.read(t!=-2,k,c,m,x,o,y,parent,tg);}
 void bind_v17(hgaovl17::StaticFn a,hgaovl17::PolicyFn b,hgaovl17::TeachFn c){if(!v16.enabled()||received>=0)throw std::logic_error("V17 requires V16");v17.bind(a,b,c);}
 template<class Students> void publish_v17(Students&ss){if(!v17.enabled())return;while(v17_published<v17.count(false)){for(auto&student:ss)for(auto&lane:student.aovl_source.sides)lane.v17_inputs.push_back(v17_published);++v17_published;}while(v17_matured<v17.count(true)){for(int b=0;b<3;b++)for(int s=0;s<2;s++){auto&lane=ss[b].aovl_source.sides[s];lane.v17_own.push_back(v17_matured);for(int t=0;t<3;t++)if(t!=b)for(int ts=0;ts<2;ts++)lane.v17_incoming[t][ts].push_back(v17_matured);}++v17_matured;}}
 template<class Students> size_t v17_count(const Students&ss,int r,int s,int t,int ts)const{if(!v17.enabled()||r<0||r>2||s<0||s>1||t<-2||t>2||t==r||ts<0||ts>1)return 0;auto&l=ss[r].aovl_source.sides[s];return t==-2?l.v17_inputs.size():t==-1?l.v17_own.size():l.v17_incoming[t][ts].size();}
 template<class Students> bool v17_read(const Students&ss,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*parent,double*tg)const{if(k<0||size_t(k)>=v17_count(ss,r,s,t,ts))return false;auto&l=ss[r].aovl_source.sides[s];return v17.read(t!=-2,(t==-2?l.v17_inputs:t==-1?l.v17_own:l.v17_incoming[t][ts])[k],c,m,x,o,y,parent,tg);}
 void bind_v18(hgaovl18::FrameFn a,hgaovl18::TeachFn b){if(!v17.enabled()||received>=0)throw std::logic_error("V18 requires V17");v18.bind(a,b);}
 template<class Students> void publish_v18(Students&ss){if(!v18.enabled())return;while(v18_published<v18.count(false)){for(auto&student:ss)for(auto&lane:student.aovl_source.sides)lane.v18_inputs.push_back(v18_published);++v18_published;}while(v18_matured<v18.count(true)){for(int b=0;b<3;b++)for(int s=0;s<2;s++){auto&lane=ss[b].aovl_source.sides[s];lane.v18_own.push_back(v18_matured);for(int t=0;t<3;t++)if(t!=b)for(int ts=0;ts<2;ts++)lane.v18_incoming[t][ts].push_back(v18_matured);}++v18_matured;}}
 template<class Students> size_t v18_count(const Students&ss,int r,int s,int t,int ts)const{if(!v18.enabled()||r<0||r>2||s<0||s>1||t<-2||t>2||t==r||ts<0||ts>1)return 0;auto&l=ss[r].aovl_source.sides[s];return t==-2?l.v18_inputs.size():t==-1?l.v18_own.size():l.v18_incoming[t][ts].size();}
 template<class Students> bool v18_read(const Students&ss,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,float*y,int32_t*parent,int32_t*tg)const{if(k<0||size_t(k)>=v18_count(ss,r,s,t,ts))return false;auto&l=ss[r].aovl_source.sides[s];return v18.read(t!=-2,(t==-2?l.v18_inputs:t==-1?l.v18_own:l.v18_incoming[t][ts])[k],c,m,x,o,y,parent,tg);}
 void bind_v19(hgaovl19::FrameFn a){if(!v18.enabled()||received>=0)throw std::logic_error("V18 requires V17");v19.bind(a);}
 template<class Students> void publish_v19(Students&ss){if(!v19.enabled())return;while(v19_published<v19.count(false)){for(auto&student:ss)for(auto&lane:student.aovl_source.sides)lane.v19_inputs.push_back(v19_published);++v19_published;}while(v19_matured<v19.count(true)){for(int b=0;b<3;b++)for(int s=0;s<2;s++){auto&lane=ss[b].aovl_source.sides[s];lane.v19_own.push_back(v19_matured);for(int t=0;t<3;t++)if(t!=b)for(int ts=0;ts<2;ts++)lane.v19_incoming[t][ts].push_back(v19_matured);}++v19_matured;}}
 template<class Students> size_t v19_count(const Students&ss,int r,int s,int t,int ts)const{if(!v19.enabled()||r<0||r>2||s<0||s>1||t<-2||t>2||t==r||ts<0||ts>1)return 0;auto&l=ss[r].aovl_source.sides[s];return t==-2?l.v19_inputs.size():t==-1?l.v19_own.size():l.v19_incoming[t][ts].size();}
 template<class Students> bool v19_read(const Students&ss,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,float*pr,int32_t*y,int32_t*parent)const{if(k<0||size_t(k)>=v19_count(ss,r,s,t,ts))return false;auto&l=ss[r].aovl_source.sides[s];return v19.read(t!=-2,(t==-2?l.v19_inputs:t==-1?l.v19_own:l.v19_incoming[t][ts])[k],c,m,x,o,pr,y,parent);}
 void bind_v20(hgaovl20::FrameFn a){if(!v19.enabled()||received>=0)throw std::logic_error("V18 requires V17");v20.bind(a);}
 template<class Students> void publish_v20(Students&ss){if(!v20.enabled())return;while(v20_published<v20.count(false)){for(auto&student:ss)for(auto&lane:student.aovl_source.sides)lane.v20_inputs.push_back(v20_published);++v20_published;}while(v20_matured<v20.count(true)){for(int b=0;b<3;b++)for(int s=0;s<2;s++){auto&lane=ss[b].aovl_source.sides[s];lane.v20_own.push_back(v20_matured);for(int t=0;t<3;t++)if(t!=b)for(int ts=0;ts<2;ts++)lane.v20_incoming[t][ts].push_back(v20_matured);}++v20_matured;}}
 template<class Students> size_t v20_count(const Students&ss,int r,int s,int t,int ts)const{if(!v20.enabled()||r<0||r>2||s<0||s>1||t<-2||t>2||t==r||ts<0||ts>1)return 0;auto&l=ss[r].aovl_source.sides[s];return t==-2?l.v20_inputs.size():t==-1?l.v20_own.size():l.v20_incoming[t][ts].size();}
 template<class Students> bool v20_read(const Students&ss,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,float*pr,float*y,int32_t*parent)const{if(k<0||size_t(k)>=v20_count(ss,r,s,t,ts))return false;auto&l=ss[r].aovl_source.sides[s];return v20.read(t!=-2,(t==-2?l.v20_inputs:t==-1?l.v20_own:l.v20_incoming[t][ts])[k],c,m,x,o,pr,y,parent);}
 void bind_v21(hgaovl21::FrameFn a,hgaovl21::TargetFn b){if(!v20.enabled()||received>=0)throw std::logic_error("V21 requires V20");v21.bind(a,b);}
 template<class Students> void publish_v21(Students&ss){if(!v21.enabled())return;while(v21_published<v21.count(false)){for(auto&student:ss)for(auto&lane:student.aovl_source.sides)lane.v21_inputs.push_back(v21_published);++v21_published;}while(v21_matured<v21.count(true)){for(int b=0;b<3;b++)for(int s=0;s<2;s++){auto&lane=ss[b].aovl_source.sides[s];lane.v21_own.push_back(v21_matured);for(int t=0;t<3;t++)if(t!=b)for(int ts=0;ts<2;ts++)lane.v21_incoming[t][ts].push_back(v21_matured);}++v21_matured;}}
 template<class Students> size_t v21_count(const Students&ss,int r,int s,int t,int ts)const{if(!v21.enabled()||r<0||r>2||s<0||s>1||t<-2||t>2||t==r||ts<0||ts>1)return 0;auto&l=ss[r].aovl_source.sides[s];return t==-2?l.v21_inputs.size():t==-1?l.v21_own.size():l.v21_incoming[t][ts].size();}
 template<class Students> bool v21_read(const Students&ss,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,float*pr,float*y,int32_t*parent)const{if(k<0||size_t(k)>=v21_count(ss,r,s,t,ts))return false;auto&l=ss[r].aovl_source.sides[s];return v21.read(t!=-2,(t==-2?l.v21_inputs:t==-1?l.v21_own:l.v21_incoming[t][ts])[k],c,m,x,o,pr,y,parent);}
 bool v12_targets(int d,int64_t c,double*x)const{return v12.targets_read(d,c,x);}
 bool v12_read(int d,int64_t c,int64_t*m,double*x,int32_t*f,int32_t*y)const{return v12.read(d,c,m,x,f,y);}
 void bind_v11_event(V11EventFn a,V11UnionFn b){if(!v11||!a||!b||v11_event_cb||received>=0)throw std::logic_error("V11 event bind");v11_event_cb=a;v11_union_cb=b;}
 void event_union_packet(const Q*q,int d,const Probe*now,const Event*event,V11Union&out){int month=aovl_source_month(q[d].t),m=month%12+1;std::vector<V6Row>nr;std::vector<float>ns,es;std::vector<EventRow>er;
  auto native=[&](const Probe&p,bool current){V6Row r{};r.dt=q[p.decision].t;r.f=current?d+1:p.fill;r.t=current?r.dt:q[p.fill].t;nr.push_back(r);for(int mode=0;mode<2;mode++){int k=98+563*mode+494;const float b=current?float(p.v7[326+48*mode]):p.v7_final[12+48*mode],score=current?float(p.v7[327+48*mode]):p.v7_final[13+48*mode];ns.insert(ns.end(),{b>=0?b:float(score>0),float(current?p.v10[1233+17*mode]:p.v10_final[9+17*mode]),float(p.v10[k]),float(p.v10[k+1])});}};
  for(;union_native_cursor<probes.size();union_native_cursor++){const auto&p=probes[union_native_cursor];if(p.fill<0||p.fill>d)break;if(p.fill==union_lastfill||aovl_source_month(q[p.decision].t)!=month)continue;union_lastfill=p.fill;native(p,false);}if(now)native(*now,true);
  auto add=[&](const Event&e,bool current){EventRow r{};r.dt=q[e.decision].t;r.t=current?r.dt:q[e.fill].t;r.f=current?d+1:e.fill;r.reason=e.reason;r.native=-1;er.push_back(r);for(int mode=0;mode<2;mode++){int k=71+30*mode+10;for(int i=0;i<6;i++)es.push_back(e.x[k+i]);}};
  for(;union_event_cursor<v11_events.size();union_event_cursor++){const auto&e=v11_events[union_event_cursor];if(e.fill<0||e.fill>d)break;if(aovl_source_month(q[e.decision].t)!=month)continue;add(e,false);}if(event)add(*event,true);
  if(!v11_union_cb(m,int(nr.size()),int(er.size()),now?0:1,nr.data(),ns.data(),er.data(),es.data(),out.data()))throw std::logic_error("V11 union original route");}
 size_t union_native_cursor=0,union_event_cursor=0;int union_lastfill=-1;
 void event_union(const Q*q,int d,const Probe*now,const Event*event,V11Union&out){
  if(!std::getenv("TL_EVENT_UNION_NATIVE"))throw std::logic_error("native union binding required");event_union_packet(q,d,now,event,out);
 }
 void native_event(const Q*q,int d,Probe&p){if(!v11_event_cb)return;auto&u=p.v11_event;u.kind=1;std::copy(v11_clock.x.begin(),v11_clock.x.end(),u.x.begin());u.x[60]=1;event_union(q,d,&p,nullptr,u.proposal);v12.decision(q,d,0,u.x.data(),u.proposal.data());}
 void v16_observe(const Q*q,int j){if(!v16.enabled())return;int32_t mask[2]={0,0},par[2]={-1,-1};if(j>0&&!v16.archived()&&aovl_source_month(q[j-1].t)==aovl_source_month(q[j].t)){int d=j-1;int m=aovl_source_month(q[d].t);auto add=[&](int src,int side){if(side>=0&&side<=1)mask[side]|=1<<src;};
  int64_t meta[5];double x[631];int32_t o[28],y[15];if(v12.read(d,j,meta,x,o,y)&&meta[1]==j){par[0]=o[8];par[1]=o[19];add(0,par[0]);add(1,par[1]);}
  if(v16_v4_month!=m){v16_v4_slots.fill(-1);v16_v4_month=m;}auto pr=std::lower_bound(probes.begin(),probes.end(),d,[](const Probe&p,int k){return p.decision<k;});if(pr!=probes.end()&&pr->decision==d&&pr->fill==j&&pr->v4[328]>.5f){for(auto &slot:v16_v4_slots)if(slot<q[d].t){if(q[j].t-q[d].t>2000)slot=q[d].t+2000;else{slot=q[j].t+30000;add(2,int(pr->v4[325]));}break;}}
  int32_t sides[2]={-1,-1};v13.v16_new_offer(d,j,sides);add(3,sides[0]);add(4,sides[1]);sides[0]=sides[1]=-1;v14.v16_new_offer(d,j,sides);add(5,sides[0]);add(6,sides[1]);sides[0]=sides[1]=-1;v15.v16_new_offer(d,j,sides);add(7,sides[0]);add(8,sides[1]);}
  v16.observe(q,j,mask,par,evidence);}
 void event_observe(const Q*q,int j,bool nat){if(!v11_event_cb)return;{auto timing=profiling.time(9);v12.observe(q,j,evidence);}
  for(auto it=v11_event_pending.begin();it!=v11_event_pending.end();){auto&e=v11_events[*it];if(aovl_source_month(q[e.decision].t)!=aovl_source_month(q[j].t)){it=v11_event_pending.erase(it);continue;}if(e.fill<0){if(j!=e.decision+1)throw std::logic_error("V11 event fill");e.fill=j;for(int k=0;k<14;k++)e.final[k]=q[j].t-q[e.decision].t>2000?-1:e.proposal[k];}if(e.ready<0&&q[j].t>q[e.fill].t+30000){int32_t a[3];if(!aovl11_peak_received(q,j+1,e.fill,a))throw std::logic_error("V11 event path witness");e.ready=j;e.valid=a[0];e.y[0]=a[1];e.y[1]=a[2];}if(e.ready>=0&&q[j].t>=q[e.fill].t+32000){e.teacher=j;v11_event_publish_ready.insert(*it);it=v11_event_pending.erase(it);}else ++it;}
  int reason=v11_clock.advance(q,j,nat);if(reason){Event e;e.decision=j;e.reason=reason;if(!v11_event_cb(aovl_source_month(q[j].t)%12+1,reason,v11_clock.x.data(),e.x.data()))throw std::logic_error("V11 event frozen heads");event_union(q,j,nullptr,&e,e.proposal);v12.decision(q,j,reason,v11_clock.x.data(),e.proposal.data());v11_event_pending.insert(v11_events.size());v11_events.push_back(e);}{auto timing=profiling.time(10);v13.observe(q,j,nat?0:reason?1:2,v12,evidence);}{auto timing=profiling.time(11);v14.observe(q,j,v13,evidence);}{auto timing=profiling.time(12);v15.observe(q,j,v14,v13,evidence);}{auto timing=profiling.time(13);v16_observe(q,j);}{auto timing=profiling.time(14);v17.observe(q,j,v14,v16,evidence);}{auto timing=profiling.time(15);v18.observe(q,j,v17,evidence);}{auto timing=profiling.time(16);v19.observe(q,j,v17,evidence);}{auto timing=profiling.time(17);v20.observe(q,j,v19,v17);}{auto timing=profiling.time(18);v21.observe(q,j,v20,v17,v18,evidence);}}
 template<class Students> void publish_events(Students&ss){if(!v11_event_cb)return;while(v11_published<v11_events.size()){for(auto&student:ss)for(auto&lane:student.aovl_source.sides)lane.event_inputs.push_back(v11_published);v11_published++;}for(auto k:v11_event_publish_ready){for(int b=0;b<3;b++)for(int s=0;s<2;s++){auto&lane=ss[b].aovl_source.sides[s];lane.event_own.push_back(k);for(int t=0;t<3;t++)if(t!=b)for(int ts=0;ts<2;ts++)lane.event_incoming[t][ts].push_back(k);}}v11_event_publish_ready.clear();}
 template<class Students> size_t event_count(const Students&ss,int r,int s,int t,int ts)const{if(!v11_event_cb||r<0||r>2||s<0||s>1||t<-2||t>2||t==r||ts<0||ts>1)return 0;const auto&l=ss[r].aovl_source.sides[s];return t==-2?l.event_inputs.size():t==-1?l.event_own.size():l.event_incoming[t][ts].size();}
 template<class Students> bool event_read(const Students&ss,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*y,int32_t*p,int32_t*f)const{if(k<0||size_t(k)>=event_count(ss,r,s,t,ts)||c>received||c<0||!m||!x||!y||!p||!f)return false;const auto&l=ss[r].aovl_source.sides[s];const auto&e=v11_events[(t==-2?l.event_inputs:t==-1?l.event_own:l.event_incoming[t][ts])[k]];if(e.decision>c||(t>=-1&&(e.teacher<0||e.teacher>=c)))return false;m[0]=e.decision;m[1]=e.fill<=c?e.fill:-1;m[2]=e.reason;m[3]=e.ready>=0&&e.ready<=c?e.ready:-1;m[4]=e.teacher>=0&&e.teacher<=c?e.teacher:-1;m[5]=m[3]>=0?e.valid:-1;std::copy(e.x.begin(),e.x.end(),x);std::copy(e.proposal.begin(),e.proposal.end(),p);if(m[1]>=0)std::copy(e.final.begin(),e.final.end(),f);else std::fill(f,f+14,-2);if(m[3]>=0)std::copy(e.y.begin(),e.y.end(),y);else std::fill(y,y+2,-100000);return true;}
 bool event_native_probe(size_t k,int64_t c,int64_t*m,float*x,int32_t*p,int32_t*f)const{if(!v11_event_cb||k>=probes.size()||c>received||!m||!x||!p||!f)return false;auto&z=probes[k];auto&e=z.v11_event;if(z.decision>c||e.kind!=1)return false;m[0]=z.decision;m[1]=e.filled<=c?e.filled:-1;m[2]=e.kind;std::copy(e.x.begin(),e.x.end(),x);std::copy(e.proposal.begin(),e.proposal.end(),p);if(m[1]>=0)std::copy(e.final.begin(),e.final.end(),f);else std::fill(f,f+14,-2);return true;}
 bool event_frame(size_t k,int64_t c,int64_t*m,float*x,int32_t*p,int32_t*f)const{if(!v11_event_cb||k>=frames.size()||c>received||!m||!x||!p||!f)return false;const auto&z=frames[k];const auto&e=z.v11_event;if(z.decision<0||z.decision>c)return false;m[0]=z.decision;m[1]=e.filled<=c?e.filled:-1;m[2]=e.kind;std::copy(e.x.begin(),e.x.end(),x);std::copy(e.proposal.begin(),e.proposal.end(),p);if(m[1]>=0)std::copy(e.final.begin(),e.final.end(),f);else std::fill(f,f+14,-2);return true;}
 template<class Students> bool event_frame_decision(const Students&ss,int r,int s,int i,int64_t c,int64_t*m,float*x,int32_t*p,int32_t*f)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return event_frame(v[i],c,m,x,p,f);}
 template<class Students> bool event_frame_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,int64_t*m,float*x,int32_t*p,int32_t*f)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return event_frame(z.id/2,c,m,x,p,f);}
 void bind_v11(V11StaticFn a,V11PolicyFn b){if(!v10||!a||!b||v11||received>=0)throw std::logic_error("V11 bind");v11=a;v11policy=b;}

 void compute_v11(const Q*q,int d,const V6&z,const V7&y,const V10&w,V11&out){auto timing=profiling.time(8);
  int month=strict_source_bundle(q[d].t),m=month%12+1;std::array<float,370>geo{};if(!aovl11_event_received(q,d+1,geo.data()))throw std::logic_error("V11 geometry");
  auto&rows=recent_scratch.rows;auto&parent=recent_scratch.parent;auto&stat=recent_scratch.stat;rows.clear();parent.clear();stat.clear();
  auto add=[&](int dd,int f,const V6&zz,const float*yy,const V10&ww,const V11&vv,const V4Horizon*hp,const V10Path*path,int64_t ready,const int32_t*ff){V6Row r{};r.dt=q[dd].t;r.t=f<=d?q[f].t:r.dt;r.f=f;for(int k=0;k<12;k++)r.p[k]=zz[443+k];for(int k=0;k<5;k++)r.g[k]=int(zz[455+k]);for(int mode=0;mode<2;mode++){for(int k=0;k<4;k++)parent.push_back(yy[(12*mode+3)*4+k]);parent.push_back(ff?ff[17*mode+9]:ww[1224+17*mode+9]);}if(hp&&path&&ready>=0&&ready<=d&&hp->h30>=0&&hp->h30<=d&&r.t+32000<=q[d].t){r.valid=hp->a30[11];r.y[0]=(*path)[0];r.y[1]=(*path)[6];}rows.push_back(r);if(m>1){for(int mode=0;mode<2;mode++){int a=881+160*mode;for(int i=148;i<160;i++)stat.push_back(vv[a+i]);for(int i=877;i<881;i++)stat.push_back(vv[i]);}}};
  recent_sources.each(q,d,probes,[&](const auto&p){if(aovl_source_month(q[p.decision].t)!=month)return false;if(p.v11_filled!=p.fill)throw std::logic_error("V11 parent fill");add(p.decision,p.fill,p.v6,p.v7_final.data(),p.v10,p.v11,&p.v4path,&p.v10_path,p.v10_ready,p.v10_final.data());return true;});
  std::array<float,96>pp{};std::copy(y.begin()+314,y.end(),pp.begin());add(d,d+1,z,pp.data(),w,out,nullptr,nullptr,-1,nullptr);int n=int(rows.size());if(!v11(m,&rows.back(),parent.data()+10*(n-1),w.data(),geo.data(),out.data()))throw std::logic_error("V11 original static");
  if(m>1)for(int mode=0;mode<2;mode++){int a=881+160*mode;for(int k=0;k<12;k++)stat[stat.size()-32+16*mode+k]=out[a+148+k];for(int k=0;k<4;k++)stat[stat.size()-32+16*mode+12+k]=out[877+k];}
  if(!v11policy(m,n,rows.data(),parent.data(),stat.data(),out.data()+1201))throw std::logic_error("V11 original route");
 }
 static void v11_finalize(const Q*q,int d,int j,const V11&z,V11Final&out){if(j!=d+1)throw std::logic_error("V11 fill");for(int k=0;k<18;k++)out[k]=q[j].t-q[d].t>2000?-1:int(z[1201+k]);}
 static void v10_finalize(const Q*q,int d,int j,const V10&z,V10Final&out){if(j!=d+1)throw std::logic_error("V10 fill");for(int k=0;k<34;k++)out[k]=q[j].t-q[d].t>2000?-1:int(z[1224+k]);}
 static void v9_finalize(const Q*q,int d,int j,const V9&z,V9Final&out){if(j!=d+1)throw std::logic_error("V9 fill");for(int m=0;m<2;m++)for(int k=0;k<9;k++)out[9*m+k]=q[j].t-q[d].t>2000?-1:int(z[942+39*m+30+k]);}
 template<class T> static bool v9_path_copy(const T&f,int64_t c,int64_t*ready,int32_t*x){if(!ready||!x)return false;*ready=(f.v9_ready>=0&&f.v9_ready<=c)?f.v9_ready:-1;if(*ready>=0)std::copy(f.v9_path.begin(),f.v9_path.end(),x);else std::fill(x,x+8,-100000);return true;}
 bool v9_read(size_t k,int64_t c,double*x)const{if(!v9||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c)return false;std::copy(f.v9.begin(),f.v9.end(),x);return true;}
 template<class Students> bool v9_decision(const Students&ss,int r,int s,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v9_read(v[i],c,x);}
 template<class Students> bool v9_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v9_read(z.id/2,c,x);}
 bool v9_probe(size_t k,int64_t c,double*x)const{if(!v9||k>=probes.size()||c>received||c<0||!x)return false;auto&f=probes[k];if(f.decision<0||f.decision>c)return false;std::copy(f.v9.begin(),f.v9.end(),x);return true;}
 bool v9_final_read(size_t k,int64_t c,int32_t*x)const{if(!v9||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.v9_filled<0||f.v9_filled>c)return false;std::copy(f.v9_final.begin(),f.v9_final.end(),x);return true;}
 template<class Students> bool v9_final_decision(const Students&ss,int r,int s,int i,int64_t c,int32_t*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v9_final_read(v[i],c,x);}
 template<class Students> bool v9_final_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,int32_t*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v9_final_read(z.id/2,c,x);}
 bool v9_final_probe(size_t k,int64_t c,int32_t*x)const{if(!v9||k>=probes.size()||c>received||c<0||!x)return false;auto&f=probes[k];if(f.v9_filled<0||f.v9_filled>c)return false;std::copy(f.v9_final.begin(),f.v9_final.end(),x);return true;}
 bool v9_path_read(size_t k,int64_t c,int64_t*ready,int32_t*x)const{if(!v9||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c)return false;return v9_path_copy(f,c,ready,x);}
 template<class Students> bool v9_path_decision(const Students&ss,int r,int s,int i,int64_t c,int64_t*ready,int32_t*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v9_path_read(v[i],c,ready,x);}
 template<class Students> bool v9_path_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,int64_t*ready,int32_t*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v9_path_read(z.id/2,c,ready,x);}
 bool v9_path_probe(size_t k,int64_t c,int64_t*ready,int32_t*x)const{if(!v9||k>=probes.size()||c>received||c<0||!x)return false;auto&f=probes[k];if(f.decision<0||f.decision>c)return false;return v9_path_copy(f,c,ready,x);}
 template<class T> static bool v10_path_copy(const T&f,int64_t c,int64_t*ready,int32_t*x){if(!ready||!x)return false;*ready=(f.v10_ready>=0&&f.v10_ready<=c)?f.v10_ready:-1;if(*ready>=0)std::copy(f.v10_path.begin(),f.v10_path.end(),x);else std::fill(x,x+12,-100000);return true;}
 bool v10_read(size_t k,int64_t c,double*x)const{if(!v10||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c)return false;std::copy(f.v10.begin(),f.v10.end(),x);return true;}
 template<class Students> bool v10_decision(const Students&ss,int r,int s,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v10_read(v[i],c,x);}
 template<class Students> bool v10_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v10_read(z.id/2,c,x);}
 bool v10_probe(size_t k,int64_t c,double*x)const{if(!v10||k>=probes.size()||c>received||c<0||!x)return false;auto&f=probes[k];if(f.decision<0||f.decision>c)return false;std::copy(f.v10.begin(),f.v10.end(),x);return true;}
 bool v10_final_read(size_t k,int64_t c,int32_t*x)const{if(!v10||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.v10_filled<0||f.v10_filled>c)return false;std::copy(f.v10_final.begin(),f.v10_final.end(),x);return true;}
 template<class Students> bool v10_final_decision(const Students&ss,int r,int s,int i,int64_t c,int32_t*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v10_final_read(v[i],c,x);}
 template<class Students> bool v10_final_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,int32_t*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v10_final_read(z.id/2,c,x);}
 bool v10_final_probe(size_t k,int64_t c,int32_t*x)const{if(!v10||k>=probes.size()||c>received||c<0||!x)return false;auto&f=probes[k];if(f.v10_filled<0||f.v10_filled>c)return false;std::copy(f.v10_final.begin(),f.v10_final.end(),x);return true;}
 bool v11_read(size_t k,int64_t c,double*x)const{if(!v11||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c)return false;std::copy(f.v11.begin(),f.v11.end(),x);return true;}
 template<class Students> bool v11_decision(const Students&ss,int r,int s,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v11_read(v[i],c,x);}
 template<class Students> bool v11_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v11_read(z.id/2,c,x);}
 bool v11_probe(size_t k,int64_t c,double*x)const{if(!v11||k>=probes.size()||c>received||c<0||!x)return false;auto&f=probes[k];if(f.decision<0||f.decision>c)return false;std::copy(f.v11.begin(),f.v11.end(),x);return true;}
 bool v11_final_read(size_t k,int64_t c,int32_t*x)const{if(!v11||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.v11_filled<0||f.v11_filled>c)return false;std::copy(f.v11_final.begin(),f.v11_final.end(),x);return true;}
 template<class Students> bool v11_final_decision(const Students&ss,int r,int s,int i,int64_t c,int32_t*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v11_final_read(v[i],c,x);}
 template<class Students> bool v11_final_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,int32_t*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v11_final_read(z.id/2,c,x);}
 bool v11_final_probe(size_t k,int64_t c,int32_t*x)const{if(!v11||k>=probes.size()||c>received||c<0||!x)return false;auto&f=probes[k];if(f.v11_filled<0||f.v11_filled>c)return false;std::copy(f.v11_final.begin(),f.v11_final.end(),x);return true;}
 bool v10_path_read(size_t k,int64_t c,int64_t*ready,int32_t*x)const{if(!v10||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c)return false;return v10_path_copy(f,c,ready,x);}
 template<class Students> bool v10_path_decision(const Students&ss,int r,int s,int i,int64_t c,int64_t*ready,int32_t*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v10_path_read(v[i],c,ready,x);}
 template<class Students> bool v10_path_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,int64_t*ready,int32_t*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v10_path_read(z.id/2,c,ready,x);}
 bool v10_path_probe(size_t k,int64_t c,int64_t*ready,int32_t*x)const{if(!v10||k>=probes.size()||c>received||c<0||!x)return false;auto&f=probes[k];if(f.decision<0||f.decision>c)return false;return v10_path_copy(f,c,ready,x);}
 void bind_v8(V8Fn fn){if(!v7||!fn||v8||received>=0)throw std::logic_error("V8 bind");v8=fn;}
 void compute_v8_reference(const Q*q,int d,const V6&z,const V7&y,V8&out){
  int month=aovl_source_month(q[d].t);int m=month%12+1;std::array<float,72>geo{};if(!aovl8_event_received(q,d+1,geo.data())||!v8(m,z.data(),y.data(),geo.data(),out.data()))throw std::logic_error("V8 source feature binding");
  std::vector<V6Row>rows;std::vector<V8Feature>features;std::array<std::vector<V8Head>,2>heads;std::array<std::array<std::vector<V7Out>,4>,2>parents;std::array<std::array<int64_t,3>,4>slots;for(auto&v:slots)v.fill(-1);int last=-1;
  auto add=[&](int dd,int fill,const V6&zz,const V8&xx,const float*parent,const V4Horizon*path,bool prior){V6Row r{};r.dt=q[dd].t;r.t=prior?q[fill].t:r.dt;r.f=fill;r.base_side=zz[443]>.5;for(int k=0;k<12;k++)r.p[k]=zz[443+k];for(int k=0;k<5;k++)r.g[k]=int(zz[455+k]);if(path&&path->h30>=0&&path->h30<=d&&r.t+32000<=q[d].t){r.valid=path->a30[11];r.y[0]=path->a30[1];r.y[1]=path->a30[6];}rows.push_back(r);V8Feature f{};for(int k=0;k<72;k++)f.f[k]=xx[k];features.push_back(f);
   for(int mode=0;mode<2;mode++){V8Head h{};for(int k=0;k<12;k++)h.p[k]=xx[211*mode+187+k];heads[mode].push_back(h);int ids[]={3,0,1,6};for(int k=0;k<4;k++){int i=4*(12*mode+ids[k]);parents[mode][k].push_back({int(parent[i]),parent[i+1],parent[i+2],parent[i+3]});}if(prior&&m>1&&aovl_source_month(r.dt)==month)for(int v=0;v<2;v++){int off=211*mode;double sc=xx[off+205+v],th=xx[off+209+v];if(sc<th)continue;auto&ss=slots[2*mode+v];for(auto&slot:ss)if(slot<r.dt){slot=r.t-r.dt>2000?r.dt+2000:r.t+30000;break;}}}
  };
  for(auto&p:probes){if(p.fill<0||p.fill>d||p.fill==last)continue;last=p.fill;if(p.v7_filled!=p.fill||p.v8_filled!=p.fill)throw std::logic_error("V8 parent fill missing");add(p.decision,p.fill,p.v6,p.v8,p.v7_final.data(),&p.v4path,true);}
  std::array<float,96>pp{};std::copy(y.begin()+314,y.end(),pp.begin());add(d,d+1,z,out,pp.data(),nullptr,false);
  for(int mode=0;mode<2;mode++){int off=211*mode;std::array<float,48>res{};auto&b=parents[mode];auto&h=heads[mode];if(!aovl8_router_received(rows.data(),h.data(),b[0].data(),int(rows.size()),res.data())||!aovl8_experts_received(rows.data(),h.data(),features.data(),b[0].data(),b[1].data(),b[2].data(),b[3].data(),int(rows.size()),res.data()+24))throw std::logic_error("V8 original policy prefix");auto base=b[0].back();for(int v=0;v<2;v++){int k=32+4*v;double sc=out[off+203+v];res[k]=-1;if(base.side>=0){res[k]=sc>0?1-base.side:base.side;res[k+1]=float(sc);}k=40+4*v;if(m==1){res[k]=base.side;res[k+1]=base.score;res[k+2]=base.actual;res[k+3]=base.virt;}else{double score=out[off+205+v];res[k]=-1;res[k+1]=float(score);if(score>=out[off+209+v])for(auto slot:slots[2*mode+v])if(slot<q[d].t){res[k]=out[off+207+v];break;}}}std::copy(res.begin(),res.end(),out.begin()+424+48*mode);}
 }
 static void v8_finalize(const Q*q,int d,int j,const V8&z,std::array<float,96>&a){if(j!=d+1)throw std::logic_error("V8 next quote");std::copy(z.begin()+424,z.end(),a.begin());if(q[j].t-q[d].t>2000)for(int k=0;k<24;k++){a[4*k]=-1;if(k%12<10)for(int c=1;c<4;c++)a[4*k+c]=0;}}
 void advance_v8_stress(const Q*q,int j){auto go=[&](auto&pending,auto&collection){for(auto it=pending.begin();it!=pending.end();){auto&f=collection[*it];int d=f.decision;if(j<=d){++it;continue;}bool done=true;int delays[]={100,250,500};for(int k=0;k<3;k++){auto&a=f.v8_stress[k];if(a.fill<0&&q[j].t>=q[d].t+delays[k])a.fill=j;if(a.fill>=0&&a.ready<0&&q[j].t>q[a.fill].t+30000){if(!aovl8_peak_received(q,j+1,a.fill,a.grade.data()))throw std::logic_error("V8 delayed witness");if(q[a.fill].t-q[d].t>2000)a.grade[0]=0;a.ready=j;}done&=a.ready>=0;}if(done)it=pending.erase(it);else ++it;}};go(v8_frames,frames);go(v8_probes,probes);}
 static bool v8_stress_read(const V8Stresses&s,int64_t c,int64_t*m,int32_t*x){if(!m||!x)return false;for(int k=0;k<3;k++){auto&a=s[k];m[2*k]=a.fill>=0&&a.fill<=c?a.fill:-1;m[2*k+1]=a.ready>=0&&a.ready<=c?a.ready:-1;for(int v=0;v<3;v++)x[3*k+v]=m[2*k+1]>=0?a.grade[v]:(v==0?-1:-100000);}return true;}
 template<class Students> bool v8_stress_decision(const Students&ss,int r,int s,int i,int64_t c,int64_t*m,int32_t*x)const{if(!v8||r<0||r>2||s<0||s>1||i<0||c<0||c>received)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;auto&f=frames[v[i]];return f.decision<=c&&v8_stress_read(f.v8_stress,c,m,x);}
 template<class Students> bool v8_stress_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,int64_t*m,int32_t*x)const{if(!v8||r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0||c<0||c>received)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v8_stress_read(frames[z.id/2].v8_stress,c,m,x);}
 bool v8_stress_probe(size_t k,int64_t c,int64_t*m,int32_t*x)const{if(!v8||k>=probes.size()||c<0||c>received||probes[k].decision>c)return false;return v8_stress_read(probes[k].v8_stress,c,m,x);}
 bool v8_read(size_t k,int64_t c,double*x)const{if(!v8||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c||!f.v5_ready)return false;std::copy(f.v8.begin(),f.v8.end(),x);return true;}
 template<class Students> bool v8_decision(const Students&ss,int r,int s,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v8_read(v[i],c,x);}
 template<class Students> bool v8_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v8_read(z.id/2,c,x);}
 bool v8_probe(size_t k,int64_t c,double*x)const{if(!v8||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.v8.begin(),p.v8.end(),x);return true;}
 bool v8_final_read(size_t k,int64_t c,float*x)const{if(!v8||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.v8_filled<0||f.v8_filled>c)return false;std::copy(f.v8_final.begin(),f.v8_final.end(),x);return true;}
 template<class Students> bool v8_final_decision(const Students&ss,int r,int s,int i,int64_t c,float*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v8_final_read(v[i],c,x);}
 template<class Students> bool v8_final_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,float*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v8_final_read(z.id/2,c,x);}
 bool v8_final_probe(size_t k,int64_t c,float*x)const{if(!v8||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.v8_filled<0||p.v8_filled>c)return false;std::copy(p.v8_final.begin(),p.v8_final.end(),x);return true;}
 void bind_v6(V6Fn fn,double threshold){if(!local||!fn||v6||received>=0||!std::isfinite(threshold))throw std::logic_error("v6 bind");v6=fn;v6_threshold=threshold;}
 #ifdef HGAOVL_RESEARCH_SOURCE_REPLAY
 void enable_v6_source_state_replay(){if(!v6||received>=0||!probes.empty()||seen!=0)throw std::logic_error("V6 source replay must be configured before quotes");v6_source_state_replay=true;}
 #endif
 void compute_v6_reference(const Q*q,int d,const R2&x,const V5&v,V6&out){
  std::array<float,180> g{};if(aovl6_geometry_received(q,d+1,g.data())!=1||v6(v.data()+132,x.data(),g.data(),out.data())!=1)throw std::logic_error("V6 original features");
  std::array<float,64> a{};v6_policy(q,d,d,out,a);std::copy(a.begin(),a.end(),out.begin()+460);
 }

 using FastPlane=tl_event_policy::Plane;using FastInput=tl_event_policy::Input;
 tl_event_policy::PlaneHolder source_plane;FastInput current_source{};bool source_fast=false;
 uint64_t source_checks[3]{},source_fallback=0;
 bool source_check()const{static const bool check=std::getenv("TL_EVENT_POLICY_CHECK")!=nullptr;return check;}
 static FastInput base_input(const Q*q,int d,int f,const V6&x,size_t id=0){
  FastInput a{};a.id=id;a.row.dt=q[d].t;a.row.t=f>d&&f!=d+1?q[f].t:a.row.dt;a.row.f=f;a.row.base_side=x[443]>.5;
  for(int k=0;k<12;k++)a.row.p[k]=x[443+k];for(int k=0;k<5;k++)a.row.g[k]=int(x[455+k]);for(int k=0;k<54;k++)a.f.x[k]=x[389+k];return a;
 }
 static void input7(FastInput&a,const V7&v,const float*pp){
  for(int mode=0;mode<2;mode++){for(int k=0;k<14;k++)a.h[mode].p[k]=v[278+14*mode+k];int k=mode?8:10;a.par7[mode]={int(pp[4*k]),pp[4*k+1],pp[4*k+2],pp[4*k+3]};}
 }
 static void input8(FastInput&a,const V8&v,const float*pp){
  for(int k=0;k<72;k++)a.geo.f[k]=v[k];
  for(int md=0;md<2;md++){int off=211*md;for(int k=0;k<12;k++)a.p8[md].p[k]=v[off+187+k];int ids[]={3,0,1,6};for(int k=0;k<4;k++){int j=4*(12*md+ids[k]);a.par8[md][k]={int(pp[j]),pp[j+1],pp[j+2],pp[j+3]};}
   for(int k=0;k<2;k++){a.robust[md][k]=v[off+203+k];a.score[md][k]=v[off+205+k];a.side[md][k]=v[off+207+k];a.threshold[md][k]=v[off+209+k];}}
 }
 void source_compare(int family,const float*x,const double*y,int n){
  for(int k=0;k<n;k++){if(x[k]!=float(y[k])){fprintf(stderr,"event policy V%d field %d got %.12g expected %.12g\n",family+6,k,float(y[k]),x[k]);throw std::logic_error("event policy exact parity");}source_checks[family]++;}
 }
 void compute_v6(const Q*q,int d,const R2&x,const V5&v,V6&out){auto timing=profiling.time(3);
  if(!v7||!v8||!v6_source_state_replay)return compute_v6_reference(q,d,x,v,out);
  if(!source_plane)source_plane=std::make_unique<FastPlane>();
  auto make=[&](size_t i){const auto&p=probes[i];auto a=base_input(q,p.decision,p.fill,p.v6,i);a.row.t=q[p.fill].t;input7(a,p.v7,p.v6_final.data());input8(a,p.v8,p.v7_final.data());return a;};
  auto label=[&](size_t i,V6Row&r){const auto&p=probes[i];if(p.v4path.h30>=0&&p.v4path.h30<=d&&r.t+32000<=q[d].t){r.valid=p.v4path.a30[11];r.y[0]=p.v4path.a30[1];r.y[1]=p.v4path.a30[6];}};
  source_fast=source_plane->begin(d,q[d].t,probes,make,label,v6_threshold);
  if(!source_fast){source_fallback++;return compute_v6_reference(q,d,x,v,out);}
  std::array<float,180>g{};if(aovl6_geometry_received(q,d+1,g.data())!=1||v6(v.data()+132,x.data(),g.data(),out.data())!=1)throw std::logic_error("V6 original features");
  current_source=base_input(q,d,d+1,out);float a[64];source_plane->stage6(current_source,v6_threshold,a);std::copy_n(a,64,out.begin()+460);
  if(source_check()){std::array<float,64>ref{};v6_policy(q,d,d,out,ref);source_compare(0,ref.data(),out.data()+460,64);}
 }
 void compute_v7(const Q*q,int d,const V5&v,const V6&z,V7&out){auto timing=profiling.time(4);
  if(!source_fast)return compute_v7_reference(q,d,v,z,out);
  std::array<float,192>geo{};if(aovl7_geometry_received(q,d+1,geo.data())!=1||v7(v.data()+342,z.data(),geo.data(),out.data())!=1)throw std::logic_error("V7 original head binding");
  float p[64];std::copy(z.begin()+460,z.end(),p);input7(current_source,out,p);float a[96];source_plane->stage7(current_source,a);std::copy_n(a,96,out.begin()+314);
  if(source_check()){V7 ref{};compute_v7_reference(q,d,v,z,ref);float r[96];std::copy(ref.begin()+314,ref.end(),r);source_compare(1,r,out.data()+314,96);}
 }
 void compute_v8(const Q*q,int d,const V6&z,const V7&y,V8&out){auto timing=profiling.time(5);
  if(!source_fast)return compute_v8_reference(q,d,z,y,out);
  int m=aovl_source_month(q[d].t)%12+1;std::array<float,72>geo{};if(!aovl8_event_received(q,d+1,geo.data())||!v8(m,z.data(),y.data(),geo.data(),out.data()))throw std::logic_error("V8 original source feature");
  float p[96];std::copy(y.begin()+314,y.end(),p);input8(current_source,out,p);float a[96];source_plane->stage8(current_source,a);std::copy_n(a,96,out.begin()+424);source_plane->end();source_fast=false;
  if(source_check()){V8 ref{};compute_v8_reference(q,d,z,y,ref);float r[96];std::copy(ref.begin()+424,ref.end(),r);source_compare(2,r,out.data()+424,96);}
 }
 void v6_policy(const Q*q,int d,int frontier,const V6&out,std::array<float,64>&a){
  std::vector<V6Row> rows;std::vector<V6Feature> fs;int64_t slots[3]={-1,-1,-1};int last=-1;
  auto add=[&](int decision,int fill,const V6&z,const V4Horizon*path){V6Row r{};V6Feature f{};r.dt=q[decision].t;r.t=fill<=frontier?q[fill].t:r.dt;r.f=fill;r.base_side=z[443]>.5;for(int k=0;k<12;k++)r.p[k]=z[443+k];for(int k=0;k<5;k++)r.g[k]=int(z[455+k]);for(int k=0;k<54;k++)f.x[k]=z[389+k];
   if(path&&path->h30>=0&&path->h30<=d&&r.t+32000<=q[d].t){r.valid=path->a30[11];r.y[0]=path->a30[1];r.y[1]=path->a30[6];}
   if(r.p[1+r.base_side]>=v6_threshold){for(int k=0;k<3;k++)if(slots[k]<r.dt){if(r.t-r.dt>2000)slots[k]=r.dt+2000;else{r.sel=1;slots[k]=r.t+30000;}break;}}
   rows.push_back(r);fs.push_back(f);};
  for(const auto&p:probes){if(p.fill<0||p.fill>d||p.fill==last||aovl_source_month(q[p.decision].t)!=aovl_source_month(q[d].t))continue;last=p.fill;add(p.decision,p.fill,p.v6,&p.v4path);}
  add(d,d+1,out,nullptr);int ok=0;
  if(v6_source_state_replay)ok=aovl6_policy_source_replay_received(rows.data(),fs.data(),int(rows.size()),a.data());else
  ok=aovl6_policy_received(rows.data(),fs.data(),int(rows.size()),a.data());if(!ok)throw std::logic_error("V6 policy prefix");
 }
 bool v6_read(size_t k,int64_t c,double*x)const{if(!v6||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c||!f.v5_ready)return false;std::copy(f.v6.begin(),f.v6.end(),x);return true;}
 template<class Students> bool v6_decision(const Students&ss,int r,int s,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v6_read(v[i],c,x);}
 template<class Students> bool v6_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v6_read(z.id/2,c,x);}
 bool v6_probe(size_t k,int64_t c,double*x)const{if(!v6||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.v6.begin(),p.v6.end(),x);return true;}
 // Original fixed/dynamic replay admits a provisional proposal only when next-quote latency <= 2000 ms.
 // All score fields are computed at decision time and independent of current fill latency.
 static void v6_finalize(const Q*q,int d,int j,const V6&z,std::array<float,64>&a){if(j!=d+1)throw std::logic_error("V6 next quote ordinal");std::copy(z.begin()+460,z.end(),a.begin());if(q[j].t-q[d].t>2000)for(int k=0;k<16;k++)a[4*k]=-1;}
 bool v6_final_read(size_t k,int64_t c,float*x)const{if(!v6||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.v6_filled<0||f.v6_filled>c)return false;std::copy(f.v6_final.begin(),f.v6_final.end(),x);return true;}
 template<class Students> bool v6_final_decision(const Students&ss,int r,int s,int i,int64_t c,float*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v6_final_read(v[i],c,x);}
 template<class Students> bool v6_final_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,float*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v6_final_read(z.id/2,c,x);}
 bool v6_final_probe(size_t k,int64_t c,float*x)const{if(!v6||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.v6_filled<0||p.v6_filled>c)return false;std::copy(p.v6_final.begin(),p.v6_final.end(),x);return true;}
 void bind_local(LocalFn fn){if(!transition||!fn||local||received>=0)throw std::logic_error("local bind");local=fn;}
 void receive_mature_v5(const Q*q,int d){auto&w=matureV5;if(w.frontier>=0)throw std::logic_error("unconsumed V5 maturity delta");w.frontier=d;int64_t prev=d>0?q[d-1].t:q[d].t;w.meta.push_back(prev);w.meta.push_back(0);for(;w.cursor<probes.size();++w.cursor){auto&p=probes[w.cursor];if(p.fill<0||p.fill>d||q[p.fill].t+32000>q[d].t||p.v4path.h30<0||p.v4path.h30>d)break;if(p.fill==w.last)continue;w.last=p.fill;if(d>0&&p.v4path.h30<=d-1&&q[p.fill].t+32000<=prev)++w.meta[1];w.meta.insert(w.meta.end(),{q[p.decision].t,q[p.fill].t,p.fill});w.data.insert(w.data.end(),p.v5.begin()+391,p.v5.begin()+411);w.seq.push_back(p.local[106]);w.seq.insert(w.seq.end(),p.local.begin()+111,p.local.begin()+115);w.label.insert(w.label.end(),p.v4path.a30.begin(),p.v4path.a30.end());}}
 void compute_local(const Q*q,int d,const V5&v,V5Local&out){auto timing=profiling.time(2);auto&w=matureV5;if(w.frontier!=d)throw std::logic_error("V5 delta frontier");int n=(w.meta.size()-2)/3,k=0;if(!local(q[d].t,d,v.data()+342,v.data()+132,n,w.meta.empty()?nullptr:w.meta.data()+3*k,w.data.empty()?nullptr:w.data.data()+30*k,w.seq.empty()?nullptr:w.seq.data()+210*k,w.label.empty()?nullptr:w.label.data()+12*k,out.data()))throw std::logic_error("resident local evidence");w.clear();}

 bool local_read(size_t k,int64_t c,double*x)const{if(!local||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c||!f.v5_ready)return false;std::copy(f.local.begin(),f.local.end(),x);return true;}
 template<class Students> bool local_decision(const Students&ss,int r,int s,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return local_read(v[i],c,x);}
 template<class Students> bool local_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return local_read(z.id/2,c,x);}
 bool local_probe(size_t k,int64_t c,double*x)const{if(!local||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.local.begin(),p.local.end(),x);return true;}
 void compute_v5(const Q*q,int d,const R2&x,const V4&v,V5&out){auto timing=profiling.time(1);
  std::array<float,210>seq{};if(!aovl5_sequence_received(q,d+1,seq.data()))throw std::logic_error("sequence scanner");if(!local)throw std::logic_error("V5 cooperative local authority required");receive_mature_v5(q,d);auto&w=matureV5;int n=(w.meta.size()-2)/3,k=0;
  if(!v5(q[d].t,d,x.data(),seq.data(),v.data(),n,w.meta.empty()?nullptr:w.meta.data()+3*k,w.data.empty()?nullptr:w.data.data()+30*k,w.label.empty()?nullptr:w.label.data()+12*k,out.data()))throw std::logic_error("resident V5 evidence");
  for(int i=0;i<210;i++)if(out[132+i]!=seq[i])throw std::logic_error("V5 sequence parity");
 }

 static void verify_v4_router(V4&v){std::array<float,131> x{};std::copy_n(v.begin(),131,x.begin());auto d=aovl30::decide(x);if(d.side!=int(v[325])||d.propose!=bool(v[328])||std::abs(d.score-v[326])>2e-6||std::abs(d.sell_direction_probability-v[327])>2e-6)throw std::logic_error("V4 original native router parity");v[325]=d.side;v[326]=float(d.score);v[327]=float(d.sell_direction_probability);v[328]=d.propose;for(int j=0;j<17;j++){double a=aovl30::intercept[j];for(int k=0;k<131;k++)a+=aovl30::weights[j][k]*x[k];double h=aovl30::sigmoid(a);if(std::abs(h-v[131+j])>2e-6)throw std::logic_error("V4 native head parity");v[131+j]=float(h);}}
 void advance_v4path(const Q*q,int j,int f,V4Horizon&h){if(!v4path||f<0)return;if(h.h15<0&&q[j].t>q[f].t+15000){if(v4path(q,j+1,f,h.a15.data())!=1)throw std::logic_error("V4 original 15s path");h.h15=j;}if(h.h30<0&&q[j].t>q[f].t+30000){if(v4path(q,j+1,f,h.a30.data())!=1)throw std::logic_error("V4 original 30s path");h.h30=j;}}
 bool read_v4path(const V4Horizon&h,int which,int64_t c,int32_t*x)const{if(!v4path||!x||c>received||c<0||(which!=15&&which!=30))return false;if(which==15){if(h.h15<0||h.h15>=c)return false;std::fill(x,x+12,-100000);x[0]=h.a15[0];x[3]=h.a15[3];x[5]=h.a15[5];x[8]=h.a15[8];x[10]=h.a15[10];x[11]=0;return true;}if(h.h30<0||h.h30>=c)return false;std::copy(h.a30.begin(),h.a30.end(),x);return true;}
 bool v4_probe_path(size_t k,int which,int64_t c,int32_t*x)const{return k<probes.size()&&read_v4path(probes[k].v4path,which,c,x);}
 template<class Students> bool v4_lane_path(const Students&students,int r,int s,int t,int ts,int i,int which,int64_t c,int32_t*x)const{if(r<0||r>=3||s<0||s>=2||t<-1||t>=3||t==r||ts<0||ts>=2||i<0)return false;const auto&lane=students[r].aovl_source.sides[s];const auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;const auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return read_v4path(z.v4path,which,c,x);}

 void bind_r3(R3Fn f,ExecFn e,MemFn m){if(!r2||r3||!f||!e||received>=0||!probes.empty())throw std::logic_error("R3 bind");r3=f;exec=e;mem=m;}
 bool extended_read(size_t k,int64_t c,float*x,float*y)const{if(!r3||k>=frames.size()||c>received||!x||!y)return false;auto&f=frames[k];if(!f.r3_ready||f.decision>c)return false;std::copy(f.r3.begin(),f.r3.end(),x);std::fill(y,y+8,std::numeric_limits<float>::quiet_NaN());if(f.r4_ready)std::copy(f.r4.begin(),f.r4.end(),y);return true;}
 // Selection semantics from original score.py and online.py. No admission authority.
 static void selected(const R3&v,const R4&w,bool has4,int32_t*out){out[0]=v[5]>v[4];out[1]=v[2*out[0]+1]>v[2*out[0]];out[2]=1;out[3]=has4?int(w[7]>w[6]):-1;out[4]=has4?1:-1;}
 template<class Students> bool r34_decision(const Students&students,int r,int s,int i,int64_t c,float*x,float*y,int32_t*a)const{
  if(!r3||r<0||r>=3||s<0||s>=2||i<0||!a)return false;auto&v=students[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;auto k=v[i];if(!extended_read(k,c,x,y))return false;const auto&f=frames[k];selected(f.r3,f.r4,f.r4_ready,a);return true;}
 template<class Students> bool r34_lane(const Students&students,int r,int s,int t,int ts,int i,int64_t c,float*x,float*y,int32_t*a,float*cash,int32_t*e)const{
  if(!r3||r<0||r>=3||s<0||s>=2||t<-1||t>=3||t==r||ts<0||ts>=2||i<0||!a||!cash||!e)return false;auto&lane=students[r].aovl_source.sides[s];const auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;const auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;size_t k=z.id/2;if(!extended_read(k,c,x,y))return false;const auto&f=frames[k];selected(f.r3,f.r4,f.r4_ready,a);std::fill(cash,cash+4,std::numeric_limits<float>::quiet_NaN());std::fill(e,e+4,-1);exec_read(v[i],c,cash,e);return true;}
 bool probe_action(size_t k,int64_t c,int32_t*a)const{if(!r3||k>=probes.size()||c>received||!a||probes[k].decision>c)return false;auto&p=probes[k];selected(p.r3,p.r4,mem!=nullptr,a);return true;}
 bool exec_read(size_t k,int64_t c,float*x,int32_t*e)const{if(!r3||k<records.first_index()||k>=records.size()||c>received||!x||!e)return false;auto&z=records[k];if(!z.exec_ready||z.path_ready>=c)return false;std::copy(z.exec.begin(),z.exec.end(),x);std::copy(z.exits.begin(),z.exits.end(),e);return true;}
 bool probe_extended(size_t k,int64_t c,float*x,float*y,float*z,int32_t*e)const{if(!r3||k>=probes.size()||c>received||!x||!y||!z||!e)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.r3.begin(),p.r3.end(),x);std::fill(y,y+8,std::numeric_limits<float>::quiet_NaN());if(mem)std::copy(p.r4.begin(),p.r4.end(),y);std::fill(z,z+4,std::numeric_limits<float>::quiet_NaN());std::fill(e,e+4,-1);if(p.ready>=0&&p.ready<c){std::copy(p.exec.begin(),p.exec.end(),z);std::copy(p.exits.begin(),p.exits.end(),e);}return true;}
 bool enabled()const{return history!=nullptr;}
 bool has_r1()const{return r1!=nullptr;}
 void bind_r2(R1Fn f){if(!r1||!f||r2||received>=0)throw std::logic_error("R2 bind");r2=f;}
 bool r2_read(size_t k,int64_t cutoff,float*out)const{if(!r2||!out||k>=frames.size()||cutoff>received)return false;const auto&f=frames[k];if(!f.r2_ready||f.decision>cutoff)return false;std::copy(f.r2.begin(),f.r2.end(),out);return true;}
 size_t probe_count()const{return probes.size();}
 bool probe_read(size_t k,int64_t cutoff,int64_t*m,float*x,float*y,int32_t*meta)const{if(!r2||k>=probes.size()||cutoff>received||!m||!x||!y||!meta)return false;const auto&p=probes[k];if(p.decision>cutoff)return false;m[0]=p.decision;m[1]=p.fill<=cutoff?p.fill:-1;m[2]=p.kind;m[3]=p.ready>=0&&p.ready<cutoff?p.ready:-1;std::copy(p.x.begin(),p.x.end(),x);std::fill(y,y+24,std::numeric_limits<float>::quiet_NaN());meta[0]=meta[1]=0;if(m[3]>=0){std::copy(p.y.begin(),p.y.end(),y);std::copy(p.meta.begin(),p.meta.end(),meta);}return true;}

 void bind(size_t n,HistFn h,OracleFn o,GradeFn g,R1Fn f,R1LabelFn l){if(enabled()||!n||!h||!o||!g||bool(f)!=bool(l))throw std::logic_error("AOVL source bind");history=h;oracle=o;grade=g;r1=f;r1label=l;frames.resize(n);}
 template<class Students> void decision(int k,int d,const Q*q,Students&students){if(!enabled())return;auto&f=frames.at(k);if(f.decision>=0||d<0||d<received)throw std::logic_error("AOVL decision chronology");if(history(q,d+1,f.history.data())!=1)throw std::logic_error("original V1 history failed");for(double v:f.history)if(!std::isfinite(v))throw std::logic_error("V1 history nonfinite");f.decision=d;
 if(r1){if(r1(q,d+1,f.r1.data())!=1)throw std::logic_error("original R1 scanner/head failed");for(float v:f.r1)if(!std::isfinite(v))throw std::logic_error("R1 source nonfinite");f.r1_ready=true;}const Probe* source=nullptr;for(auto it=probes.rbegin();it!=probes.rend();++it){if(it->decision<d)break;if(it->decision==d){source=&*it;break;}}
 if(source&&r2){const auto&p=*source;f.r2=p.x;f.r2_ready=true;if(r3){f.r3=p.r3;f.r3_ready=true;if(mem){f.r4=p.r4;f.r4_ready=true;}}
 if(r5a){f.r5a=p.r5a;f.r5a_ready=true;}if(r5b){f.r5b=p.r5b;f.r5b_ready=true;}if(r5cde){f.r5cde=p.r5cde;f.r5cde_ready=true;}if(v4){f.v4=p.v4;f.v4_ready=true;}
 if(v5){f.v5=p.v5;f.v5_ready=true;if(local)f.local=p.local;if(v6){f.v6=p.v6;v6_pending_frames.insert(k);if(v7){f.v7=p.v7;if(v8){f.v8=p.v8;if(v9){f.v9=p.v9;v9_pending_frames.insert(k);if(v10){f.v10=p.v10;v10_pending_frames.insert(k);if(v11)f.v11=p.v11;}}v8_frames.insert(k);}}}if(transition)transition_frames.insert(k);}
 }else{if(r2){if(r2(q,d+1,f.r2.data())!=1)throw std::logic_error("R2 original scanner/head failed");f.r2_ready=true;}if(r3){if(r3(f.r2.data(),f.r3.data())!=1)throw std::logic_error("R3 heads failed");f.r3_ready=true;if(mem){memory(q,d,f.r2,f.r4);f.r4_ready=true;}}if(r5a){if(!f.r2_ready||r5a(q,d+1,f.r2.data(),f.r5a.data())!=1)throw std::logic_error("R5A original formula");f.r5a_ready=true;}if(r5b){if(!f.r5a_ready||r5b(q,d+1,f.r2.data(),f.r5b.data())!=1)throw std::logic_error("R5B original formula");f.r5b_ready=true;}if(r5cde){if(!f.r5b_ready||r5cde(q,d+1,f.r2.data(),f.r5b.data(),f.r5cde.data())!=1)throw std::logic_error("R5CDE original formula");f.r5cde_ready=true;}if(v4){if(!f.r5cde_ready||v4(d,f.r2.data(),f.r3.data(),f.r4.data(),f.r5a.data(),f.r5b.data(),f.r5cde.data(),f.v4.data())!=1)throw std::logic_error("V4 original fusion");verify_v4_router(f.v4);f.v4_ready=true;}if(v5){if(!f.v4_ready)throw std::logic_error("V5 V4 dependency");compute_v5(q,d,f.r2,f.v4,f.v5);if(local)compute_local(q,d,f.v5,f.local);if(v6){compute_v6(q,d,f.r2,f.v5,f.v6);v6_pending_frames.insert(k);if(v7){compute_v7(q,d,f.v5,f.v6,f.v7);if(v8){compute_v8(q,d,f.v6,f.v7,f.v8);if(v9){compute_v9(q,d,f.v6,f.v7,f.v8,f.v9);v9_pending_frames.insert(k);if(v10){compute_v10(q,d,f.v6,f.v7,f.v8,f.v9,f.v10);v10_pending_frames.insert(k);if(v11)compute_v11(q,d,f.v6,f.v7,f.v10,f.v11);}}v8_frames.insert(k);}}}f.v5_ready=true;if(transition)transition_frames.insert(k);}}if(v11_event_cb){auto&e=f.v11_event;e.proposal.fill(-2);e.final.fill(-2);if(!probes.empty()&&probes.back().decision==d)e=probes.back().v11_event;else if(!v11_events.empty()&&v11_events.back().decision==d){auto&v=v11_events.back();e.kind=2;std::copy_n(v.x.begin(),64,e.x.begin());e.proposal=v.proposal;}}for(auto&student:students)for(auto&lane:student.aovl_source.sides)lane.decisions.push_back(k);if(source_received==d+1)finalize_source_frames(q,d+1);}
 void observe_probes(const Q*q,int j){evidence.begin(j,q[j].t);{auto timing=profiling.time(19);advance_transitions(q,j);} if(r2){
  // Source scan.cpp's exact independent clock/event selection, prior quote.
  {auto timing=profiling.time(21);for(int id:probe_agenda.ready(q[j].t)){auto&p=probes[id];if(p.fill<0){p.fill=j;probe_agenda.filled(id,q[j].t,bool(v4path));if(v11_event_cb&&p.v11_event.kind==1){auto&e=p.v11_event;e.filled=j;for(int k=0;k<14;k++)e.final[k]=q[j].t-q[p.decision].t>2000?-1:e.proposal[k];}if(v6){v6_finalize(q,p.decision,j,p.v6,p.v6_final);p.v6_filled=j;if(v7){v7_finalize(q,p.decision,j,p.v7,p.v7_final);p.v7_filled=j;if(v8){v8_finalize(q,p.decision,j,p.v8,p.v8_final);p.v8_filled=j;if(v9){v9_finalize(q,p.decision,j,p.v9,p.v9_final);p.v9_filled=j;if(v10){v10_finalize(q,p.decision,j,p.v10,p.v10_final);p.v10_filled=j;if(v11){v11_finalize(q,p.decision,j,p.v11,p.v11_final);p.v11_filled=j;}}}}}}}advance_v4path(q,j,p.fill,p.v4path);if(q[j].t>q[p.fill].t+30000){if(r1label(q,j+1,p.fill,p.y.data(),p.meta.data())!=1)throw std::logic_error("R2 probe original labels");if(exec&&exec(q,j+1,p.fill,p.x.data(),p.exec.data(),p.exits.data())!=1)throw std::logic_error("R3 probe execution failed");p.ready=j;if(v9){p.v9_path=evidence.packet(SourceQuoteView(q,j+1),p.fill,p.fill,j).v9;p.v9_ready=j;if(v10){p.v10_path=evidence.packet(SourceQuoteView(q,j+1),p.fill,p.fill,j).v10;p.v10_ready=j;}}}}
  } int64_t evbucket=q[j].t/30000;int evmid=q[j].b+q[j].a;bool evnat=evbucket!=bucket||(q[j].t-last_event>=15000&&(last_event<0||std::abs(evmid-event_mid)>=200));event_observe(q,j,evnat);
  auto add_probe=[&](int kind){if(!probes.empty()&&probes.back().decision==j){Probe p=probes.back();p.kind=kind;if(v8)v8_probes.insert(probes.size());probe_agenda.expect_fill(probes.size());if(transition)transition_probes.insert(probes.size());probes.push_back(std::move(p));return;}Probe p;p.decision=j;p.kind=kind;if(r2(q,j+1,p.x.data())!=1)throw std::logic_error("R2 probe causal features");if(r3){if(r3(p.x.data(),p.r3.data())!=1)throw std::logic_error("R3 probe heads failed");if(mem)memory(q,j,p.x,p.r4);}if(r5a&&r5a(q,j+1,p.x.data(),p.r5a.data())!=1)throw std::logic_error("R5A probe");if(r5b&&r5b(q,j+1,p.x.data(),p.r5b.data())!=1)throw std::logic_error("R5B original probe");if(r5cde&&r5cde(q,j+1,p.x.data(),p.r5b.data(),p.r5cde.data())!=1)throw std::logic_error("R5CDE original probe");if(v4){if(v4(j,p.x.data(),p.r3.data(),p.r4.data(),p.r5a.data(),p.r5b.data(),p.r5cde.data(),p.v4.data())!=1)throw std::logic_error("V4 original probe");verify_v4_router(p.v4);}if(v5){compute_v5(q,j,p.x,p.v4,p.v5);if(local)compute_local(q,j,p.v5,p.local);if(v6){compute_v6(q,j,p.x,p.v5,p.v6);if(v7){compute_v7(q,j,p.v5,p.v6,p.v7);if(v8){compute_v8(q,j,p.v6,p.v7,p.v8);if(v9){compute_v9(q,j,p.v6,p.v7,p.v8,p.v9);if(v10){compute_v10(q,j,p.v6,p.v7,p.v8,p.v9,p.v10);if(v11)compute_v11(q,j,p.v6,p.v7,p.v10,p.v11);}}v8_probes.insert(probes.size());}}}}if(v11_event_cb){if(!probes.empty()&&probes.back().decision==j)p.v11_event=probes.back().v11_event;else native_event(q,j,p);}probe_agenda.expect_fill(probes.size());if(transition)transition_probes.insert(probes.size());probes.push_back(p);};
  int64_t z=q[j].t/30000;int m=q[j].b+q[j].a;if(z!=bucket){add_probe(1);bucket=z;}if(q[j].t-last_event>=15000&&(last_event<0||std::abs(m-event_mid)>=200)){add_probe(2);last_event=q[j].t;event_mid=m;}
 }
 if(v8){auto timing=profiling.time(20);advance_v8_stress(q,j);}
 if(v9)for(auto it=v9_pending_frames.begin();it!=v9_pending_frames.end();){auto&f=frames[*it];int fill=int(f.decision+1);if(j>fill&&q[j].t>q[fill].t+30000){f.v9_path=evidence.packet(SourceQuoteView(q,j+1),fill,fill,j).v9;f.v9_ready=j;it=v9_pending_frames.erase(it);}else ++it;}
 if(v10)for(auto it=v10_pending_frames.begin();it!=v10_pending_frames.end();){auto&f=frames[*it];int fill=int(f.decision+1);if(j>fill&&q[j].t>q[fill].t+30000){f.v10_path=evidence.packet(SourceQuoteView(q,j+1),fill,fill,j).v10;f.v10_ready=j;it=v10_pending_frames.erase(it);}else ++it;}
 }
 void finalize_source_frames(const Q*q,int j){
 if(v6)for(auto it=v6_pending_frames.begin();it!=v6_pending_frames.end();){auto&f=frames[*it];if(f.decision+1>j){++it;continue;}if(f.decision+1!=j)throw std::logic_error("V6 fill frontier");v6_finalize(q,f.decision,j,f.v6,f.v6_final);f.v6_filled=j;if(v7){v7_finalize(q,f.decision,j,f.v7,f.v7_final);f.v7_filled=j;if(v8){v8_finalize(q,f.decision,j,f.v8,f.v8_final);f.v8_filled=j;if(v9){v9_finalize(q,f.decision,j,f.v9,f.v9_final);f.v9_filled=j;if(v10){v10_finalize(q,f.decision,j,f.v10,f.v10_final);f.v10_filled=j;if(v11){v11_finalize(q,f.decision,j,f.v11,f.v11_final);f.v11_filled=j;if(v11_event_cb&&f.v11_event.kind){auto&e=f.v11_event;e.filled=j;for(int k=0;k<14;k++)e.final[k]=q[j].t-q[f.decision].t>2000?-1:e.proposal[k];}}}}}}it=v6_pending_frames.erase(it);}
 }
 // Original quote-only proposal/feature advancement. The independent source clock
 // may advance to the received execution quote before the order is routed. The
 // book clock remains at the preceding quote until actual execution/settlement.
 template<class Students> void advance_sources(const Q*q,int j,Students&students){
 if(!enabled())return;if(j==source_received)return;
 if(j<=source_received)throw std::logic_error("AOVL source frontier");
 finalize_source_frames(q,j);
 observe_probes(q,j);publish_events(students);publish_v13(students);publish_v14(students);publish_v15(students);publish_v16(students);publish_v17(students);publish_v18(students);publish_v19(students);publish_v20(students);publish_v21(students);
 source_received=j;
 }
 template<class Students> void prefill_sources(const Q*q,int j,Students&students){
 if(!enabled()||!v16.enabled())return;
 if(received>=0&&received!=j-1)throw std::logic_error("AOVL prefill book frontier");
 advance_sources(q,j,students);
 }
 template<class Students> void observe(const Q*q,int j,const hg41::Ledger&dual,const maxloss::Ledger&loss,Students&students){
 if(!enabled())return;if(j<=received||dual.last!=j||loss.last!=j||dual.size()!=loss.size())throw std::logic_error("AOVL book frontier");
 advance_sources(q,j,students);received=j;
 const size_t prior_first=records.first_index();
 while(records.first_index()<dual.first_index()){
   record_report.append(records[records.first_index()]);records.pop_front();
 }
 if(prior_first!=records.first_index()){
   auto prune=[&](auto&v){v.erase(std::remove_if(v.begin(),v.end(),[&](auto i){return size_t(i)<records.first_index();}),v.end());};
   for(auto&student:students)for(auto&side:student.aovl_source.sides){prune(side.own);for(auto&book:side.incoming)for(auto&v:book)prune(v);}
 }

 for(;seen<dual.size();++seen){const auto&a=dual.actual[seen];const auto&l=loss.anchor_at(seen);if(a.id!=l.id||a.fill!=l.fill||a.side!=l.side||a.units!=l.units||a.ms!=l.ms||a.bid!=l.bid||a.ask!=l.ask)throw std::logic_error("AOVL anchor mismatch");auto&f=frames.at(a.id/2);if(f.decision!=a.fill-1)throw std::logic_error("AOVL source missing at actual anchor");Record z;z.id=a.id;z.fill=a.fill;z.decision=f.decision;z.actual_side=a.side;z.units=a.units;records.push_back(z);pending.insert(seen);}
 for(auto it=pending.begin();it!=pending.end();){size_t k=*it;if(k<dual.first_index()){it=pending.erase(it);continue;}auto&z=records[k];const auto&a=dual.actual[k];const auto&p=dual.perfect[k];const auto&l=loss.virtual_at(k);advance_v4path(q,j,a.fill,z.v4path);std::array<std::array<bool,2>,3> before{};for(int b=0;b<3;b++)for(int s=0;s<2;s++)before[b][s]=available(z,b,s);
  if(z.actual_ready<0&&a.settle>=0){if(a.settle!=j||a.total_cash!=a.unit_cash*a.units)throw std::logic_error("AOVL actual settlement");z.actual_ready=j;z.actual_cash=a.unit_cash;if(v21.enabled()&&hgobserved::observed_path(q,a,z.observed)){if(v21.observed_basis(a.fill-1,z.observed.basis.data())&&v21.observed_target(a.side,z.observed.raw.data(),z.observed.cols.data(),z.observed.payload.data()))z.observed.ready=j;else z.observed.reason=6;}}
  if(z.path_ready<0&&p.mature>=0){if(p.mature!=j||l.mature!=j||q[j].t<=a.ms+30000)throw std::logic_error("AOVL strict received witness");if(oracle(q,j+1,a.fill,z.path.data(),z.meta.data())!=1||!z.meta[1]||z.meta[4]>j)throw std::logic_error("V1 original oracle failed");z.path_ready=j;z.raw_valid=z.meta[0]>0;z.strict_valid=p.strict_covered&&l.strict_covered;for(int s=0;s<2;s++){z.strict_profit[s]=p.strict_peak[s];z.strict_loss[s]=-l.strict_peak[s];}if(exec){if(exec(q,j+1,a.fill,frames.at(a.id/2).r2.data(),z.exec.data(),z.exits.data())!=1)throw std::logic_error("R3 anchor execution failed");z.exec_ready=true;}
   if(z.raw_valid){for(int s=0;s<2;s++){auto*x=z.path.data()+12*s;if(x[0]!=p.peak[s]||x[1]!=p.exit[s]||x[3]!=-l.peak[s])throw std::logic_error("V1 raw extrema mismatch");}}
   if(r1label){if(r1label(q,j+1,a.fill,z.r1_label.data(),z.r1_meta.data())!=1)throw std::logic_error("R1 original labels failed");z.r1_label_ready=j;z.r1_valid=z.r1_meta[0]&&z.r1_meta[1]<=2000;if(z.r1_valid)for(int s=0;s<2;s++)if(z.r1_label[s*12]!=z.path[s*12])throw std::logic_error("R1 native peak mismatch");}}
  // Existing six directional recipients own their own and peer input bindings.
  // Each record uses shared immutable source coordinates, no copy of labels
  // into causal features. No learning/fitting is triggered by attaching them.
  for(int b=0;b<3;b++)for(int s=0;s<2;s++)if(available(z,b,s)&&!before[b][s])students[b].aovl_source.sides[s].own.push_back(k);
  for(int r=0;r<3;r++)for(int t=0;t<3;t++)if(t!=r)for(int rs=0;rs<2;rs++)for(int ts=0;ts<2;ts++)if(available(z,t,ts)&&available(z,r,rs)&&!(before[t][ts]&&before[r][rs]))students[r].aovl_source.sides[rs].incoming[t][ts].push_back(k);
  if(z.actual_ready>=0&&z.path_ready>=0){if(grade(a.id,a.side,a.unit_cash,a.ms,a.settle_ms,a.fill,a.settle,z.path.data(),z.meta.data(),z.grade.data())!=1)throw std::logic_error("original V1 grader failed");z.grade_ready=j;it=pending.erase(it);}else ++it;
 }
 }
 template<class Students> bool decision_read(const Students&students,int r,int s,int index,int64_t cutoff,int64_t*out,double*hist,float*r1out)const{
  if(!enabled()||r<0||r>=3||s<0||s>=2||index<0||cutoff>received||!out||!hist||!r1out)return false;const auto&lane=students[r].aovl_source.sides[s];if(size_t(index)>=lane.decisions.size())return false;int64_t k=lane.decisions[index];const auto&f=frames.at(k);if(f.decision<0||f.decision>cutoff)return false;out[0]=k;out[1]=f.decision;out[2]=r;out[3]=s;out[4]=f.r1_ready;std::copy(f.history.begin(),f.history.end(),hist);std::fill(r1out,r1out+134,std::numeric_limits<float>::quiet_NaN());if(f.r1_ready)std::copy(f.r1.begin(),f.r1.end(),r1out);return true;}
 template<class Students> size_t observed_count(const Students&ss,int r,int rs,int t,int ts)const{if(!v21.enabled()||r<0||r>2||rs<0||rs>1||t<-1||t>2||t==r||ts<0||ts>1||(r!=0&&t!=0))return 0;const auto&l=ss[r].aovl_source.sides[rs];const auto&v=t<0?l.own:l.incoming[t][ts];size_t n=0;for(auto k:v)if(records[k].observed.ready>=0)++n;return n;}
 template<class Students> bool observed_read(const Students&ss,int r,int rs,int t,int ts,int index,int64_t c,int64_t*m,float*x,float*raw,float*y,int32_t*cols)const{if(index<0||size_t(index)>=observed_count(ss,r,rs,t,ts)||c<0||c>received||!m||!x||!raw||!y||!cols)return false;const auto&l=ss[r].aovl_source.sides[rs];const auto&v=t<0?l.own:l.incoming[t][ts];for(auto k:v){const auto&z=records[k];const auto&o=z.observed;if(o.ready<0)continue;if(index--)continue;if(o.ready>=c||maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;auto cash=[&](int b,int s){return b==0?z.actual_cash:int64_t(z.path[s*12+(b==1?0:3)]);};m[0]=z.id;m[1]=z.fill;m[2]=z.decision;m[3]=o.ready;m[4]=z.actual_side;m[5]=o.duration;m[6]=z.actual_cash;m[7]=z.units;m[8]=r;m[9]=rs;m[10]=t;m[11]=ts;m[12]=t<0?-1:maturity(z,t);m[13]=t<0?0:cash(t,ts);m[14]=maturity(z,r);m[15]=cash(r,rs);std::copy(o.basis.begin(),o.basis.end(),x);std::copy(o.raw.begin(),o.raw.end(),raw);std::copy(o.payload.begin(),o.payload.end(),y);std::copy(o.cols.begin(),o.cols.end(),cols);return true;}return false;}
 // R99 original three-book target domains, with a strict 120s received window.
 // No hypothetical targets enter Actual; no fitted state is modified here.
 bool r99_target(const Record&z,int b,int side,int64_t c,float*y)const{
  if(!available(z,b,side)||maturity(z,b)>=c||z.fill>=c)return false;
  if(b==0){y[0]=float(z.actual_cash)/100.f;y[1]=z.actual_cash>0;return true;}
  if(!z.strict_valid)return false;auto &w=b==1?z.strict_profit:z.strict_loss;double a=w[0],v=w[1];if(b==2){a=-a;v=-v;}if(std::max(a,v)<=0||a==v)return false;y[0]=side==int(v>a);y[1]=std::numeric_limits<float>::quiet_NaN();return true;
 }
 template<class Students> bool r99_evidence(const Students&ss,const Q*q,int r,int rs,int t,int ts,int k,int64_t c,int64_t*m,float*x,float*y,float*peer)const{
  if(!q||!m||!x||!y||!peer||c<0||c>received||r<0||r>2||rs<0||rs>1||t<-1||t>2||t==r||ts<0||ts>1||k<0)return false;
  const auto&l=ss[r].aovl_source.sides[rs];const auto&v=t<0?l.own:l.incoming[t][ts];if(size_t(k)>=v.size())return false;const auto&z=records[v[k]];
  if(z.fill>=c||q[z.fill].t<=q[c].t-120000||!r99_target(z,r,rs,c,y)||!v16.r99_basis(z.decision,c,rs,x))return false;
  if(t>=0&&!r99_target(z,t,ts,c,peer))return false;if(t<0)peer[0]=peer[1]=std::numeric_limits<float>::quiet_NaN();
  m[0]=z.id;m[1]=z.fill;m[2]=z.decision;m[3]=maturity(z,r);m[4]=t<0?-1:maturity(z,t);m[5]=r;m[6]=rs;m[7]=t;m[8]=ts;m[9]=q[z.fill].t;m[10]=q[c].t;m[11]=r==0?2:1;m[12]=t<0?0:t==0?2:1;return true;
 }
 // R61 original side basis and destructive-path calibration target. No
 // out-of-fit prediction or Mode5 calibration may be manufactured here.
 template<class Students> bool r61_evidence(const Students&ss,const Q*q,int r,int rs,int t,int ts,int k,int64_t c,int64_t*m,float*x,int32_t*worst)const{
  if(!q||!m||!x||!worst||c<0||c>received||r<0||r>2||rs<0||rs>1||t<-1||t>2||t==r||ts<0||ts>1||k<0)return false;
  if(r!=2&&t!=2)return false;const auto&l=ss[r].aovl_source.sides[rs];const auto&v=t<0?l.own:l.incoming[t][ts];if(size_t(k)>=v.size())return false;const auto&z=records[v[k]];
  if(!z.strict_valid||z.path_ready<0||z.path_ready>=c||!available(z,r,rs)||maturity(z,r)>=c||(t>=0&&(!available(z,t,ts)||maturity(z,t)>=c)))return false;
  int32_t group,parent;if(!v12.r61_basis(z.decision,c,rs,x,&group,&parent))return false;
  worst[0]=int32_t(z.strict_loss[0]);worst[1]=int32_t(z.strict_loss[1]);m[0]=z.id;m[1]=z.fill;m[2]=z.decision;m[3]=z.path_ready;m[4]=group;m[5]=parent;m[6]=r;m[7]=rs;m[8]=t;m[9]=ts;m[10]=q[z.decision].t;m[11]=q[z.path_ready].t;m[12]=z.actual_side;return true;
 }
 size_t count()const{return records.size();}size_t decisions()const{return frames.size();}
 const Frame& frame(size_t k)const{return frames.at(k);}const Record& record(size_t k)const{return records.at(k);}
 Record report_record(size_t k)const{return k<records.first_index()?record_report.read(k):records.at(k);}
 size_t resident_records()const{return records.resident();}
 template<class Students> size_t size(const Students&students,int r,int rs,int t,int ts)const {auto&x=students.at(r).aovl_source.sides.at(rs);return t<0?x.own.size():x.incoming.at(t).at(ts).size();}
 // Retrieve recipient-owned evidence at a strict received cutoff. Same native
 // account identity, source history and independent signed economic outcome.
 template<class Students> bool read(const Students&students,int r,int rs,int t,int ts,size_t i,int64_t cutoff,int64_t*out,double*hist,double*path,float*r1out)const{
  if(!enabled()||cutoff>received||cutoff<0||r<0||r>2||rs<0||rs>1||t<-1||t>2||t==r||ts<0||ts>1||!out||!hist||!path||!r1out)return false;
  auto&lane=students[r].aovl_source.sides[rs];auto&v=t<0?lane.own:lane.incoming[t][ts];if(i>=v.size())return false;auto&z=records.at(v[i]);if(maturity(z,r)>=cutoff||(t>=0&&maturity(z,t)>=cutoff))return false;const auto&f=frames.at(z.id/2);if(f.decision>=cutoff)return false;
  auto cash=[&](int b,int s){return b==0?double(z.actual_cash):z.path[s*12+(b==1?0:3)];};
  out[0]=z.id;out[1]=z.fill;out[2]=z.decision;out[3]=r;out[4]=rs;out[5]=maturity(z,r);out[6]=int64_t(cash(r,rs));out[7]=z.units;out[8]=t;out[9]=ts;out[10]=t<0?-1:maturity(z,t);out[11]=t<0?0:int64_t(cash(t,ts));out[12]=z.path_ready>=0&&z.path_ready<cutoff;out[13]=z.r1_label_ready>=0&&z.r1_label_ready<cutoff&&z.r1_valid;
  std::copy(f.history.begin(),f.history.end(),hist);std::fill(path,path+24,std::numeric_limits<double>::quiet_NaN());if(out[12])std::copy(z.path.begin(),z.path.end(),path);std::fill(r1out,r1out+134,std::numeric_limits<float>::quiet_NaN());if(f.r1_ready)std::copy(f.r1.begin(),f.r1.end(),r1out);return true;
 }
};
}
