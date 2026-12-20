#include <map>
// Single chronological quote stream. Frozen event scores are causal features only.
// No supplied exit ordinal, realized future value, coverage mask, or future exit timestamp.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <vector>
#include <limits>
#include <climits>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "governor.hpp"
#include "dual_ledger.hpp"
#include "max_loss_ledger.hpp"
struct Q {int64_t t; int32_t b,a;};
static_assert(sizeof(Q)==16);
#include "sensing.hpp"
#include "topology.hpp"
#include "specialist.hpp"
#include "source_month.hpp"
#include "cooperative_learning.hpp"
#include "route_connection.hpp"
#include "advanced_sources.hpp"
#include "stage_runtime.hpp"
#include "passage_runtime.hpp"
#include "structural_runtime.hpp"
#include "early_runtime.hpp"
#include "received_runtime.hpp"
constexpr int CUT=26500, MAXAGE=30000, GAP=2000;
// Separate experimental protection authority; disabled reproduces R03.
static int watchdog_enabled=0; static int64_t watchdog_requests=0;
extern "C" void configure_watchdog(int m){watchdog_enabled=m;watchdog_requests=0;}
extern "C" int64_t watchdog_stat(){return watchdog_requests;}
// Broker mechanics only; original model weights and decisions are not refit.
static double leverage=50.;
extern "C" void configure_leverage(double v){leverage=v;}
struct SessionWindow {int64_t start, entry_end, flatten, end;};
static const SessionWindow* windows=nullptr; static int window_count=0,cap_mode=0;
static int64_t session_denied=0,session_requests=0;
extern "C" void configure_governor(int cap,const SessionWindow*w,int count){cap_mode=cap;windows=w;window_count=count;session_denied=session_requests=0;}
extern "C" int64_t governor_stat(int k){return k==0?session_denied:session_requests;}
static const SessionWindow* session_at(int64_t t){if(!window_count)return nullptr;auto it=std::upper_bound(windows,windows+window_count,t,[](int64_t a,const SessionWindow&b){return a<b.start;});if(it==windows)return nullptr;--it;return t<it->end?it:nullptr;}
constexpr int H7[]={250,500,1000,2000,5000,10000,30000};
constexpr int T7[]={0,100,200,300,500};
constexpr int H9[]={500,2000,5000,10000}; // verified against original peak.cpp below
constexpr int T9[]={0,0,0,0,0,300,300,500,500,700,700,1000,1000};
constexpr int W[]={7000,14000,45000,180000}; constexpr double WT[]={.4,.3,.2,.1};
int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
#include "e07_received_grow.hpp"
#include "indicator_received.hpp"
#include "range05_received.hpp"
struct Rec {int64_t t; int act,mark,age; double value;};
struct Order {int ord=-1;int64_t t=-1;};

#include "cooperative_trail.hpp"
#include "opportunity.hpp"
struct Position {unsigned native_plerci_seen=0;int native_plerci_first=-1,native_plerci_relmark=0;bool native_plerci_reclaimed=false;hgtrail::Track trailing;int coop_bin=-1,coop_phase=-1,coop_h7=-1,coop_h9=-1,coop_pe=-1,coop_h7ord=-1; float coop_h7score=0,coop_h7prob=0,coop_h7adj=0,coop_h7bonus=0,coop_h9score=0,coop_e_gain=0,coop_e_benefit=0,coop_e_util=0,coop_e_adv=0,coop_e_rho=0,coop_e_seq=0,coop_cu=0,coop_cb=0,coop_cg=0; int coop_eord=-1,coop_cord=-1,coop_kind=-1;int i,f,s,units=1,phase=0,act7=0,act9=0,row7=0,rowE=0,anchor=-1,mark9=0,age9=0,sh=-1;int target=0,floor=std::numeric_limits<int>::min();int64_t due=0, session_flatten=INT64_MAX;Order order;bool gap=false,forced=false;double pred=0,margin=0,tail95=0;int tailmark=0;bool tailvalid=false; int protect=-1,protect_kind=-1,protect_mark=0,protect_age=0,protect_shadow=-1; double protect_close=0,protect_hold=0; int hi=INT32_MIN,lo=INT32_MAX,peak_j=-1,cliff_shadow=-1; unsigned seen=0; int prev_mark=0; int hold_anchor=-1,hold_act=0,hold_trend=0,hold_mark=0;bool hold_reached=false;bool prev_valid=false, override_seen=false; int64_t block_until=-1;};
// Observer is downstream of inherited decisions. It can never veto a pending exit.
constexpr int CF=56;
struct CoopRow{int32_t i,j;float x[CF];};
// Original R08 opportunity-chain observation only. No policy or learner state changes.
struct R08FinancialRow{int32_t i,j,side,group,units,eligible;int64_t now;double balance,equity,margin;float x[84];};
static_assert(sizeof(CoopRow)==8+4*CF);
static FILE* coop_file=nullptr;static std::vector<CoopRow> coop_buf;
static int64_t coop_rows=0;
extern "C" int configure_coop_trace(const char*path){if(coop_file){fclose(coop_file);coop_file=nullptr;}coop_buf.clear();coop_rows=0;if(path){coop_file=fopen(path,"wb");if(!coop_file)return 0;coop_buf.reserve(8192);}return 1;}
static void flush_coop(){if(coop_file&&!coop_buf.empty()){if(fwrite(coop_buf.data(),sizeof(CoopRow),coop_buf.size(),coop_file)!=coop_buf.size())std::abort();coop_buf.clear();}}
extern "C" int64_t finish_coop_trace(){flush_coop();if(coop_file){fclose(coop_file);coop_file=nullptr;}return coop_rows;}
template<class Fn>struct After{Fn fn;~After(){fn();}};template<class Fn>After(Fn)->After<Fn>;
struct Alt {int act=0,target=0,floor=std::numeric_limits<int>::min();Order order;bool done=false;int val=0;};
struct Shadow {int i,f,s,anchor,mark,age;int64_t due;bool gap=false,actual_done=false;int actual=0;std::array<Alt,6> alt;};
struct ProtectShadow {int s,f,kind,mark,age; int64_t due,deadline; bool gap=false,actual_done=false,alt_done=false; int actual=0,alt=0;};
struct State { // cents unless percent
 double bal,peak,min_eq,max_dd,max_dd_pct,min_bal,min_free,min_level,max_margin,max_open,quote_count;
};
constexpr int COLS=17; // accepted status, exit ord, request ord/ms, exit ms, net, gap, late, commits7, act9, forced, fill price, decision ord, max open at entry, known
void request(Position&p,int j,int64_t now){p.phase=3;p.order={j,now};}
void timer(Position&p,int64_t due){p.phase=3;p.order={-1,due};}
bool ready(const Order&o,int j,int64_t now,int latency){return o.t>=0 && (o.ord>=0?j>o.ord:now>o.t) && now>=o.t+latency;}
int t7(int a){return T7[(a-1)/14];}
void commit7(Position&p,int act,int64_t now,int64_t cap){p.phase=1;p.act7=act;p.target=t7(act)+(((act-1)/7)%2)*15;p.due=std::min(cap,now+H7[(act-1)%7]);}
void contract9(Position&p,int act,int mark,int spread,int64_t now,int64_t cap){p.phase=2;p.act9=act;p.target=act>=5?T9[act]+std::clamp(spread/2,5,30):std::numeric_limits<int>::max();p.floor=(act>=5&&(act-5)%2)?mark-std::max(45,mark/4):std::numeric_limits<int>::min();p.due=act<=4?std::min(cap,now+H9[act-1]):cap;}
static std::array<float,108> chain_reserve{};
extern "C" void configure_chain(const float* v){std::copy(v,v+108,chain_reserve.begin());}
static const float* entry_util=nullptr; static const float* exit_util=nullptr; static int policy=0;
extern "C" void configure_capital(const float*e,const float*x,int p){entry_util=e;exit_util=x;policy=p;}
static double utility_at(const float*x,double r){constexpr double k[]={0,2,10,40};r=std::clamp(r,0.,40.);int j=1;while(j<3&&r>k[j])++j;double w=(r-k[j-1])/(k[j]-k[j-1]);return x[j-1]*(1-w)+x[j]*w;}

constexpr int F=28;
struct Node {double feature,threshold,left,right,value;};
static const Node* nodes=nullptr;static const int* roots=nullptr;static const int* ends=nullptr;static int cliff_mode=0;static bool collecting=false;
static std::vector<float> evidence;static int64_t new_count=0,cliff_actual_count=0,cliff_correct_count=0,episode_blocked=0;
extern "C" int64_t episode_blocks(){return episode_blocked;}

static void regime(const Q*q,int j,int s,double*out){
 const int w[]={7000,30000,120000};
 for(int k=0;k<3;k++){
  int l=j; double move=0,spread=q[j].a-q[j].b; int64_t gap=0;
  while(l>0 && q[l-1].t>=q[j].t-w[k]){move+=std::abs((int64_t(q[l].a)+q[l].b-q[l-1].a-q[l-1].b)*.005);gap=std::max(gap,q[l].t-q[l-1].t);--l;spread+=q[l].a-q[l].b;}
  double d=(int64_t(q[j].a)+q[j].b-q[l].a-q[l].b)*.005*(s?-1:1);
  out[5*k]=d;out[5*k+1]=move?d/move:0;out[5*k+2]=gap*.001;out[5*k+3]=(j-l)*1000.0/std::max<int64_t>(1,q[j].t-q[l].t);out[5*k+4]=spread/(100.*(j-l+1));
 }
}

constexpr int RF=60;
using ReleaseCallback=int(*)(const double*,int,int);
static ReleaseCallback release_cb=nullptr; static int ri=-1,rj=-1,ra=-1, rcollect=0, rmax=0, rchanged=0;
static std::vector<double> release_trace;
extern "C" void configure_release(int i,int j,int a,int collect,int max_changes,ReleaseCallback cb){ri=i;rj=j;ra=a;rcollect=collect;rmax=max_changes;release_cb=cb;rchanged=0;release_trace.clear();}
extern "C" int release_rows(){return release_trace.size()/(RF+3);}
extern "C" const double* release_data(){return release_trace.data();}
extern "C" int release_changes(){return rchanged;}

extern "C" void configure_cliff(const Node*n,const int*r,const int*e,int mode,int collect){nodes=n;roots=r;ends=e;cliff_mode=mode;collecting=collect;evidence.clear();new_count=0;cliff_actual_count=cliff_correct_count=episode_blocked=0;}
extern "C" int evidence_rows(){return evidence.size()/(F+2);}
extern "C" const float* evidence_data(){return evidence.data();}
extern "C" int64_t cliff_actions(){return new_count;}
extern "C" int64_t cliff_actual(){return cliff_actual_count;}
extern "C" int64_t cliff_correct(){return cliff_correct_count;}
struct CliffRecord{int64_t t;int side,role;double reserve,mark,age,value;};
struct CliffShadow{int f,s,role,anchor;double reserve,mark,age;int64_t due,deadline;bool gap=false,actual_done=false,alt_done=false;int actual=0,alt=0;};
static double util_cliff(double r){return r>=0?std::log1p(r):r;}

static double score(int head,const float*x){double v=0;for(int k=ends[head];k<ends[head+1];k++){int z=roots[k];while(nodes[z].feature>=0){auto &a=nodes[z];z=int(x[int(a.feature)]<=a.threshold?a.left:a.right);}v+=nodes[z].value;}return v;}
extern "C" double test_score(int head,const float*x){return score(head,x);}
static void feature(const Q*q,const Position&p,int j,double reserve,double buffer,int chaincode,int neg,float*x){
 int f=p.f,s=p.s,mark=cash(q,f,j,s);auto now=q[j].t; x[0]=s;x[1]=(now-q[f].t)*.001;x[2]=mark*.01;x[3]=p.hi*.01;x[4]=p.lo*.01;x[5]=(p.hi-mark)*.01;x[6]=(now-q[p.peak_j].t)*.001;x[7]=reserve;x[8]=reserve+mark*.01;x[9]=buffer;x[10]=p.phase;x[11]=(p.due-now)*.001;x[12]=(q[j].a-q[j].b)*.01;x[13]=(now-q[j-1].t)*.001;x[14]=p.gap;x[15]=chaincode;x[16]=neg*.01;x[17]=(q[j].a+q[j].b)*.005;
 const int w[]={250,1000,3000};for(int k=0;k<3;k++){int l=j;int64_t largest=0;double movement=0;while(l>0&&q[l-1].t>=now-w[k]){largest=std::max(largest,q[l].t-q[l-1].t);movement+=std::abs((q[l].a+q[l].b-q[l-1].a-q[l-1].b)*.005);--l;}double d=(q[j].a+q[j].b-q[l].a-q[l].b)*.005*(s?-1:1);x[18+3*k]=d;x[19+3*k]=largest*.001;x[20+3*k]=movement>0?d/movement:0;}
 x[27]=(now%86400000)/86400000.;
}
#include "holding_feedback.hpp"
#include "hft_received.hpp"
#include "plerci_received.hpp"
#include "watchdog_received.hpp"
#include "r03_received.hpp"
static const int*hold_off=nullptr;static const int8_t*hold_actions=nullptr,*hold_trends=nullptr;static const float*hold_pred=nullptr;static int hold_mode=0;static int64_t hold_stats[8]{};
extern "C" void configure_hold(const int*o,const int8_t*a,const int8_t*t,const float*p,int m){hold_off=o;hold_actions=a;hold_trends=t;hold_pred=p;hold_mode=m;}
extern "C" int64_t holding_stat(int i){return i>=0&&i<8?hold_stats[i]:-1;}
#include "runtime_replay.hpp"
#include <type_traits>
#include <stdexcept>
#include <mutex>
#include <memory>
#include <exception>
template<class T>void copy_slot(T& dst,const T& src){if constexpr(std::is_array_v<T>)std::copy(std::begin(src),std::end(src),std::begin(dst));else dst=src;}
struct GlobalBank {
 decltype(watchdog_enabled) v0{};
 decltype(watchdog_requests) v1{};
 decltype(leverage) v2{};
 decltype(windows) v3{};
 decltype(window_count) v4{};
 decltype(cap_mode) v5{};
 decltype(session_denied) v6{};
 decltype(session_requests) v7{};
 decltype(coop_rows) v8{};
 decltype(coop_buf) v9{};
 decltype(chain_reserve) v10{};
 decltype(entry_util) v11{};
 decltype(exit_util) v12{};
 decltype(policy) v13{};
 decltype(nodes) v14{};
 decltype(roots) v15{};
 decltype(ends) v16{};
 decltype(cliff_mode) v17{};
 decltype(collecting) v18{};
 decltype(evidence) v19{};
 decltype(new_count) v20{};
 decltype(cliff_actual_count) v21{};
 decltype(cliff_correct_count) v22{};
 decltype(episode_blocked) v23{};
 decltype(release_cb) v24{};
 decltype(ri) v25{};
 decltype(rj) v26{};
 decltype(ra) v27{};
 decltype(rcollect) v28{};
 decltype(rmax) v29{};
 decltype(rchanged) v30{};
 decltype(release_trace) v31{};
 decltype(hold_off) v32{};
 decltype(hold_actions) v33{};
 decltype(hold_trends) v34{};
 decltype(hold_pred) v35{};
 decltype(hold_mode) v36{};
 decltype(hold_stats) v37{};
 decltype(rt_feed) v38{};
 decltype(rt_n) v39{};
 decltype(rt_room) v40{};
 decltype(rt_written) v41{};
 decltype(rt_started) v42{};
 decltype(rt_completed) v43{};
 decltype(rt_error) v44{};
 decltype(rt_pending) v45{};
 decltype(hgtrail::variant) v46{};
 decltype(hgtrail::inherited_loss_weight) v47{};
 decltype(hgtrail::mode) v48{};
 decltype(hgtrail::entry) v49{};
 decltype(hgtrail::entry_n) v50{};
 decltype(hgtrail::shadow) v51{};
 decltype(hgtrail::shadow_n) v52{};
 decltype(hgtrail::stats) v53{};
 decltype(hgbranch::mode) v54{};
 decltype(hgbranch::target_i) v55{};
 decltype(hgbranch::target_j) v56{};
 decltype(hgbranch::nonoverlap) v57{};
 decltype(hgbranch::chain_allow) v58{};
 decltype(hgbranch::counts) v59{};
 decltype(hgbranch::snapshot) v60{};
 decltype(hgbranch::activated) v61{};
 decltype(hgbranch::seen) v62{};
 decltype(hgbranch::auto_side) v63{};
 decltype(hgbranch::auto_age) v64{};
 decltype(hgbranch::feature_snapshot) v65{};
 decltype(hggeo::mode) v66{};
 decltype(hggeo::source) v67{};
 decltype(hggeo::cache) v68{};
 decltype(hggeo::current) v69{};
 decltype(hggeo::current_side) v70{};
 decltype(hgwide::source) v71{};
 decltype(hgwide::cache) v72{};
 decltype(hgchain::records) v73{};
 decltype(hgchain::model_mode) v74{};
 decltype(hgchain::model_action) v75{};
 decltype(hgchain::model_risk) v76{};
 decltype(hgchain::granted) v77{};
 decltype(hgchain::stats) v78{};
 decltype(hgchain::traces) v79{};
 decltype(policy_lifecycle::pairs) v80{};
 decltype(policy_lifecycle::pair_n) v81{};
 decltype(policy_lifecycle::counters) v82{};
 GlobalBank(){
copy_slot(v0,watchdog_enabled);
copy_slot(v1,watchdog_requests);
copy_slot(v2,leverage);
copy_slot(v3,windows);
copy_slot(v4,window_count);
copy_slot(v5,cap_mode);
copy_slot(v6,session_denied);
copy_slot(v7,session_requests);
copy_slot(v8,coop_rows);
copy_slot(v9,coop_buf);
copy_slot(v10,chain_reserve);
copy_slot(v11,entry_util);
copy_slot(v12,exit_util);
copy_slot(v13,policy);
copy_slot(v14,nodes);
copy_slot(v15,roots);
copy_slot(v16,ends);
copy_slot(v17,cliff_mode);
copy_slot(v18,collecting);
copy_slot(v19,evidence);
copy_slot(v20,new_count);
copy_slot(v21,cliff_actual_count);
copy_slot(v22,cliff_correct_count);
copy_slot(v23,episode_blocked);
copy_slot(v24,release_cb);
copy_slot(v25,ri);
copy_slot(v26,rj);
copy_slot(v27,ra);
copy_slot(v28,rcollect);
copy_slot(v29,rmax);
copy_slot(v30,rchanged);
copy_slot(v31,release_trace);
copy_slot(v32,hold_off);
copy_slot(v33,hold_actions);
copy_slot(v34,hold_trends);
copy_slot(v35,hold_pred);
copy_slot(v36,hold_mode);
copy_slot(v37,hold_stats);
copy_slot(v38,rt_feed);
copy_slot(v39,rt_n);
copy_slot(v40,rt_room);
copy_slot(v41,rt_written);
copy_slot(v42,rt_started);
copy_slot(v43,rt_completed);
copy_slot(v44,rt_error);
copy_slot(v45,rt_pending);
copy_slot(v46,hgtrail::variant);
copy_slot(v47,hgtrail::inherited_loss_weight);
copy_slot(v48,hgtrail::mode);
copy_slot(v49,hgtrail::entry);
copy_slot(v50,hgtrail::entry_n);
copy_slot(v51,hgtrail::shadow);
copy_slot(v52,hgtrail::shadow_n);
copy_slot(v53,hgtrail::stats);
copy_slot(v54,hgbranch::mode);
copy_slot(v55,hgbranch::target_i);
copy_slot(v56,hgbranch::target_j);
copy_slot(v57,hgbranch::nonoverlap);
copy_slot(v58,hgbranch::chain_allow);
copy_slot(v59,hgbranch::counts);
copy_slot(v60,hgbranch::snapshot);
copy_slot(v61,hgbranch::activated);
copy_slot(v62,hgbranch::seen);
copy_slot(v63,hgbranch::auto_side);
copy_slot(v64,hgbranch::auto_age);
copy_slot(v65,hgbranch::feature_snapshot);
copy_slot(v66,hggeo::mode);
copy_slot(v67,hggeo::source);
copy_slot(v68,hggeo::cache);
copy_slot(v69,hggeo::current);
copy_slot(v70,hggeo::current_side);
copy_slot(v71,hgwide::source);
copy_slot(v72,hgwide::cache);
copy_slot(v73,hgchain::records);
copy_slot(v74,hgchain::model_mode);
copy_slot(v75,hgchain::model_action);
copy_slot(v76,hgchain::model_risk);
copy_slot(v77,hgchain::granted);
copy_slot(v78,hgchain::stats);
copy_slot(v79,hgchain::traces);
copy_slot(v80,policy_lifecycle::pairs);
copy_slot(v81,policy_lifecycle::pair_n);
copy_slot(v82,policy_lifecycle::counters);
}
 void exchange(){using std::swap;
swap(v0,watchdog_enabled);
swap(v1,watchdog_requests);
swap(v2,leverage);
swap(v3,windows);
swap(v4,window_count);
swap(v5,cap_mode);
swap(v6,session_denied);
swap(v7,session_requests);
swap(v8,coop_rows);
swap(v9,coop_buf);
swap(v10,chain_reserve);
swap(v11,entry_util);
swap(v12,exit_util);
swap(v13,policy);
swap(v14,nodes);
swap(v15,roots);
swap(v16,ends);
swap(v17,cliff_mode);
swap(v18,collecting);
swap(v19,evidence);
swap(v20,new_count);
swap(v21,cliff_actual_count);
swap(v22,cliff_correct_count);
swap(v23,episode_blocked);
swap(v24,release_cb);
swap(v25,ri);
swap(v26,rj);
swap(v27,ra);
swap(v28,rcollect);
swap(v29,rmax);
swap(v30,rchanged);
swap(v31,release_trace);
swap(v32,hold_off);
swap(v33,hold_actions);
swap(v34,hold_trends);
swap(v35,hold_pred);
swap(v36,hold_mode);
swap(v37,hold_stats);
swap(v38,rt_feed);
swap(v39,rt_n);
swap(v40,rt_room);
swap(v41,rt_written);
swap(v42,rt_started);
swap(v43,rt_completed);
swap(v44,rt_error);
swap(v45,rt_pending);
swap(v46,hgtrail::variant);
swap(v47,hgtrail::inherited_loss_weight);
swap(v48,hgtrail::mode);
swap(v49,hgtrail::entry);
swap(v50,hgtrail::entry_n);
swap(v51,hgtrail::shadow);
swap(v52,hgtrail::shadow_n);
swap(v53,hgtrail::stats);
swap(v54,hgbranch::mode);
swap(v55,hgbranch::target_i);
swap(v56,hgbranch::target_j);
swap(v57,hgbranch::nonoverlap);
swap(v58,hgbranch::chain_allow);
swap(v59,hgbranch::counts);
swap(v60,hgbranch::snapshot);
swap(v61,hgbranch::activated);
swap(v62,hgbranch::seen);
swap(v63,hgbranch::auto_side);
swap(v64,hgbranch::auto_age);
swap(v65,hgbranch::feature_snapshot);
swap(v66,hggeo::mode);
swap(v67,hggeo::source);
swap(v68,hggeo::cache);
swap(v69,hggeo::current);
swap(v70,hggeo::current_side);
swap(v71,hgwide::source);
swap(v72,hgwide::cache);
swap(v73,hgchain::records);
swap(v74,hgchain::model_mode);
swap(v75,hgchain::model_action);
swap(v76,hgchain::model_risk);
swap(v77,hgchain::granted);
swap(v78,hgchain::stats);
swap(v79,hgchain::traces);
swap(v80,policy_lifecycle::pairs);
swap(v81,policy_lifecycle::pair_n);
swap(v82,policy_lifecycle::counters);
}
};
static std::mutex event_mutex;
using H06R4WMature = int(*)(int,int,int,int,int,int,const int64_t*);
using H06R4UObserve = int(*)(int,int,int,int,int,int,int*);
using H06R4UResolved = int(*)(int,int,int,int,int,const int*);
struct H06R4UActive {int id,fill,actual_side,side,observed=-1;std::array<int,26> bar{};std::array<int,13> req{};std::array<bool,13> done{};};
using H06R4TFill = int(*)(int,int,int);
using H06R4BObserve=int(*)(int,int,int,int,int,int,int,int,int);
using H06R4BResolved=int(*)(int,int,int,int,int,int,int,int,int);
struct H06R4BContract {int event,action,up,down,trigger=-1,type=3;int64_t until;};
struct H06R4BClock {int lastj,lastband,laststate,count;};
using H06R4EObserve=int(*)(int,int,int,int,int,int,int,int,int,int,int,int,int,int,int);
struct H06R4EPair {int event,age,horizon,latency,immediate=-1,trigger=-1,later=-1;int64_t target;};
struct H06R4ERow {int32_t id,side,event,age,horizon,latency,immediate,trigger,later,now_cash,later_cash;};
static thread_local int wu34_quote_base=0;
namespace h06r4f_original { using ::Q; using namespace std;
int lower(const Q*q,int n,int64_t t){return lower_bound(q+wu34_quote_base,q+n,t,[](const Q&v,int64_t w){return v.t<w;})-q;}
int mark(const Q*q,int u,int j,int side){return side?q[u].b-q[j].a-2:q[j].b-q[u].a-2;}
void features(const Q*q,int n,int u,int j,int side,int hi,int lo,int peak,bool ever,float*z){
 int sg=side?-1:1, v=mark(q,u,j,side), cost=max(10,q[u].a-q[u].b+2);double range=max(1,hi-lo),mid=(q[j].a+q[j].b)*.5;
 z[0]=1;z[1]=(q[j].t-q[u].t)/30000.;z[2]=tanh(v/100.);z[3]=tanh(hi/100.);z[4]=tanh(lo/100.);z[5]=tanh((hi-v)/100.);z[6]=(v-lo)/range;z[7]=(hi-v)/range;z[8]=tanh((q[j].t-q[peak].t)/3000.);z[9]=tanh((q[j].a-q[j].b)/50.);z[10]=tanh((q[j].a-q[j].b-q[u].a+q[u].b)/50.);z[11]=ever;z[12]=tanh((q[j].t-q[j-1].t)/500.);
 int windows[]={250,1000,3000,5000};for(int w=0;w<4;w++){int k=max(wu34_quote_base,lower(q,n,q[j].t-windows[w])-1); k=min(k,j);double p=(q[k].a+q[k].b)*.5, high=p,low=p,travel=0,sum=p,prev=p;for(int l=k+1;l<=j;l++){double a=(q[l].a+q[l].b)*.5;high=max(high,a);low=min(low,a);travel+=abs(a-prev);prev=a;sum+=a;}double atr=max(double(cost),high-low);int i=13+w*4;z[i]=tanh(sg*(mid-p)/atr);z[i+1]=sg*(mid-p)/(travel+1);z[i+2]=tanh(sg*(mid-sum/(j-k+1))/atr);z[i+3]=tanh(log1p(atr/cost)/3);}
}
}
struct H06R4FRow {int32_t id,fill,side,actual,event,slot,group,actual_open,actual_request;int32_t cash[3],settle[3];float x[29];};
struct H06R4FPath {int32_t id,fill,side,last,best=-1000000000,worst=1000000000,terminal=-1,terminal_fill[3]={-1,-1,-1};};
struct H06R4FPending {size_t row;unsigned mask=0;};
struct H06R4DRow {int32_t id,side,event,horizon,latency,trigger,settle,delta,minimum,maximum;};
struct H06R4DContract {int event,base,minimum,maximum,horizon,trigger=-1;int64_t target;bool nominal=false;};
struct H06R4BActive {int id,fill,actual,side,hi,lo,lastj,lastband=0,laststate=-1,count=0;bool ever=false;int strict_hi=INT32_MIN,strict_lo=INT32_MAX;std::vector<H06R4BContract> contracts;std::vector<H06R4BClock> branches;std::vector<H06R4DContract> surface;int atlas_age=0;std::vector<H06R4EPair> atlas;int seq_slot=0,seq_peak=-1,seq_path=-1;std::vector<H06R4FPending> seq_pending;};
using H06R4NObserve = int(*)(int,int,int,int,unsigned,int);
struct H06R4NActive {int id,fill,side,next_age=0;};
using H06R4RObserve = int(*)(int,int,int,int,unsigned,int);
struct H06R4RActive {int id,fill,side,next_age=0;};
// Caller supplies forecasts from the strictly received prefix through j.
using ForwardHft = int(*)(int,int,int,int,int,int8_t*,float*,int8_t*,int8_t*,float*,float*,uint8_t*);
// WU35 append-only journal: mutable suffix, immutable fixed-size disk blocks.
// The simulator is single-threaded per handle; event_mutex protects API calls.
#include <openssl/sha.h>
#include <unistd.h>
#include <fcntl.h>
#include <cerrno>
#include <cstdlib>
#include <type_traits>
#include <cstdio>
namespace wu35j {
constexpr size_t BLOCK=256;
template<class T> struct Snapshot {
 size_t sealed=0;
 std::array<uint8_t,32> digest{};
 std::vector<T> tail;
 template<class A> void wu27_state(A&a){
  a(sealed,digest,tail);
  if(sealed%BLOCK||tail.size()>size_t(INT32_MAX)-sealed||sealed>size_t(INT32_MAX))throw std::runtime_error("WU35 journal bounds");
  if(!sealed&&digest!=std::array<uint8_t,32>{})throw std::runtime_error("WU35 empty digest");
 }
 size_t size()const{return sealed+tail.size();}
};
template<class T> class Journal {
 static_assert(std::is_trivially_copyable_v<T>);
 const char* tag;
 size_t origin=0;  // first disk record available in this process: zero for ordinary run
 std::FILE* file=nullptr;
 Snapshot<T> s;
 void ensure(){
  if(file)return;
  const char* d=std::getenv("TL_WU35_JOURNAL_DIR");
  if(d&&*d){
   std::string name=std::string(d)+"/"+tag+".bin";
   int fd=::open(name.c_str(),O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);
   if(fd<0)throw std::runtime_error("WU35 cannot create exclusive journal "+name);
   file=fdopen(fd,"w+b");if(!file){::close(fd);throw std::runtime_error("WU35 fdopen");}
  }else file=std::tmpfile();
  if(!file)throw std::runtime_error("WU35 cannot create journal");
 }
 static void io(int fd,void*ptr,size_t bytes,off_t off,bool wr){
  auto*p=static_cast<unsigned char*>(ptr);
  while(bytes){ssize_t n=wr?::pwrite(fd,p,bytes,off) : ::pread(fd,p,bytes,off);
   if(n<0&&errno==EINTR)continue;if(n<=0)throw std::runtime_error("WU35 journal I/O");
   p+=n;off+=n;bytes-=n;
  }
 }
 static std::array<uint8_t,32> chain(const std::array<uint8_t,32>&d,const T*row){
  std::array<unsigned char,32+BLOCK*sizeof(T)> b{};
  std::copy(d.begin(),d.end(),b.begin());std::memcpy(b.data()+32,row,BLOCK*sizeof(T));
  std::array<uint8_t,32> result{};if(!SHA256(b.data(),b.size(),result.data()))throw std::runtime_error("WU35 digest");return result;
 }
 public:
 explicit Journal(const char*t):tag(t){}
 ~Journal(){if(file)std::fclose(file);}
 Journal(const Journal&x):tag(x.tag){if(x.size()||x.file)throw std::runtime_error("WU35 active journal clone prohibited");} Journal& operator=(const Journal&)=delete;
 size_t size()const{return s.size();}
 size_t sealed()const{return s.sealed;}
 size_t resident()const{return s.tail.size();}
 void push_back(const T&row){
  if(size()>=size_t(INT32_MAX))throw std::runtime_error("WU35 journal ordinal overflow");
  s.tail.push_back(row);
 }
 T& operator[](size_t i){
  if(i<s.sealed||i>=size())throw std::runtime_error("WU35 mutable index outside active suffix");
  return s.tail[i-s.sealed];
 }
 void seal(size_t safe){
  if(safe<s.sealed||safe>size())throw std::runtime_error("WU35 unsafe seal frontier");
  size_t count=((safe-s.sealed)/BLOCK)*BLOCK;
  if(!count)return;
  ensure();
  for(size_t j=0;j<count;j+=BLOCK){
   auto* rows=s.tail.data()+j;
   auto next=chain(s.digest,rows);
   io(fileno(file),rows,BLOCK*sizeof(T),off_t(s.sealed-origin+j)*sizeof(T),true);
   s.digest=next;
  }
  s.sealed+=count;s.tail.erase(s.tail.begin(),s.tail.begin()+count);
 }
 void sync(){if(file&&::fdatasync(fileno(file)))throw std::runtime_error("WU35 journal durability");}
 Snapshot<T> state()const{return s;}
 void restore(Snapshot<T>&&x){
  // Existing live handle has its own already-verified identical prefix.
  if(size()){
   if(x.sealed!=s.sealed||x.digest!=s.digest||x.size()!=size())throw std::runtime_error("WU35 incompatible existing journal");
  }else{if(file)throw std::runtime_error("WU35 nonempty file");origin=x.sealed;}
  s=std::move(x);
 }
 void read(size_t begin,size_t n,T*out)const{
  if(begin<origin||begin>size()||n>size()-begin||(!out&&n))throw std::runtime_error("WU35 journal read domain");
  size_t first=begin<s.sealed?std::min(n,s.sealed-begin):0;
  if(first){if(!file)throw std::runtime_error("WU35 missing prefix");io(fileno(file),out,first*sizeof(T),off_t(begin-origin)*sizeof(T),false);}
  if(n>first)std::memcpy(out+first,s.tail.data()+begin+first-s.sealed,(n-first)*sizeof(T));
 }
 // Engineering comparison with WU34 only; never called during quote processing.
 std::vector<T> full()const{std::vector<T> out(size());read(0,out.size(),out.data());return out;}
};
}

struct WU34Trace {
 FILE* frames=nullptr;FILE* calls=nullptr;
 ~WU34Trace(){if(frames)fclose(frames);if(calls)fclose(calls);}
 void write(FILE*f,const int64_t*p,size_t n){if(f&&fwrite(p,sizeof(int64_t),n,f)!=n)throw std::runtime_error("WU34 trace write");}
 void call(int type,int j,std::initializer_list<int64_t> a,const int* extra=nullptr,size_t n=0,const int64_t* longextra=nullptr,size_t m=0){
   int64_t h[]={type,j,int64_t(a.size()+n+m)};write(calls,h,3);write(calls,a.begin(),a.size());
   for(size_t k=0;k<n;k++){int64_t v=extra[k];write(calls,&v,1);}write(calls,longextra,m);
 }
};
struct ReplayState {
 // Two causal owners: execution emits immutable facts, observation consumes.
 bool separated_producer=false;
 std::vector<std::array<int64_t,15>> execution_facts;
 std::shared_ptr<WU34Trace> wu34_trace;
 void wu34_call(int type,int j,std::initializer_list<int64_t> a,const int* extra=nullptr,size_t n=0,const int64_t* longextra=nullptr,size_t m=0){if(wu34_trace)wu34_trace->call(type,j,a,extra,n,longextra,m);}
 void wu34_frame(int j,bool gap){
  if(!separated_producer&&(!wu34_trace||!wu34_trace->frames))return;
  int64_t v[15]={j,gap,-1,0,0,-1,0,-1,-1,0,0,0,0,-1,-1};
  if(separated_producer){
    if(dl41.actual.resident()>0&&dl41.actual.at(dl41.actual.size()-1).fill==j){
      const auto&a=dl41.actual.at(dl41.actual.size()-1);v[2]=a.id;v[3]=a.side;v[4]=a.units;
    }
  }else if(h06r4r_seen<dl41.actual.size()){
    if(h06r4r_seen+1!=dl41.actual.size())throw std::runtime_error("multiple WU34 fills");
    const auto&a=dl41.actual.at(h06r4r_seen);v[2]=a.id;v[3]=a.side;v[4]=a.units;
  }
  if(!baseline_trades.empty()&&baseline_trades.back().exit==j){
    auto&t=baseline_trades.back();v[5]=t.id;v[6]=t.net/t.units;v[7]=receipt[size_t(t.id)*COLS+2];
  }
  if(!open.empty()){if(open.size()!=1)throw std::runtime_error("WU34 position count");auto&p=open.front();v[8]=p.i;v[9]=p.f;v[10]=p.s;v[11]=p.units;v[12]=p.phase;v[13]=p.order.ord;v[14]=receipt[size_t(p.i)*COLS+2];}
  if(separated_producer){std::array<int64_t,15> f;std::copy(v,v+15,f.begin());execution_facts.push_back(f);}
  if(wu34_trace&&wu34_trace->frames)wu34_trace->write(wu34_trace->frames,v,15);
 }

 struct VirtualHftMenu{int j=0,row=0,n=0,trend=0;std::array<int32_t,4>fixed{};std::array<int32_t,71>actions{};std::array<float,213>values{};};
 struct VirtualPlerciMenu{int j=0,row=0,kind=0;std::array<float,65>values{};};
 std::map<int,std::vector<VirtualHftMenu>> vm7,vm9;
 std::map<int,std::vector<VirtualPlerciMenu>> vmE;
 int vm_retired_frontier=0;
 int64_t vm_resident_rows=0,vm_peak_rows=0,vm_peak_bytes=0,vm_retired_rows=0;
 int vm_frontier=0,vm_rows7=0,vm_rows9=0,vm_rowsE=0;
 ForwardHft forward_hft=nullptr;
 using ForwardProtection=int(*)(int,int,int,int,int,float*);
 ForwardProtection forward_protection=nullptr;
 float plerci_forecast[65]{};
 int64_t plerci_forecast_count=0;
 int native_protection_event(Position&p,int j,int mark){
   const int age=int(q[j].t-q[p.f].t);
   if(age>=CUT||p.gap)return -1;
   const int peak=p.hi;
   if(p.native_plerci_first>=0&&j>p.native_plerci_first&&mark>=0)p.native_plerci_reclaimed=true;
   auto fresh=[&](int k){return !(p.native_plerci_seen&(1u<<k));};
   int ev=-1;
   if(fresh(0)&&peak<25&&mark<0&&age>=3000)ev=0;
   if(fresh(1)&&peak>=25&&mark>=0&&peak-mark>=std::max(10,int(std::ceil(.382*peak))))ev=1;
   if(fresh(2)&&peak>=25&&mark<0){ev=2;p.native_plerci_first=j;p.native_plerci_relmark=mark;}
   if(fresh(3)&&p.native_plerci_first>=0&&j>p.native_plerci_first&&mark<0&&(mark<=p.native_plerci_relmark-50||q[j].t-q[p.native_plerci_first].t>=2000))ev=3;
   if(fresh(4)&&p.native_plerci_first>=0&&p.native_plerci_reclaimed&&mark<0&&j>p.native_plerci_first)ev=4;
   if(fresh(5)&&peak<25&&mark<0&&age>=7000)ev=5;
   if(ev<0&&fresh(6)&&age>=500)ev=6;
   if(ev<0&&fresh(7)&&age>=1000)ev=7;
   if(ev<0)return -1;
   p.native_plerci_seen|=1u<<ev;
   if(forward_protection(p.i,p.f,p.s,j,ev,plerci_forecast)!=1)throw std::runtime_error("original PLERCI forecast unavailable");
   ++plerci_forecast_count;return ev;
 }

 int64_t fh_count[4]{};
 int fh_off[2]{0,0}; int8_t fh_act[71]{},fh_trend[1]{},fh_fixed[4]{};
 float fh_pred[213]{},fh_score9[13]{},fh_pred9[13]{};uint8_t fh_mask9[13]{};
 int fn_h7(Position&p,int j,int prev,int fixed){ 
   if(!forward_hft)return hold.enabled()?hold.choose(p,p.row7,j,q,prev,fixed):fixed;
   const int *off=hold.off;const int8_t* act=hold.act,*trend=hold.trend;const float*pred=hold.pred;
   hold.off=fh_off;hold.act=fh_act;hold.trend=fh_trend;hold.pred=fh_pred;
   int a=hold.choose(p,0,j,q,prev,fixed);
   hold.off=off;hold.act=act;hold.trend=trend;hold.pred=pred;
   ++fh_count[2];return a;
 }
 int fn_menu(Position&p,int j,int family){
   int n=forward_hft(family,p.i,p.f,p.s,j,fh_act,fh_pred,fh_trend,fh_fixed,fh_score9,fh_pred9,fh_mask9);
   if(n< -1||n>71)throw std::runtime_error("received HFT source rejected event");
   if(n<0)return 0;
   if(family==7)fh_off[1]=n;
   ++fh_count[family==7?0:1];return 1;
 }

 GlobalBank bank;
 const Q*q;
int n;
int real_n;
const int*f;
const int8_t*side;
int N;
const int*off7;
const int*j7;
const int8_t*ch7;
const int*off9;
const int*j9;
const float*score9;
const float*pred9;
const uint8_t*mask9;
int mode;
int lat;
int risk;
const int*offE;
const int*jE;
const int8_t*eventE;
const float*forecastE;
double prior_mean;
double loss_weight;
double buffer;
int earlyMode;
int guard;
int start_j;
 State st{}; std::vector<int64_t> receipt; std::array<int64_t,36> diagnostics{};
 std::vector<hgtrail::Episode> episodes;std::vector<int64_t> evidence_out;
 H06R4RObserve h06r4r_observe=nullptr;
 H06R4NObserve h06r4n_observe=nullptr;
 std::vector<H06R4NActive> h06r4n_active;
 int64_t h06r4n_deliveries=0;
 H06R4BObserve h06r4b_observe=nullptr; H06R4BResolved h06r4b_resolved=nullptr;
 using WU40Batch=int(*)(const int32_t*,int);
 WU40Batch wu40_batch=nullptr;std::vector<std::array<int32_t,9>> wu40_rows;
 uint64_t wu40_calls=0,wu40_records=0;
 std::vector<H06R4BActive> h06r4b_active;
 int64_t h06r4b_events=0,h06r4b_resolutions=0;
 bool h06r4d_enabled=false;wu35j::Journal<H06R4DRow> h06r4d_rows{"4d"};
 H06R4EObserve h06r4e_observe=nullptr;int64_t h06r4e_events=0;wu35j::Journal<H06R4ERow> h06r4e_rows{"4e"};
 bool h06r4f_enabled=false;wu35j::Journal<H06R4FRow> h06r4f_rows{"4f"};wu35j::Journal<H06R4FPath> h06r4f_paths{"4f_paths"};
 H06R4TFill h06r4t_fill=nullptr;
 int64_t h06r4t_deliveries=0;
 H06R4UObserve h06r4u_observe=nullptr; H06R4UResolved h06r4u_resolved=nullptr;
 std::vector<H06R4UActive> h06r4u_active;
 int64_t h06r4u_observations=0,h06r4u_resolutions=0;
 H06R4WMature h06r4w_mature=nullptr;
 std::deque<size_t> h06r4w_pending;
 int64_t h06r4w_deliveries=0;

 std::vector<H06R4RActive> h06r4r_active;
 size_t h06r4r_seen=0;
 int64_t h06r4r_deliveries=0;

 // Original R08-H3 first-commit witness, observation only.
 std::vector<std::array<int,2>> r08_commit_records;
 int next=0,skip_i=-1,lane_mode=0,rebound_i=-1; bool finalized=false,failed=false; size_t source_cursor=0;
 bool seqRoute=false;
 int chaincode=0;std::array<int,3> lastclose{};int chainpos=0;
 std::vector<Position> open;std::vector<Shadow> shadows;
 std::vector<int> active_shadows;std::array<std::deque<Rec>,2> actual,correct;std::vector<std::pair<int,Rec>> pend_actual,pend_correct;
 hgtrail::Learner trail;HoldBook hold;hghft::Journal hft_journal;hgplerci::Journal plerci_journal;hgwatch::Journal watchdog_journal;hgr03::Journal r03_journal;int cursor=0;double protection_floor=-1.,episode_debt=0.;bool episode_started=false;
 std::array<std::deque<CliffRecord>,2> ca,cc;std::vector<CliffRecord> pend_ca,pend_cc;double pending_debt=0.;std::vector<CliffShadow> cs;std::vector<int> active_cs;
 std::array<std::deque<Rec>,2> prot_actual,prot_correct;std::vector<std::pair<int,Rec>> pa,pc;
 std::vector<ProtectShadow> ps;std::vector<int> active_ps;std::deque<int64_t> attempts;
 RuntimeReplay rt;
 hg42::Sensing sense42;std::vector<float> sense42_features;std::vector<int64_t> sense42_clocks;
 hg43::Specialist sp43; std::vector<float> top43;
 hg41::Ledger dl41; std::vector<int64_t> dl41_views, dl41_authority; int dl41_mode=0;
 maxloss::Ledger loss_book; hg43::Specialist loss_specialist; std::vector<int64_t> loss_views;
 hg43::Specialist dual_on_loss,loss_on_dual;
 const uint8_t* loss_available=nullptr; const int64_t* loss_fit_end=nullptr;
 bool loss_masked=false,entry_peers=false;
 // Additive joint decision port. The original entry path remains the control.
 // A separately qualified cooperative consumer can return a direction, never a
 // destructive-path label or an independent admission veto. No default fusion.
 using JointEntryConsumer=int(*)(void*,int,int64_t,int64_t,int,int,int,int*);
 JointEntryConsumer joint_entry_consumer=nullptr;
 bool joint_entry_authority=false,joint_entry_live=false;
 bool joint_full_offer_research=false;
 bool native_forward_schedule=false;
 struct BaselineTrade {int64_t id,fill,exit,side,units,entry_ms,exit_ms,entry_price,exit_price,net,balance,gap;};
 std::vector<BaselineTrade> baseline_trades;
 hgsource::Catalog source_catalog;
 std::vector<int> native_dynamic_fills;
 std::vector<int8_t> native_dynamic_sides;
 std::vector<int> native_empty_offsets;
 std::array<int64_t,5> joint_offer_coverage{}; // scheduled, native, matched, scheduled-only, native-only
 std::vector<std::array<int64_t,2>> joint_offer_gaps;
 int joint_entry_k=-1; int64_t joint_entry_d=-1;
 std::vector<std::array<int64_t,8>> joint_entry_journal;

 hg3::Framework reciprocal;
 hgadvanced::Source advanced;
 hgrange05::Observer range05;
 hgrange05full::Clock range05full;
 hge07::Observer e07;
 hge07::Policy e07policy;
 hgstage19::Observer stage19;
 hgpass::Observer passage;
 hgstruct::Observer structural;
 hgearly::Observer early;
 hgreceived::Observer received_lifecycle;
 hgroute3::Connection routes; const hgroute3::Frame* route_frames=nullptr; hgroute3::SourceCallback route_source=nullptr;
 int cap31_mode=0,cap31_cond=0,cap31_override_i=-1,cap31_override_action=-2;
 const float*cap31_scores=nullptr;const int8_t*cap31_old=nullptr;const int8_t*cap31_oracle=nullptr;double cap31_th[2]={0,0};
 std::vector<int8_t> cap31_chosen;std::vector<int64_t> cap31_trace;
 bool r05_receive=false;std::vector<CoopRow> r05_records;
 bool r08_financial_receive=false;std::vector<R08FinancialRow> r08_financial_records;


 ReplayState(const Q*q_in, int n_in, int real_n_in, const int*f_in, const int8_t*side_in, int N_in, const int*off7_in, const int*j7_in, const int8_t*ch7_in, const int*off9_in, const int*j9_in, const float*score9_in, const float*pred9_in, const uint8_t*mask9_in, int mode_in, int lat_in, int risk_in, State*state_in, int64_t*out_in, int64_t*diag_in, const int*offE_in, const int*jE_in, const int8_t*eventE_in, const float*forecastE_in, double prior_mean_in, double loss_weight_in, double buffer_in, int earlyMode_in, int guard_in, int start_j_in):receipt(size_t(N_in)*COLS),evidence_out(size_t(rt_room)*12){
 q=q_in;n=n_in;real_n=real_n_in;f=f_in;side=side_in;N=N_in;off7=off7_in;j7=j7_in;ch7=ch7_in;off9=off9_in;j9=j9_in;score9=score9_in;pred9=pred9_in;mask9=mask9_in;mode=mode_in;lat=lat_in;risk=risk_in;offE=offE_in;jE=jE_in;eventE=eventE_in;forecastE=forecastE_in;prior_mean=prior_mean_in;loss_weight=loss_weight_in;buffer=buffer_in;earlyMode=earlyMode_in;guard=guard_in;start_j=start_j_in;
 if(!q||!f||!side||!state_in||!out_in||!diag_in||N<0||start_j<1||start_j>n||real_n>n||real_n<0)throw std::invalid_argument("bad inputs");
 if(coop_file||hgtrail::out||hgtrail::commits||collecting||rcollect||hggeo::mode||hgbranch::mode||hgchain::model_mode||hgtrail::variant>=11)throw std::invalid_argument("unsupported active configuration");
 st=*state_in;std::copy(out_in,out_in+size_t(N)*COLS,receipt.begin());std::copy(diag_in,diag_in+36,diagnostics.begin());
 lane_mode=hgtrail::mode;next=start_j;seqRoute=earlyMode==13;if(seqRoute)earlyMode=12;
 open.reserve(6);shadows.reserve(128);active_shadows.reserve(100);trail.quotes=q;hold.off=hold_off;hold.act=hold_actions;hold.trend=hold_trends;hold.pred=hold_pred;hold.mode=hold_mode;
 }
 struct Activation{ReplayState& a;int64_t* oldrt;hgsource::Scope source_scope;Activation(ReplayState& x):a(x),oldrt(rt_results),source_scope(x.source_catalog){a.bank.exchange();hgtrail::incremental_sink=hgtrail::mode?&a.episodes:nullptr;rt_results=a.evidence_out.data();}~Activation(){hgtrail::incremental_sink=nullptr;rt_results=oldrt;a.bank.exchange();}};
 bool check_rebind(int i,const int8_t*ss,const int*o7,const int*jj7,const int8_t*c7,const int*o9,const int*jj9,const float*sc9,const float*pr9,const uint8_t*mk9,const int*oe,const int*je,const int8_t*ke,const float*fe,const int*ho,const int8_t*ha,const int8_t*ht,const float*hp,const float*ep){
  if(finalized||failed||rebound_i>=0||skip_i>=0||!ss||!o7||!jj7||!c7||!o9||!jj9||!sc9||!pr9||!mk9||!oe||!je||!ke||!fe||!ho||!ha||!ht||!hp||!ep||i<0||i>=N||i!=cursor||f[i]!=next||(i>0&&f[i-1]>=next)||!seqRoute||off7[0]||off9[0]||offE[0]||o7[0]||o9[0]||oe[0])return false;
  Activation active(*this);if(rt_n||!entry_util||!hold.enabled()||ss[i]!=1-side[i])return false;
  auto eq=[](const auto*a,const auto*b,int64_t n){return n>=0&&std::memcmp(a,b,size_t(n)*sizeof(*a))==0;};
  for(int k=0;k<N;++k){if(k==i){if(k>0&&(o7[k]!=off7[k]||o9[k]!=off9[k]||oe[k]!=offE[k]))return false;continue;}if(ss[k]!=side[k])return false;
   int x=off7[k],y=o7[k],z=off7[k+1]-x;if(z!=o7[k+1]-y||!eq(j7+x,jj7+y,z)||!eq(ch7+4LL*x,c7+4LL*y,4LL*z)||!eq(hold.trend+x,ht+y,z))return false;
   for(int t=0;t<z;++t){int l=hold.off[x+t],r=ho[y+t],nn=hold.off[x+t+1]-l;if(nn!=ho[y+t+1]-r||!eq(hold.act+l,ha+r,nn)||!eq(hold.pred+3LL*l,hp+3LL*r,3LL*nn))return false;}
   x=off9[k];y=o9[k];z=off9[k+1]-x;if(z!=o9[k+1]-y||!eq(j9+x,jj9+y,z)||!eq(score9+13LL*x,sc9+13LL*y,13LL*z)||!eq(pred9+13LL*x,pr9+13LL*y,13LL*z)||!eq(mask9+13LL*x,mk9+13LL*y,13LL*z))return false;
   x=offE[k];y=oe[k];z=offE[k+1]-x;if(z!=oe[k+1]-y||!eq(jE+x,je+y,z)||!eq(eventE+x,ke+y,z)||!eq(forecastE+65LL*x,fe+65LL*y,65LL*z)||!eq(entry_util+5LL*k,ep+5LL*k,5))return false;
  }
  return true;
 }
 void apply_rebind(int i,const int8_t*ss,const int*o7,const int*jj7,const int8_t*c7,const int*o9,const int*jj9,const float*sc9,const float*pr9,const uint8_t*mk9,const int*oe,const int*je,const int8_t*ke,const float*fe,const int*ho,const int8_t*ha,const int8_t*ht,const float*hp,const float*ep){
  Activation active(*this);side=ss;off7=o7;j7=jj7;ch7=c7;off9=o9;j9=jj9;score9=sc9;pred9=pr9;mask9=mk9;offE=oe;jE=je;eventE=ke;forecastE=fe;hold.off=hold_off=ho;hold.act=hold_actions=ha;hold.trend=hold_trends=ht;hold.pred=hold_pred=hp;entry_util=ep;rebound_i=i;
 }
 void enable_online(){if(next!=start_j||lane_mode!=4||trail.online||finalized||failed)throw std::invalid_argument("online configuration");Activation active(*this);hgtrail::shadow=nullptr;hgtrail::shadow_n=0;trail.online=true;}
 int64_t equity()const{if(next<=start_j)throw std::invalid_argument("no processed quote");int64_t v=std::llround(st.bal);for(const auto&p:open)v+=int64_t(p.units)*cash(q,p.f,next-1,p.s);return v;}
 void advance(int limit){if(finalized||failed||limit<next||limit>n)throw std::invalid_argument("invalid frontier");Activation active(*this);auto*out=receipt.data();auto*diag=diagnostics.data();
 
 // Stress schedule only; the decision models never receive the realized assigned delay.
 auto delay_for=[&](int f0,int s0){if(lat>=0)return lat;uint64_t x=uint64_t(q[f0].t)+uint64_t(f0)*0x9e3779b97f4a7c15ULL+uint64_t(s0);x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;x=(x^(x>>27))*0x94d049bb133111ebULL;x^=x>>31;constexpr int ds[]={0,250,1000,2000};return ds[x&3];};
 auto adapt_cliff=[&](std::deque<CliffRecord>&book,int role,double reserve,double mark,double age,int64_t now){while(!book.empty()&&now-book.front().t>180000)book.pop_front();double result=0;for(int w=0;w<4;w++){double sw=0,sv=0;for(auto it=book.rbegin();it!=book.rend();++it){if(now-it->t>W[w])break;if(it->role!=role)continue;double weight=std::exp(-std::abs(it->reserve-reserve)/2.-std::abs(it->mark-mark)-std::abs(it->age-age)/5.);sw+=weight;sv+=weight*it->value;}result+=WT[w]*sv/(sw+12.);}return result;};
 const double thresholds[]={-50,-20,-10,-5,-3,-2,-1,-.5,0,.5,1,2,3,5,10,20,50};
 auto cdf=[&](const float*arr,double x){if(x<thresholds[0])return 0.;if(x>thresholds[16])return 1.;auto hi=std::lower_bound(thresholds,thresholds+17,x)-thresholds;if(hi==0)return double(arr[0]);double w=(x-thresholds[hi-1])/(thresholds[hi]-thresholds[hi-1]);return (1-w)*arr[hi-1]+w*arr[hi];};
 auto adjust=[&](int side,int kind,int mark,int age,int64_t now,bool isclose){auto &book=prot_actual[side];while(!book.empty()&&now-book.front().t>180000)book.pop_front();double out=0;for(int w=0;w<4;w++){double sw=0,sv=0;for(auto it=book.rbegin();it!=book.rend();++it){if(now-it->t>W[w])break;if(it->act!=2*kind+isclose)continue;double a=std::exp(-std::abs(it->mark-mark)/100.-std::abs(it->age-age)/5000.);sw+=a;sv+=a*it->value;}out+=WT[w]*sv/(sw+12);}return out;};
 auto regret=[&](int side,int kind,int mark,int age,int64_t now){auto &book=prot_correct[side];while(!book.empty()&&now-book.front().t>180000)book.pop_front();double out=0;for(int w=0;w<4;w++){double sw=0,sv=0;for(auto it=book.rbegin();it!=book.rend();++it){if(now-it->t>W[w])break;if(it->act!=kind)continue;double a=std::exp(-std::abs(it->mark-mark)/100.-std::abs(it->age-age)/5000.);sw+=a;sv+=a*it->value;}out+=WT[w]*sv/(sw+12);}return out;};
 auto row=[&](int i){return out+int64_t(i)*COLS;};
 auto rt_eq=[&](int j){int64_t v=std::llround(st.bal);for(auto&p:open)v+=int64_t(p.units)*cash(q,p.f,j,p.s);return v;};
 auto mark_equity=[&](int j){double eq=st.bal,margin=0;for(auto &p:open){eq+=p.units*cash(q,p.f,j,p.s);margin+=p.margin;} st.peak=std::max(st.peak,eq);st.min_eq=std::min(st.min_eq,eq);st.max_dd=std::max(st.max_dd,st.peak-eq);if(st.peak>0)st.max_dd_pct=std::max(st.max_dd_pct,100*(st.peak-eq)/st.peak);st.min_bal=std::min(st.min_bal,st.bal);st.max_margin=std::max(st.max_margin,margin);st.max_open=std::max(st.max_open,double(open.size()));st.min_free=std::min(st.min_free,eq-margin);if(margin>0)st.min_level=std::min(st.min_level,100*eq/margin);return std::pair<double,double>(eq,margin);};
 auto close=[&](Position&p,int j){auto*r=row(p.i);int net=cash(q,p.f,j,p.s);e07policy.settle(p.i,q[j].t,net);dl41.settle(p.i,j,q[j].t,net);loss_book.settle(p.i,j,q[j].t,net);hold.close(p,net,q,j);trail.settle(p.trailing,p.i,p.f,p.s,j,q[j].t,p.units,net,p.gap||q[j].t-q[p.f].t>=MAXAGE,p.order.ord,p.order.t);
 r08_commit_records.push_back({p.i,p.trailing.first_commit});
  if(cliff_mode>=6){
   if(p.cliff_shadow>=0){episode_started=true;if(net<0)protection_floor=std::max(protection_floor,st.bal);}
   if(episode_started)episode_debt=std::max(0.,episode_debt-p.units*net);
  }
  const double before_settlement=st.bal;st.bal+=p.units*net;
 baseline_trades.push_back({p.i,p.f,j,p.s,p.units,q[p.f].t,q[j].t,p.s?q[p.f].b:q[p.f].a,p.s?q[j].a:q[j].b,p.units*net,int64_t(std::llround(st.bal)),p.gap});
 watchdog_journal.settle(p,q,j,net,before_settlement,st.bal);r03_journal.settle(p,q,j,net,before_settlement,st.bal);
  if(plerci_journal.enabled&&p.coop_eord>=p.f)plerci_journal.add(1,p.i,p.f,p.s,j,p.coop_kind,net,0,p.units,j+1,q[j].t,{double(net),double(p.units)*net,st.bal,double(row(p.i)[15])});
  if(cliff_mode>=6&&protection_floor>=0&&st.bal>=protection_floor)protection_floor=-1.; if(seqRoute){chaincode=(chaincode*3+(net>0?2:net<0?1:0))%27;lastclose[chainpos++%3]=net;}r[1]=j;r[2]=p.order.ord;r[3]=p.order.t;r[4]=q[j].t;r[5]=p.units*net;r[6]=p.gap;r[7]=q[j].t-q[p.f].t>=MAXAGE;r[9]=p.act9;r[10]=p.forced;r[14]=1;diag[1]++;diag[2]+=r[7];diag[3]+=p.gap;diag[4]+=p.forced;
  if((earlyMode==4||earlyMode==8||earlyMode==11)&&p.protect_kind>=0){bool chosen=row(p.i)[15]==1;pa.push_back({p.s,{q[j].t,2*p.protect_kind+chosen,p.protect_mark,p.protect_age,std::clamp(net/100.-(chosen?p.protect_close:p.protect_hold),-5.,5.)}});diag[23]++;if(p.protect_shadow>=0){auto&z=ps[p.protect_shadow];z.actual_done=true;z.actual=net;}}
  if(p.cliff_shadow>=0){auto&v=cs[p.cliff_shadow];v.actual_done=true;v.actual=net;double error=util_cliff(v.reserve+net/100.)-util_cliff(v.reserve+v.mark);pend_ca.push_back({q[j].t,v.s,v.role,v.reserve,v.mark,v.age,std::clamp(error,-5.,5.)});cliff_actual_count++;plerci_journal.add(4,p.i,p.f,p.s,j,v.role,net,0,p.units,j+1,q[j].t,{v.reserve,v.mark,v.age,std::clamp(error,-5.,5.),double(v.anchor)});}
  if(p.act9){hft_journal.add(2,p.i,p.f,p.s,p.anchor,p.act9,p.mark9,p.age9,0,net,net,j+1,q[j].t,std::clamp(net/100.-p.pred,-5.,5.),0,0,0,p.pred,true);pend_actual.push_back({p.s,{q[j].t,p.act9,p.mark9,p.age9,std::clamp(net/100.-p.pred,-5.,5.)}});diag[5]++;if(p.sh>=0){shadows[p.sh].actual_done=true;shadows[p.sh].actual=net;}}
 };
 auto choose9=[&](Position&p,int j,int mark){int i=p.i;int h=0;
  if(forward_hft){if(!fn_menu(p,j,9)){diag[8]++;return 0;}++fh_count[3];}
  else{auto lo=j9+off9[i],hi=j9+off9[i+1];auto it=std::lower_bound(lo,hi,j);if(it==hi||*it!=j){diag[8]++;return 0;}h=it-j9;}
  const auto* pscore=forward_hft?fh_score9:score9+13LL*h;
  const auto* ppred=forward_hft?fh_pred9:pred9+13LL*h;
  const auto* pmask=forward_hft?fh_mask9:mask9+13LL*h;diag[9]++;double best=-1e30;int ac=0;int age=int(q[j].t-q[p.f].t);int64_t now=q[j].t;auto &ba=actual[p.s];auto &bc=correct[p.s];for(auto*b:{&ba,&bc})while(!b->empty()&&now-b->front().t>180000)b->pop_front();
  for(int a=1;a<13;a++){if(!pmask[a])continue;double score=pscore[a];for(int w=0;w<4;w++){double sw=0,sv=0,cw=0,cv=0;for(auto it=ba.rbegin();it!=ba.rend();++it){if(now-it->t>W[w])break;if(it->act!=a)continue;double wt=std::exp(-std::abs(it->mark-mark)/150.-std::abs(it->age-age)/8000.);sw+=wt;sv+=wt*it->value;}for(auto it=bc.rbegin();it!=bc.rend();++it){if(now-it->t>W[w])break;if(it->act!=a)continue;double wt=std::exp(-std::abs(it->mark-mark)/150.-std::abs(it->age-age)/8000.);cw+=wt;cv+=wt*it->value;}score+=WT[w]*sv/(sw+6)+.25*WT[w]*cv/(cw+6);}
   if(score>=.15&&score>best){best=score;ac=a;}}
  if(ac){p.coop_h9score=best;p.pred=ppred[ac];p.mark9=mark;p.age9=age;p.anchor=j;Shadow sh;sh.i=i;sh.f=p.f;sh.s=p.s;sh.anchor=j;sh.mark=mark;sh.age=age;sh.due=q[p.f].t+CUT;int cushion=std::clamp((q[j].a-q[j].b)/2,5,30);for(int k=0;k<6;k++){int a=k+7;sh.alt[k].act=a;sh.alt[k].target=T9[a]+cushion;if((a-5)%2)sh.alt[k].floor=mark-std::max(45,mark/4);}p.sh=shadows.size();shadows.push_back(sh);active_shadows.push_back(p.sh);diag[10]++;hft_journal.add(5,p.i,p.f,p.s,j,ac,mark,age,0,0,0,j,now,p.pred,0,0,0,best);}
  return ac;
 };
 for(int j=next;j<limit;j++){
  int route31_pick=-1; if(advanced.enabled())advanced.advance(q[j].t);
  int native_direction=-2;
  if(native_forward_schedule){
   reciprocal.prefill_aovl(q,j);
   if(reciprocal.aovl().native_r99_decision(j,native_direction)){
    if(cursor+1>=N)throw std::logic_error("native opportunity storage exhausted; no offer discarded");
    native_dynamic_fills[cursor]=native_dynamic_fills[cursor+1]=j;
   }
  }
  const bool scheduled_offer=cursor<N&&f[cursor]==j;
  if(cursor<N&&f[cursor]==j){
   const int k=cursor/2; if(cursor%2||N!=2*(N/2)||f[cursor+1]!=j||side[cursor]!=0||side[cursor+1]!=1||j<1)std::abort();
   const int64_t dt=q[j-1].t;
   if(sense42.enabled){if(sense42.ordinal!=j-1)throw std::logic_error("sensing frontier");sense42.fast.features(sense42_features.data()+180LL*k);auto sw=sense42.clocks.view();std::copy(sw.begin(),sw.end(),sense42_clocks.begin()+80LL*k);}
   if(dl41.enabled&&dl41.last>=0){auto v=dl41.view(j-1,dt);std::copy(v.begin(),v.end(),dl41_views.begin()+k*v.size());}
   if(loss_book.enabled&&loss_book.last>=0){auto v=loss_book.view(j-1,dt);std::copy(v.begin(),v.end(),loss_views.begin()+k*v.size());}
   const auto tier=hg::governor::Tier{1,st.bal>0?1:0};
   const int free=std::max(0,tier.slots-int(open.size()));int state=-1;
   int64_t remain=INT64_MAX;int pending=0;double eq=st.bal,margin=0;
   for(const auto&p:open){eq+=p.units*cash(q,p.f,j-1,p.s);margin+=p.margin;pending+=p.phase==3;
     const int64_t due=p.phase==3?p.order.t:std::min(p.due,p.session_flatten);remain=std::min(remain,std::max<int64_t>(0,due-dt));}
   if(free>0){int eqfree=cap31_mode==2?std::max(1,std::min(3,(3*free+tier.slots-1)/tier.slots)):std::min(3,free);
     state=eqfree==3?6:(eqfree-1)*3+(remain<5000?0:remain<15000?1:2);}
   int chosen=native_forward_schedule?native_direction:cap31_old[k];if(cap31_mode){chosen=-1;double best=0;if(state>=0)for(int s=0;s<2;s++){double v=cap31_scores[(7*k+state)*2+s]-cap31_th[s];if(v>best){best=v;chosen=s;}}}
   // Experimental plumbing probe: same admission, only direction changes on unanimous two-book contrast.
   if(dl41.enabled){int original=chosen,advice=-1;auto*v=dl41_views.data()+k*hg41::View{}.size()+10*20;
    // Compare per-unit actual signed cash, requiring observations for both sides. Virtual uses unique positive winners.
    if(v[0]>0&&v[1]>0){long double a=(long double)v[2]/v[0]-(long double)v[3]/v[1];int64_t b=v[11]-v[12];if(a>0&&b>0)advice=0;else if(a<0&&b<0)advice=1;}
    if(dl41_mode&&chosen>=0&&advice>=0&&!cap31_cond)chosen=advice;
    auto*d=dl41_authority.data()+3LL*k;d[0]=original;d[1]=advice;d[2]=chosen;
   }
   if(reciprocal.enabled()){
     std::array<float,84> peer_top{}; hg43::feature(sense42.clocks.q,int(sense42.clocks.q.size())-1,peer_top.data());
     range05.publish(q,k,j-1);
     reciprocal.publish_aovl(k,j-1,q);
     reciprocal.learn(k,j-1,dt,sense42_features.data()+180LL*k,peer_top.data(),sense42.clocks.view(),dl41,loss_book);
     if(advanced.enabled())advanced.publish(k,j-1,dt,dl41,loss_book);
     if(routes.enabled()){hgroute3::Frame frame;if(route_source){if(route_source(k,j,j-1,dt,state,&frame)!=1)throw std::logic_error("original route source unavailable");}else frame=route_frames[k];routes.learn(k,j-1,dt,sense42_features.data()+180LL*k,peer_top.data(),frame,dl41,loss_book);if(advanced.enabled())advanced.bind_learning(k,reciprocal,routes);}
   }
   const int entry_parent=chosen;
   hg3::EntryPacket native_entry{};
   auto capture_entry=[&](int lane,hg43::Specialist& specialist,int state0,int output,int64_t fit){
     auto& e=native_entry[lane];e.ordinal=j-1;e.time=dt;e.fit_end=fit;e.state=state0<0?6:state0;
     e.input=entry_parent;e.output=output;e.group=specialist.group[k];e.valid=true;
     e.advice=specialist.records[k].a;
     std::copy_n(specialist.trace.data()+12LL*k,12,e.trace.begin());
   };
   const bool dual_ready=sp43.advice&&(!native_forward_schedule||sp43.original_state[k]>=-1);
   if(dual_ready){auto*top=top43.data()+84LL*k;hg43::feature(sense42.clocks.q,int(sense42.clocks.q.size())-1,top);int s0=cap31_mode?state:sp43.original_state[k];chosen=sp43.decide(k,s0,entry_parent,j-1,dt,sense42_features.data()+180LL*k,top,dl41);capture_entry(0,sp43,s0,chosen,-1);}
   // Both independent specialists start from the SAME inherited direction.
   // Unavailable loss predictions are absent; never copy profit weights.
   const bool loss_ready=loss_specialist.advice&&(!loss_masked||
      (loss_available[k]&&loss_fit_end[k]<dt));
   std::array<float,84> loss_top{};
   if(loss_ready){
     if(dual_ready)std::copy_n(top43.data()+84LL*k,84,loss_top.data());else hg43::feature(sense42.clocks.q,int(sense42.clocks.q.size())-1,loss_top.data());
     int s0=cap31_mode?state:loss_specialist.original_state[k];
     int hazard=loss_specialist.decide(k,s0,entry_parent,j-1,dt,sense42_features.data()+180LL*k,loss_top.data(),loss_book.learning_book());
     capture_entry(1,loss_specialist,s0,hazard,loss_masked?loss_fit_end[k]:-1);
   }
   // Reciprocal projections run the unchanged original specialist against
   // the receiving book with independent retrospective state.
   if(entry_peers&&dual_on_loss.advice&&dual_ready){
     auto*top=top43.data()+84LL*k;int s0=cap31_mode?state:dual_on_loss.original_state[k];
     int d=dual_on_loss.decide(k,s0,entry_parent,j-1,dt,sense42_features.data()+180LL*k,top,loss_book.learning_book());
     capture_entry(2,dual_on_loss,s0,d,-1);
   }
   if(entry_peers&&loss_ready&&loss_on_dual.advice){
     int s0=cap31_mode?state:loss_on_dual.original_state[k];
     int d=loss_on_dual.decide(k,s0,entry_parent,j-1,dt,sense42_features.data()+180LL*k,loss_top.data(),dl41);
     capture_entry(3,loss_on_dual,s0,d,loss_fit_end[k]);
   }
   if(reciprocal.enabled())reciprocal.publish_entry(k,native_entry);
   if(joint_entry_consumer){
     if(!reciprocal.enabled()||reciprocal.last_frontier()!=j-1)throw std::logic_error("joint entry frontier");
     // Publish the exact current native proposal before the pre-fill consumer.
     // Only the original quote-only source clock advances here; book learning
     // remains on the preceding received frontier, with strict maturity masks.
     reciprocal.prefill_aovl(q,j);
     int proposed=chosen; joint_entry_live=true;joint_entry_k=k;joint_entry_d=j-1;
     const int status=joint_entry_consumer(this,k,j-1,dt,state,entry_parent,chosen,&proposed);
     joint_entry_live=false;
     if(status!=1||proposed < -1||proposed>1)throw std::logic_error("joint entry consumer returned an invalid candidate");
     // A complete research proposal may change admission as well as direction.
     // Do not erase that evidence. The legacy scheduled execution authority
     // cannot yet admit newly generated native offers; it stays protected.
     if(joint_full_offer_research&&!reciprocal.aovl().native_offer(j))throw std::logic_error("full-offer research: scheduled identity absent from current native union");
     if(joint_entry_authority&&!joint_full_offer_research&&((chosen<0)!=(proposed<0)))throw std::logic_error("joint admission authority requires full native offer research mode");
     const int applied=joint_entry_authority?proposed:chosen;
     joint_entry_journal[k]={k,j-1,dt,state,entry_parent,chosen,proposed,applied};
     chosen=applied;
   }

   // Existing economic authority remains unchanged until qualified joint
   // calibration exists. A destructive prediction is not an order or veto.
   if(k==cap31_override_i)chosen=cap31_override_action;
   cap31_chosen[k]=chosen;
   // Oracle allowed only in explicitly retrospective conditional benchmark.
   int actual=chosen;if(chosen>=0&&cap31_cond&&cap31_oracle[k]>=0)actual=cap31_oracle[k];
   auto*tr=cap31_trace.data()+12LL*k;tr[0]=j-1;tr[1]=tier.slots;tr[2]=open.size();tr[3]=pending;tr[4]=state;tr[5]=chosen;tr[6]=actual;tr[7]=std::llround(st.bal);tr[8]=std::llround(eq);tr[9]=std::llround(margin);tr[10]=remain;tr[11]=0;
   // Expiry only at received fill quote. Original legacy offers were already expiry-filtered.
   if(actual>=0){if(q[j].t-dt<=2000){route31_pick=cursor+actual;tr[11]=1;}else tr[11]=-1;}
   if(r03_journal.enabled)for(int s=0;s<2;s++)r03_journal.route(cursor+s,j,s,q,tr,tier.units,eq,margin,st.bal,cap31_mode,cap31_cond);
  }
  int64_t now=q[j].t;sp43.records.expire(now);loss_specialist.records.expire(now);dual_on_loss.records.expire(now);loss_on_dual.records.expire(now);reciprocal.expire_book_context(now);routes.expire_book_context(now);advanced.expire_book_context(now);range05.receive(q,j);range05full.receive(q,j);if(range05full.enabled())reciprocal.publish_range05(range05full.size(),range05full.matured());if(advanced.enabled())advanced.receive(j,now,q[j].b,q[j].a);if(sense42.enabled)sense42.receive(j,q[j]);dl41.quote(j,now,q[j].b,q[j].a);loss_book.quote(j,now,q[j].b,q[j].a);rt.clock(j,now);if(hgtrail::mode)trail.mature(j);bool gap=j>0&&now-q[j-1].t>GAP;hft_journal.advance(j);if(hft_journal.enabled&&hold.enabled()&&j>0){
    auto h7id=[&](const H7Pending&a){auto it=std::lower_bound(f,f+N,a.f);if(it==f+N||*it!=a.f||it-f+a.s>=N||side[it-f+a.s]!=a.s)throw std::logic_error("H7 identity");return int(it-f)+a.s;};
    for(auto&a:hold.pa)hft_journal.add(0,h7id(a),a.f,a.s,a.anchor,a.action,a.mark,int(q[a.anchor].t-q[a.f].t),a.trend,a.net,a.net,j,a.closed,double(a.action>0&&a.reached&&a.net>=t7(a.action)));
    for(auto&a:hold.pc)if(q[j-1].t-q[a.f].t>=MAXAGE){int val=0,ac=HoldBook::best(q,j-1,a,val);if(ac)hft_journal.add(1,h7id(a),a.f,a.s,a.anchor,ac,a.mark,int(q[a.anchor].t-q[a.f].t),a.trend,a.net,val,j,q[j-1].t,1.);}
  }hold.observe(q,j); e07policy.tick(q,j,gap,delay_for); if(j<real_n){diag[0]++;st.quote_count++;}
  // Separate protective ledger: only matured prior-quote records are consumed.
  if(cliff_mode>=7){episode_debt+=pending_debt;pending_debt=0.;}for(auto&r:pend_ca)ca[r.side].push_back(r);pend_ca.clear();for(auto&r:pend_cc)cc[r.side].push_back(r);pend_cc.clear();
  for(size_t k=0;k<active_cs.size();){auto&v=cs[active_cs[k]];v.gap|=gap;
    if(!v.alt_done&&!v.gap&&now>v.due&&now>=v.due+delay_for(v.f,v.s)&&now<v.deadline&&j>v.anchor){v.alt=cash(q,v.f,j,v.s);v.alt_done=true;}
    if(v.gap||now>=v.deadline||(v.alt_done&&v.actual_done)){
      if(!v.gap&&v.alt_done&&v.actual_done&&v.alt>std::max(0,v.actual)){double regret=util_cliff(v.reserve+v.alt/100.)-util_cliff(v.reserve+v.actual/100.);pend_cc.push_back({now,v.s,v.role,v.reserve,v.mark,v.age,std::clamp(regret,0.,5.)});cliff_correct_count++;plerci_journal.add_corrective(v.f,v.s,j,v.role,v.actual,v.alt,v.reserve,v.mark,v.age,std::clamp(regret,0.,5.),q[j].t);if(cliff_mode>=7)pending_debt+=v.alt-v.actual;}
      active_cs[k]=active_cs.back();active_cs.pop_back();
    }else ++k;
  }
  // Only information from earlier quote ordinals is eligible for adaptation.
  for(auto &r:pend_actual)actual[r.first].push_back(r.second);pend_actual.clear();for(auto&r:pend_correct)correct[r.first].push_back(r.second);pend_correct.clear();
  // Mature only after a later quote. Protective ledger independent of HFT09.
  for(auto &r:pa)prot_actual[r.first].push_back(r.second);pa.clear();for(auto&r:pc)prot_correct[r.first].push_back(r.second);pc.clear();
  for(size_t k=0;k<active_ps.size();){auto&sh=ps[active_ps[k]];sh.gap|=gap; if(!sh.alt_done&&!sh.gap&&now>sh.due&&now>=sh.due+delay_for(sh.f,sh.s)&&now<sh.deadline){sh.alt=cash(q,sh.f,j,sh.s);sh.alt_done=true;}if(sh.gap||now>=sh.deadline){if(!sh.gap&&sh.actual_done&&sh.alt_done&&sh.alt>std::max(0,sh.actual)){pc.push_back({sh.s,{now,sh.kind,sh.mark,sh.age,std::min(5.,(sh.alt-sh.actual)/100.)}});diag[24]++;}active_ps[k]=active_ps.back();active_ps.pop_back();}else ++k;}
  if(earlyMode>=3)while(!attempts.empty()&&now-attempts.front()>7000)attempts.pop_front();
  // Advance independent counterfactual contracts using this quote, even after actual exit.
  for(size_t k=0;k<active_shadows.size();){auto&sh=shadows[active_shadows[k]];sh.gap|=gap;int val=cash(q,sh.f,j,sh.s);int64_t age=now-q[sh.f].t;
   if(!sh.gap)for(auto &a:sh.alt){if(a.done)continue;if(a.order.t<0&&now>=sh.due)a.order={-1,sh.due};if(ready(a.order,j,now,delay_for(sh.f,sh.s))){a.done=age<MAXAGE;a.val=val;continue;}if(a.order.t<0&&j>sh.anchor&&now<sh.due&&(val>=a.target||val<=a.floor))a.order={j,now};}
   if(sh.gap||age>=MAXAGE){if(!sh.gap&&sh.actual_done){int best=std::max(0,sh.actual),a=0;for(auto&alt:sh.alt)if(alt.done&&alt.val>best){best=alt.val;a=alt.act;}if(a){hft_journal.add(3,sh.i,sh.f,sh.s,sh.anchor,a,sh.mark,sh.age,0,sh.actual,best,j+1,now,std::min(5.,(best-sh.actual)/100.),0,0,0,0,true);pend_correct.push_back({sh.s,{now,a,sh.mark,sh.age,std::min(5.,(best-sh.actual)/100.)}});diag[6]++;}}active_shadows[k]=active_shadows.back();active_shadows.pop_back();}else ++k;
  }
  // Timed orders may become due between ticks. On an observed tick, execute pending orders first.
  for(size_t k=0;k<open.size();){auto&p=open[k];p.gap|=gap;int64_t cap=q[p.f].t+CUT;
   // E06 stale-quote watchdog. Simulated independent timer at last observed quote + 2s.
   // Use only the previous observed mark. A resumed quote may witness a fill, never a fabricated quote.
   if(watchdog_enabled&&gap&&p.phase!=3&&j>p.f){const int64_t stale=q[j-1].t+GAP;
     if(stale<p.due&&stale<p.session_flatten&&stale<cap){watchdog_journal.timer(p,q,j,stale,delay_for(p.f,p.s));timer(p,stale);++watchdog_requests;}}
   if(earlyMode==12&&risk&&gap&&p.phase!=3&&j>p.f){int64_t stale=q[j-1].t+GAP;double need=(q[j-1].a/leverage+q[j-1].a-q[j-1].b+2)/100.;double reserve=st.bal/(100.*p.units)-need;if(stale<p.due&&reserve<buffer&&cash(q,p.f,j-1,p.s)<0){plerci_journal.add(2,p.i,p.f,p.s,j,-1,cash(q,p.f,j-1,p.s),1,p.units,j,q[j].t,{reserve,buffer,double(stale),double(p.due)});timer(p,stale);row(p.i)[15]=2;diag[22]++;}}
   if(p.phase!=3&&now>=p.session_flatten&&p.session_flatten<p.due){r03_journal.order(3,p,q,j,p.session_flatten,st.bal);timer(p,p.session_flatten);++session_requests;}if(p.phase!=3&&now>=p.due){r03_journal.order(4,p,q,j,p.due,st.bal);timer(p,p.due);}if(guard&&p.phase==3&&now-q[p.f].t>=MAXAGE&&!ready(p.order,j,now,delay_for(p.f,p.s)))diag[21]++;if(ready(p.order,j,now,delay_for(p.f,p.s))){close(p,j);open.erase(open.begin()+k);continue;}++k;}
  // Account metrics and existing archived 1:50 / 50% stress rules (separate risk scenarios).
  auto eqm=mark_equity(j);
  if(risk&&eqm.second>0&&eqm.first<=.5*eqm.second){auto it=std::min_element(open.begin(),open.end(),[&](auto&a,auto&b){return a.units*cash(q,a.f,j,a.s)<b.units*cash(q,b.f,j,b.s);});if(it!=open.end()&&it->phase!=3){r03_journal.order(5,*it,q,j,now,st.bal,eqm.first,eqm.second);it->forced=true;request(*it,j,now);diag[11]++;}}
  if(e07.enabled())e07.receive(q,j,dl41,open);
  // Protective proposal at a causal structural event. Never change inherited model coefficients.
  for(auto&p:open){if(p.phase==3)continue;int i=p.i,mark=cash(q,p.f,j,p.s);int64_t cap=q[p.f].t+CUT;if(j<=p.f)continue;
   
#ifdef HGAOVL_RESEARCH_SOURCE_REPLAY
   if(e07policy.enabled()&&e07.enabled()) {const auto&ix=e07.indices(p.i,p.s);if(!ix.empty()){const auto*fr=e07.frame(ix.back(),j);if(fr&&fr->ordinal==j&&e07policy.propose(*fr,q,eqm.first,p.margin,risk)){request(p,j,now);row(p.i)[15]=1;diag[19]++;continue;}}}
#endif
   // Observe the entire position prefix; candidate authority is restricted to one fragile position.
   if(p.peak_j<0){p.hi=p.lo=cash(q,p.f,p.f,p.s);p.peak_j=p.f;}
   if(mark>p.hi){p.hi=mark;p.peak_j=j;}p.lo=std::min(p.lo,mark);
   auto capture=[&](){if((!coop_file&&!r05_receive)||p.phase==3)return;int age=int(now-q[p.f].t),bin=age/1500;if(age<250||age>=CUT)return;
    bool fresh=bin!=p.coop_bin||p.phase!=p.coop_phase||p.act7!=p.coop_h7||p.act9!=p.coop_h9||p.coop_eord!=p.coop_pe;
    if(!fresh)return;p.coop_bin=bin;p.coop_phase=p.phase;p.coop_h7=p.act7;p.coop_h9=p.act9;p.coop_pe=p.coop_eord;
    CoopRow rr{};rr.i=i;rr.j=j;float*x=rr.x;
    x[0]=p.s;x[1]=age*.001;x[2]=mark*.01;x[3]=p.hi*.01;x[4]=p.lo*.01;x[5]=(p.hi-mark)*.01;x[6]=(now-q[p.peak_j].t)*.001;x[7]=(q[j].a-q[j].b)*.01;x[8]=(now-q[j-1].t)*.001;x[9]=p.gap;x[10]=(now%86400000)/86400000.;
    const int ws[]={250,1000,3000,7000,14000,30000};for(int k=0;k<6;k++){int l=int(std::lower_bound(q,q+j+1,now-ws[k],[](const Q&a,int64_t t){return a.t<t;})-q);x[11+2*k]=(p.s?-1:1)*(q[j].a+q[j].b-q[l].a-q[l].b)*.005;x[12+2*k]=(j-l)*1000./ws[k];}
    x[23]=p.phase;x[24]=p.act7;x[25]=p.act9;x[26]=p.phase?std::min(100.,(double(p.target)-mark)*.01):0;x[27]=p.floor==INT32_MIN?0:(mark-p.floor)*.01;x[28]=(p.due-now)*.001;x[29]=p.hold_reached;
    x[30]=p.coop_h7ord<0?-1:(now-q[p.coop_h7ord].t)*.001;x[31]=p.coop_h7score;x[32]=p.coop_h7prob;x[33]=p.coop_h7adj;x[34]=p.coop_h7bonus;x[35]=p.coop_h9score;x[36]=p.pred;
    x[37]=p.coop_kind;x[38]=p.coop_eord<0?-1:(now-q[p.coop_eord].t)*.001;x[39]=p.coop_e_gain;x[40]=p.coop_e_benefit;x[41]=p.coop_e_util;x[42]=p.coop_e_adv;x[43]=p.coop_e_rho;x[44]=p.coop_e_seq;
    x[45]=p.coop_cord<0?-1:(now-q[p.coop_cord].t)*.001;x[46]=p.coop_cu;x[47]=p.coop_cb;x[48]=p.coop_cg;x[49]=protection_floor>=0&&st.bal<protection_floor;
    x[50]=std::log1p(std::max(0.,st.bal/100.));x[51]=std::log1p(std::max(0.,(eqm.first-eqm.second)/100.));x[52]=p.units;x[53]=open.size();x[54]=chaincode;x[55]=(lastclose[0]+lastclose[1]+lastclose[2])*.01;
    if(r05_receive)r05_records.push_back(rr);
    if(coop_file){coop_buf.push_back(rr);++coop_rows;if(coop_buf.size()>=8192)flush_coop();}};
   auto integrated_trailing=[&](){
    if(!hgtrail::mode||p.phase==3)return;
    hgtrail::Context c;c.side=p.s;c.group=hgtrail::state_group(p.phase,mark,int(now-q[p.f].t));
    auto &x=c.x;auto squash=[](double v){return float(std::tanh(v));};
    // Direct live inherited decisions, age/staleness and current protective contract.
    x[0]=p.phase*.5f;x[1]=p.act7/70.f;x[2]=p.act9/12.f;x[3]=p.coop_h7prob;
    x[4]=squash(p.coop_h7score);x[5]=squash(p.coop_h7adj);x[6]=squash(p.coop_h7bonus);
    x[7]=squash(p.coop_h9score);x[8]=squash(p.pred);x[9]=squash(p.coop_e_gain);
    x[10]=squash(p.coop_e_benefit);x[11]=squash(p.coop_e_util);x[12]=squash(p.coop_e_adv);
    x[13]=squash(p.coop_cb);x[14]=squash(p.coop_cg);
    x[15]=p.coop_eord<0?-1.f:squash((now-q[p.coop_eord].t)*.001);
    x[16]=std::clamp(float(p.due-now)/30000.f,0.f,1.f);x[17]=squash(mark*.01);x[18]=squash((p.hi-mark)*.01);
    x[19]=squash((p.hi-p.lo)*.01);x[20]=squash((q[j].a-q[j].b)*.01);
    const double free=eqm.first-eqm.second; x[21]=squash(free/std::max(1.,st.bal));
    x[22]=squash(eqm.second/std::max(1.,eqm.first));x[23]=open.size()/6.f;
    // Original R99 causal score bundle (no oracle side or future outcome as feature).
    // Compress all seven BUY/SELL forecast pairs to two signed summaries, retaining
    // raw scores in the separate entry bridge for later fitted models.
    if(hgtrail::entry&&p.i<hgtrail::entry_n){const float*e=hgtrail::entry+int64_t(p.i)*hgtrail::ENTRY_F;
     double chosen=0,disagree=0;for(int k=0;k<7;k++){double d=e[2*k+p.s]-e[2*k+1-p.s];chosen+=std::tanh(d);disagree+=d>0?1.:d<0?-1.:0.;}x[24]=chosen/7.;x[25]=disagree/7.;}
    else if(hgtrail::mode>=2){++hgtrail::stats[9];return;} // fail closed, never substitute oracle confidence
    const int64_t ww[]={60000,900000,3600000};for(int k=0;k<3;k++){auto l=std::lower_bound(q,q+j+1,now-ww[k],[](const Q&a,int64_t t){return a.t<t;});x[26+k]=squash((p.s?-1.:1.)*(q[j].a+q[j].b-l->a-l->b)*.005);}
    // Additional inherited contract state and marked exposure, not a new detached predictor.
    x[29]=p.target==INT32_MAX?1.f:squash((p.target-mark)*.01);
    x[30]=p.floor==INT32_MIN?-1.f:squash((mark-p.floor)*.01);
    x[31]=p.coop_h7ord<0?-1.f:squash((now-q[p.coop_h7ord].t)*.001);
    x[32]=squash(p.coop_e_rho);x[33]=p.coop_e_seq;
    x[34]=p.phase==2?squash((now-q[p.f].t)*.001-p.age9*.001):0;
    x[35]=squash(p.margin/std::max(1.,free));x[36]=p.units*.1f;
    x[37]=hgtrail::entry&&p.i<hgtrail::entry_n?(hgtrail::entry[int64_t(p.i)*hgtrail::ENTRY_F+15]==p.s?1.f:-1.f):0.f;
    double exposure=0,tot=0;for(auto&o:open){exposure+=(o.s==p.s?1.:-1.)*o.units;tot+=o.units;}x[38]=float(exposure/std::max(1.,tot));x[39]=squash(std::log1p(std::max(0.,st.bal/100.))*.1);
    const bool latch=(protection_floor>=0&&st.bal<protection_floor)||(cliff_mode>=7&&episode_debt>0.);
    hgbranch::Evidence a{};a.phase=p.phase;a.act7=p.act7;a.act9=p.act9;a.base_floor=p.floor;a.target=p.target;a.early_current=p.coop_eord==j;a.cliff_current=p.coop_cord==j;a.latch=latch;a.pending=p.phase==3;a.group=c.group;a.side=p.s;a.mark=mark;a.units=p.units;a.open_count=int(open.size());a.now=now;a.due=p.due;a.balance=st.bal;a.equity=eqm.first;a.margin=eqm.second;
    // Retain original H3R context and opportunity-chain inputs. Observer
    // never calls grant, gate, add, choose, or changes any decision.
    if(r08_financial_receive&&!p.trailing.visits[c.group].used){
      R08FinancialRow rr{};rr.i=p.i;rr.j=j;rr.side=p.s;rr.group=c.group;rr.units=p.units;rr.now=now;rr.balance=st.bal;rr.equity=eqm.first;rr.margin=eqm.second;
      rr.eligible=!p.gap&&!latch&&!a.pending&&p.due>now;
      std::copy(c.x.begin(),c.x.end(),rr.x);
      hgchain::features(q,f,side,out,cursor,j,p.i,p.s,st.bal,eqm.first,eqm.second,p.units,chain_reserve.data(),buffer,rr.x+40);
      r08_financial_records.push_back(rr);
    }
    if(hgbranch::mode==4){
     bool already=hgchain::granted.size()==size_t(N)&&hgchain::granted[p.i];
     bool fresh=!p.trailing.visits[c.group].used;
     hgbranch::chain_allow=already;
     if(!already&&fresh&&!p.gap&&!latch&&p.due>now&&hgchain::model_mode){
       hgchain::X z{};std::copy(c.x.begin(),c.x.end(),z.begin());
       hgchain::features(q,f,side,out,cursor,j,p.i,p.s,st.bal,eqm.first,eqm.second,p.units,chain_reserve.data(),buffer,z.data()+40);
       hgbranch::chain_allow=hgchain::gate(p.i,N,p.s,c.group,now,z,true,j,p.units,st.bal,eqm.first,eqm.second);
     }
    }
    int action=trail.observe(p.trailing,c,p.i,p.f,j,now,mark,p.hi,p.units,q[j].a-q[j].b,int(p.due-now),p.gap,latch,a);
    if(action!=hgtrail::NONE)request(p,j,now);
   };
   // Destructors run in reverse order: the legacy observer captures the unmodified
   // inherited state first, then the experimental trailing decision is evaluated.
   After integrated{integrated_trailing};After observer{capture};
   if(plerci_journal.enabled&&risk&&seqRoute&&(policy&1)&&open.size()==1){
    double need=((p.s?q[j].b:q[j].a)/leverage+q[j].a-q[j].b+2)/100.;double reserve=st.bal/(100.*p.units)-need;
    if(reserve<buffer&&reserve<=40.){int neg=0;for(int c:lastclose)neg+=std::max(0,-c);float x[F];feature(q,p,j,reserve,buffer,chaincode,neg,x);
     hgplerci::Record row;row.m={9,i,p.f,p.s,j,int(p.hi>0),mark,0,p.units,j,now,F};std::copy_n(x,F,row.v.begin());plerci_journal.rows.push_back(row);}
   }
   if((collecting||cliff_mode||rcollect||release_cb||ri>=0)&&risk&&seqRoute&&(policy&1)&&open.size()==1){
    double need=((p.s?q[j].b:q[j].a)/leverage+q[j].a-q[j].b+2)/100.;double reserve=st.bal/(100.*p.units)-need;
    if(reserve<buffer&&reserve<=40.){int neg=0;for(int c:lastclose)neg+=std::max(0,-c);float x[F];feature(q,p,j,reserve,buffer,chaincode,neg,x);
      if(collecting){evidence.push_back(float(i));evidence.push_back(float(j));evidence.insert(evidence.end(),x,x+F);}
      bool take=false; int role=p.hi>0; double u=0,b=0,g=0; bool blocked_now=false;
      if(cliff_mode){u=score(0,x);b=score(1,x);g=score(2,x);take=u>0&&(cliff_mode==1?b>0:(b>0&&g>0));}
      if(cliff_mode>=5){u+=adapt_cliff(ca[p.s],role,reserve,x[2],x[1],now)-adapt_cliff(cc[p.s],role,reserve,x[2],x[1],now);take=u>0&&b>0&&g>0;
       if(take&&cliff_mode>=6){blocked_now=(protection_floor>=0&&st.bal<protection_floor)||(cliff_mode>=7&&episode_debt>0.);if(blocked_now){take=false;++episode_blocked;}}
      }
      // Candidate menu: first age landmarks, first peak giveback crossings, first positive-to-negative transition.
      // These are observation events, never fixed stop commands. No future labels or stress delay are features.
      if(rcollect||release_cb||ri>=0){
       unsigned mask=0;int age=int(now-q[p.f].t);const int ages[]={500,1000,3000,7000,14000,20000};for(int k=0;k<6;k++)if(age>=ages[k])mask|=1u<<k;
       const int dd[]={25,50,100};for(int k=0;k<3;k++)if(p.hi>0&&p.hi-mark>=dd[k])mask|=1u<<(6+k);
       if(role&&mark<0)mask|=1u<<9;if(mark<0)mask|=1u<<10;
       unsigned fresh=mask&~p.seen;p.seen|=mask;int ev=fresh?__builtin_ctz(fresh):-1;
       bool inherited=take;
       // Never release during the inherited recovery latch; protect the capital-recovery state.
       bool latch=(protection_floor>=0&&st.bal<protection_floor)||(cliff_mode>=7&&episode_debt>0.);
       if(now<p.block_until)take=false;
       if((inherited||fresh)&&now>=p.block_until&&!p.override_seen&&!latch){
        double v[RF];for(int k=0;k<F;k++)v[k]=x[k];
        v[28]=u;v[29]=b;v[30]=g;v[31]=st.bal/(100.*p.units);v[32]=st.min_eq/(100.*p.units);v[33]=st.max_dd/(100.*p.units);v[34]=double(now-q[start_j].t)*.001;v[35]=new_count;v[36]=cliff_actual_count;v[37]=cliff_correct_count;v[38]=lastclose[(chainpos+2)%3]/100.;v[39]=lastclose[(chainpos+1)%3]/100.;v[40]=episode_blocked;
        v[41]=inherited;v[42]=ev;v[43]=cliff_mode!=0;v[44]=rchanged;regime(q,j,p.s,v+45);
        if(rcollect){release_trace.push_back(i);release_trace.push_back(j);release_trace.push_back(inherited);release_trace.insert(release_trace.end(),v,v+RF);}
        int act=-1;hgplerci::TransportCapture tc;if(rchanged<rmax){if(i==ri&&j==rj)act=ra;else if(release_cb){hgplerci::CaptureScope scope(plerci_journal.enabled?&tc:nullptr);act=release_cb(v,RF,rchanged);}}
        plerci_journal.add_transport(i,p.f,p.s,j,ev,mark,act,p.units,now,tc);
        plerci_journal.add_release(i,p.f,p.s,j,ev,mark,act,p.units,j,now,v,RF);
        // 0 = baseline, 1 = release close, 2 = veto this discretionary exit for this position.
        if(act==1&&!inherited){take=true;p.override_seen=true;++rchanged;}
        if(act==2&&inherited){take=false;p.override_seen=true;p.block_until=std::numeric_limits<int64_t>::max();++rchanged;}
       }
      }
      p.coop_cord=j;p.coop_cu=u;p.coop_cb=b;p.coop_cg=g;
      plerci_journal.add(3,i,p.f,p.s,j,role,mark,take,p.units,j,now,{u,b,g,reserve,buffer,double(blocked_now),protection_floor,episode_debt});
      if(take&&cliff_mode>=5){plerci_journal.remember(p.f,p.s,p.i,p.units);CliffShadow v{p.f,p.s,role,j,reserve,x[2],x[1],std::min(p.due,q[p.f].t+CUT),q[p.f].t+MAXAGE};p.cliff_shadow=cs.size();cs.push_back(v);active_cs.push_back(p.cliff_shadow);}
      if(take){request(p,j,now);++new_count;continue;}
    }
   }
   int native_kind=forward_protection?native_protection_event(p,j,mark):-1;
   if(!forward_protection)while(p.rowE<offE[i+1]&&jE[p.rowE]<j)++p.rowE;
   if(earlyMode&&!p.gap&&(forward_protection?native_kind>=0:(p.rowE<offE[i+1]&&jE[p.rowE]==j))){
    int h=forward_protection?int(plerci_forecast_count-1):p.rowE,kind=forward_protection?native_kind:eventE[h],age=int(now-q[p.f].t);const float*z=forward_protection?plerci_forecast:forecastE+(seqRoute?65:60)*int64_t(h);float local[60];
    if(seqRoute){
      int neg=0;for(int c:lastclose)neg+=std::max(0,-c);int bin=neg==0?0:neg<=50?1:neg<=200?2:3;
      double extra=chain_reserve[chaincode*4+bin];
      double need=(q[j].a/leverage+q[j].a-q[j].b+2)/100.;double equity=st.bal;for(const auto&o:open)equity+=o.units*cash(q,o.f,j,o.s);
      double reserve=std::min(st.bal,equity)/(100.*p.units)-need;
      // Sequence controller earns authority only when realized and floating reserve cover the inherited gap buffer plus prior conditional closure-chain ES.
      if(!risk||reserve>=buffer+extra){std::copy(z,z+60,local);local[0]=z[60];local[1]=z[61];for(int l=0;l<3;l++)local[51+l]=z[62+l];z=local;diag[7]++;}
    }
    p.coop_eord=j;p.coop_kind=kind;p.coop_e_gain=z[0];p.coop_e_benefit=z[1];p.coop_e_seq=(z==local);
    double gain=z[0],benefit=z[1];
    if((earlyMode==4||earlyMode==8||earlyMode==11)){gain+=adjust(p.s,kind,mark,age,now,true)-adjust(p.s,kind,mark,age,now,false)-regret(p.s,kind,mark,age,now);diag[25]++;}
    // Stress-inclusive action values; full signed capital-continuity utility near the affordability cliff.
    bool exit=benefit>0&&gain>0;
    if(earlyMode>=2&&earlyMode<=4)exit=benefit>0&&gain+loss_weight*benefit>0;
    if((earlyMode==3||(earlyMode==4||earlyMode==8||earlyMode==11))&&risk){
      double need=(q[j].a/leverage+q[j].a-q[j].b+2)/100.;double spare=st.bal/(100.*p.units)-need;double rho=std::clamp(spare/std::max(.01,buffer),0.,1.);double util=gain+rho*loss_weight*benefit;double advantage=0;
      if(open.size()==1&&rho<1.){double thr=need-st.bal/(100.*p.units)-mark/100.;double pH=cdf(z+9,thr),pC=cdf(z+26,thr);advantage=pH-pC;double reserveAdv=cdf(z+9,thr+buffer)-cdf(z+26,thr+buffer);double opp=std::max(0.,double(z[46]));util+=opp*advantage+(1-rho)*buffer*reserveAdv;}
      bool adjusted=util>0&&(benefit>0||advantage>0);if(adjusted&&!exit)diag[26]++;if(!adjusted&&exit)diag[35]++;exit=adjusted;
    }
    if(earlyMode>=5){
      double expected=0,robust=1e30,ben=0;
      for(int l=0;l<3;l++){double b=(z[48+l]-z[57+l])/std::max(1e-6,loss_weight);ben+=b/3.;double val=z[48+l]-z[51+l];expected+=val/3.;robust=std::min(robust,val);}
      // Same decision under unknown realized latency; 5 expected, 6 robust.
      exit=ben>0&&(earlyMode==5?expected:robust)>0;
      if(earlyMode>=7&&risk){
        double need=(q[j].a/leverage+q[j].a-q[j].b+2)/100.;double reserve=st.bal/(100.*p.units)-need;
        double rho=std::clamp(reserve/std::max(.01,buffer),0.,1.);double util=1e30;
        for(int l=0;l<3;l++){double u=z[57+l]+rho*(z[48+l]-z[57+l])-z[51+l];u+=(1-rho)*z[54+l];util=std::min(util,u);}
        double threshold=need-st.bal/(100.*p.units)-mark/100.;double adv=cdf(z+9,threshold)-cdf(z+26,threshold);double reserveAdv=cdf(z+9,threshold+buffer)-cdf(z+26,threshold+buffer);
        if(open.size()==1&&rho<1)util+=(1-rho)*buffer*reserveAdv;
        if(earlyMode==8)util+=adjust(p.s,kind,mark,age,now,true)-adjust(p.s,kind,mark,age,now,false)-regret(p.s,kind,mark,age,now);
        bool e=ben>0&&util>0&&(rho>=1.||adv>=0.);if(e&&!exit)diag[26]++;if(!e&&exit)diag[35]++;exit=e;
      }
      if(earlyMode==8&&!risk)exit=ben>0&&robust+adjust(p.s,kind,mark,age,now,true)-adjust(p.s,kind,mark,age,now,false)-regret(p.s,kind,mark,age,now)>0;
    }
    if(earlyMode>=9){
      // Preserve direct parent discrimination; apply only centered latency corrections and high-value regret.
      double avgU=(z[48]+z[49]+z[50])/3.,avgG=(z[57]+z[58]+z[59])/3.;
      double need=(q[j].a/leverage+q[j].a-q[j].b+2)/100.;double reserve=st.bal/(100.*p.units)-need;
      double rho=(risk&&earlyMode>=10)?std::clamp(reserve/std::max(.01,buffer),0.,1.):1.;
      double util=1e30;
      for(int l=0;l<3;l++){double devG=z[57+l]-avgG;double devLoss=z[48+l]-avgU-devG;double u=z[0]+devG+rho*(loss_weight*z[1]+devLoss)-z[51+l];if(risk&&earlyMode>=10)u+=(1-rho)*z[54+l];util=std::min(util,u);}
      double adv=0;
      if(risk&&earlyMode>=10&&rho<1.&&open.size()==1){double thr=need-st.bal/(100.*p.units)-mark/100.;adv=cdf(z+9,thr)-cdf(z+26,thr);double resAdv=cdf(z+9,thr+buffer)-cdf(z+26,thr+buffer);util+=(1-rho)*buffer*resAdv;}
      if(earlyMode==11)util+=adjust(p.s,kind,mark,age,now,true)-adjust(p.s,kind,mark,age,now,false)-regret(p.s,kind,mark,age,now);
      p.coop_e_util=util;p.coop_e_adv=adv;p.coop_e_rho=rho;
      exit=z[1]>0&&util>0&&adv>=0;
    }
    if((earlyMode==4||earlyMode==8||earlyMode==11)){p.protect_kind=kind;p.protect_mark=mark;p.protect_age=age;p.protect_hold=z[7];p.protect_close=z[8];}
    // New action authority only for a thin-reserve single-position account, not the frozen hold/profit engines.
    if((policy&2)&&risk&&seqRoute&&open.size()==1){double need=((p.s?q[j].b:q[j].a)/leverage+q[j].a-q[j].b+2)/100.;double reserve=st.bal/(100.*p.units)-need;
      if(reserve<buffer&&reserve<=40.){bool e=utility_at(exit_util+5LL*h,reserve)>0;if(e&&!exit)diag[23]++;if(!e&&exit)diag[24]++;exit=e;}}
    plerci_journal.add(0,i,p.f,p.s,j,kind,mark,exit,p.units,j,now,{p.coop_e_gain,p.coop_e_benefit,p.coop_e_util,p.coop_e_adv,p.coop_e_rho,double(p.coop_e_seq),double(h),st.bal});
    if(exit){request(p,j,now);row(i)[15]=1;diag[19]++;diag[27+kind]++;if((earlyMode==4||earlyMode==8||earlyMode==11)){ProtectShadow sh{p.s,p.f,kind,mark,age,cap,q[p.f].t+MAXAGE};p.protect_shadow=ps.size();ps.push_back(sh);active_ps.push_back(p.protect_shadow);}continue;}
   }
   if(p.phase==2){if(mark>=p.target||mark<=p.floor)request(p,j,now);continue;}
   bool anchor=false;
   if(forward_hft){
     // Original HFT07 candidates: first observed quote, time bucket change, positive tier crossings.
     int age=int(now-q[p.f].t),prevage=int(q[j-1].t-q[p.f].t),prevmark=cash(q,p.f,j-1,p.s);
     auto bucket=[](int a){return a<4000?a/250:16+(a-4000)/500;};
     bool crossed=false;for(int v:{0,100,200,300,500})crossed|=(mark>=v&&prevmark<v);
     if(!p.gap&&mark>=49&&age<26250&&(j==p.f+1||bucket(age)!=bucket(prevage)||crossed))anchor=fn_menu(p,j,7);
   }else{while(p.row7<off7[i+1]&&j7[p.row7]<j)++p.row7;anchor=p.row7<off7[i+1]&&j7[p.row7]==j;}
   if(p.phase==1){if(mark<p.target)continue;p.hold_reached=true;int old=t7(p.act7),idx=old==200?1:old==300?2:3;int a=anchor&&!p.gap?fn_h7(p,j,old,forward_hft?fh_fixed[idx]:ch7[p.row7*4+idx]):0;if(a){hft_journal.add(4,p.i,p.f,p.s,j,a,mark,int(now-q[p.f].t),p.hold_trend,0,0,j,now,0,p.coop_h7prob,p.coop_h7adj,p.coop_h7bonus,p.coop_h7score);commit7(p,a,now,cap);row(i)[8]++;continue;}
    int ac=(mode==2&&!p.gap&&mark>=100&&mark<500)?choose9(p,j,mark):0;if(ac)contract9(p,ac,mark,q[j].a-q[j].b,now,cap);else {
      hft_journal.add(6,p.i,p.f,p.s,j,p.act7,mark,int(now-q[p.f].t),p.hold_trend,0,0,j,now,0,p.coop_h7prob,p.coop_h7adj,p.coop_h7bonus,p.coop_h7score);
      request(p,j,now);
    }continue;}
   if(mode>0&&anchor&&!p.gap){int a=fn_h7(p,j,0,forward_hft?fh_fixed[0]:ch7[p.row7*4]);if(a){hft_journal.add(4,p.i,p.f,p.s,j,a,mark,int(now-q[p.f].t),p.hold_trend,0,0,j,now,0,p.coop_h7prob,p.coop_h7adj,p.coop_h7bonus,p.coop_h7score);commit7(p,a,now,cap);row(i)[8]++;}}
  }
  // Frozen approved entry requests were issued on previous quote. Execute only here, never prefilter by coverage.
  while(cursor<N&&f[cursor]==j){int i=cursor++;if(i!=route31_pick){row(i)[0]=6;continue;}if(rt.start_needed(i))rt.begin(i,side[i],now,rt_eq(j));if(earlyMode>=3)attempts.push_back(now);auto*r=row(i);r[12]=j-1;r[11]=side[i]?q[j].b:q[j].a;diag[12]++;auto r03_receipt=r03_journal.admission(i,j,side[i],q,st,open,guard,risk);auto r03_finish=[&](){r03_journal.finish(r03_receipt,r,st,open);};if(i==skip_i){r[0]=6;r03_finish();continue;}const SessionWindow* sw=nullptr;if(window_count){sw=session_at(now);const auto* dw=session_at(q[j-1].t);if(!sw||sw!=dw||now>=sw->entry_end){r[0]=5;++session_denied;r03_finish();continue;}}if(guard&&std::any_of(open.begin(),open.end(),[&](const Position&p){return now-q[p.f].t>=MAXAGE;})){r[0]=2;diag[20]++;diag[13]++;r03_finish();continue;}const auto tier=hg::governor::Tier{1,st.bal>0?1:0};if(tier.slots<=0||open.size()>=size_t(tier.slots)){r[0]=2;diag[13]++;r03_finish();continue;}double margin=r[11]*tier.units/leverage;eqm=mark_equity(j);int mark0=tier.units*cash(q,j,j,side[i]);if(risk&&(st.bal<=0||eqm.first+mark0<eqm.second+margin)){r[0]=3;diag[14]++;r03_finish();continue;}// Separate account admission authority, no change to the scheduled signal or side.
    if((policy&1)&&risk&&seqRoute&&open.empty()){double reserve=(eqm.first+mark0-margin)/(100.*tier.units);if(reserve<buffer&&reserve<=40.){const float* e=entry_util+5LL*i;double u=utility_at(e,reserve);plerci_journal.add(8,i,j,side[i],j,0,mark0,u<0,tier.units,j,now,{reserve,buffer,u,e[0],e[1],e[2],e[3],e[4]});if(u<0){r[0]=4;diag[25]++;r03_finish();continue;}}}
    Position p;p.i=i;p.f=j;p.s=side[i];p.row7=off7[i];p.rowE=offE[i];p.due=now+CUT;if(sw)p.session_flatten=sw->flatten;p.margin=margin;p.units=tier.units;r[16]=tier.units;r[0]=1;r[13]=open.size()+1;open.push_back(p);dl41.fill(i,j,now,q[j].b,q[j].a,p.s,p.units);loss_book.fill(i,j,now,q[j].b,q[j].a,p.s,p.units);diag[15]++;mark_equity(j);r03_finish();}
  if(rt.finish_needed(now))rt.finish(j,now,rt_eq(j),row);
  if(reciprocal.aovl().enabled())reciprocal.observe_aovl(q,j,dl41,loss_book);
  if(joint_entry_consumer&&reciprocal.aovl().native_offer_enabled()){
   const bool native_offer=reciprocal.aovl().native_offer(j);
   joint_offer_coverage[0]+=scheduled_offer; joint_offer_coverage[1]+=native_offer;
   joint_offer_coverage[2]+=scheduled_offer&&native_offer;
   joint_offer_coverage[3]+=scheduled_offer&&!native_offer;
   joint_offer_coverage[4]+=native_offer&&!scheduled_offer;
   if(scheduled_offer!=native_offer){joint_offer_gaps.push_back({j,scheduled_offer?1:2});
    if(joint_full_offer_research)throw std::logic_error("full-offer research: native union and paired execution rows disagree");}
  }
  if(received_lifecycle.enabled())received_lifecycle.receive(q,j,dl41);
  if(early.enabled())early.receive(j,now,q[j].b,q[j].a);
  if(structural.enabled())structural.receive(j,now,q[j].b,q[j].a);
  if(passage.enabled())passage.receive(j,now,q[j].b,q[j].a);
  if(stage19.enabled())stage19.receive(j,now,q[j].b,q[j].a);
  wu34_frame(j,gap);
  if(!separated_producer){dispatch_h06(j,gap);wu35_seal();}
 }
 next=limit;
 }
 void wu35_seal(){
  h06r4d_rows.seal(h06r4d_rows.size());h06r4e_rows.seal(h06r4e_rows.size());
  if(h06r4f_rows.resident()>=wu35j::BLOCK||h06r4f_paths.resident()>=wu35j::BLOCK){
   size_t row=h06r4f_rows.size(),path=h06r4f_paths.size();
   for(const auto&a:h06r4b_active){if(a.seq_path>=0)path=std::min(path,size_t(a.seq_path));for(auto&p:a.seq_pending)row=std::min(row,p.row);}
   h06r4f_rows.seal(row);h06r4f_paths.seal(path);
  }
 }
 void dispatch_h06(int j,bool gap){
 const int64_t now=q[j].t;auto row=[&](int id){return receipt.data()+size_t(id)*COLS;};
  // At the end of each real quote event, dispatch observed evidence only.
  // Virtual observations remain live after Actual settles. Their eventual
  // extrema and label eligibility are not read here.
  if(h06r4r_observe){
    constexpr int ages[]={1000,3000,5000,10000,15000,20000,25000};
    while(h06r4r_seen<dl41.actual.size()){
      const auto&a=dl41.actual[h06r4r_seen++];
      if(a.fill!=j)throw std::logic_error("4R missed native fill");
      if(h06r4t_fill){
        if(!h06r4t_fill(int(a.id),int(a.fill),int(a.side)))throw std::runtime_error("4T fill observer rejected event");
        wu34_call(1,j,{a.id,a.fill,a.side});++h06r4t_deliveries;
      }
      if(h06r4w_mature)h06r4w_pending.push_back(h06r4r_seen-1);
      if(h06r4u_observe)for(int side=0;side<2;side++){
        H06R4UActive u{int(a.id),int(a.fill),int(a.side),side};u.req.fill(-1);h06r4u_active.push_back(u);
      }
      if(h06r4b_observe)for(int side=0;side<2;side++){
        int f=int(a.fill),v=q[f].b-q[f].a-2;
        h06r4b_active.push_back({int(a.id),f,int(a.side),side,v,v,f});
      }
      if(h06r4n_observe)h06r4n_active.push_back({int(a.id),int(a.fill),int(a.side),0});
      h06r4r_active.push_back({int(a.id),int(a.fill),int(a.side),0});
    }
    for(auto it=h06r4r_active.begin();it!=h06r4r_active.end();){
      auto &a=*it;
      if(a.fill==j){++it;continue;}
      const int64_t age=now-q[a.fill].t;
      if(gap||age>30000||a.next_age==7){it=h06r4r_active.erase(it);continue;}
      unsigned mask=0;
      while(a.next_age<7&&age>=ages[a.next_age])mask|=1u<<a.next_age++;
      if(mask){
        const auto p=std::find_if(open.begin(),open.end(),[&](const Position&p){return p.i==a.id;});
        const bool actual_open=p!=open.end()&&p->phase!=3;
        if(!h06r4r_observe(a.id,a.fill,a.side,j,mask,int(actual_open)))throw std::runtime_error("4R read-only consumer rejected event");
        wu34_call(2,j,{a.id,a.fill,a.side,j,mask,int(actual_open)});++h06r4r_deliveries;
      }
      ++it;
    }
  }
  // 4N source-exact landmark notification. No future extrema or settled labels.
  if(h06r4n_observe){
    constexpr int ages[]={500,1000,2000,3000,5000,8000,12000,18000,24000,27000};
    for(auto it=h06r4n_active.begin();it!=h06r4n_active.end();){
      auto&a=*it;
      if(a.fill==j){++it;continue;}
      int64_t age=now-q[a.fill].t;
      if(gap||age>30000||a.next_age==10){it=h06r4n_active.erase(it);continue;}
      unsigned mask=0;
      while(a.next_age<10&&age>=ages[a.next_age]){if(age<=ages[a.next_age]+1000)mask|=1u<<a.next_age;++a.next_age;}
      if(mask){
        const auto p=std::find_if(open.begin(),open.end(),[&](const Position&p){return p.i==a.id;});
        bool actual_open=p!=open.end()&&p->phase!=3;
        if(!h06r4n_observe(a.id,a.fill,a.side,j,mask,int(actual_open)))throw std::runtime_error("4N observation rejected");
        wu34_call(3,j,{a.id,a.fill,a.side,j,mask,int(actual_open)});++h06r4n_deliveries;
      }
      ++it;
    }
  }
  // Natural adaptive grid and original 4B six-contract resolver.
  // Endpoint probes are separate terminal branches, never clock mutations.
  if(h06r4b_observe){
    for(auto it=h06r4b_active.begin();it!=h06r4b_active.end();){
      auto &a=*it;const int f=a.fill,side=a.side;
      if(j==f){++it;continue;}
      const int64_t age=now-q[f].t;
      if(gap||age>30000){it=h06r4b_active.erase(it);continue;}
      const int cost=std::max(10,q[f].a-q[f].b+2);
      const int v=side?q[f].b-q[j].a-2:q[j].b-q[f].a-2;
      // 4E same-latency paired immediate/future execution. A request is not a fill.
      if(h06r4e_observe)for(auto k=a.atlas.begin();k!=a.atlas.end();){
        if(k->immediate<0&&j>k->event&&now>=q[k->event].t+k->latency)k->immediate=j;
        if(k->trigger<0&&now>=k->target){if(age>29000){k=a.atlas.erase(k);continue;}k->trigger=j;}
        if(k->trigger>=0&&j>k->trigger&&now>=q[k->trigger].t+k->latency)k->later=j;
        if(k->immediate>=0&&k->later>=0){
          const int c0=side?q[f].b-q[k->immediate].a-2:q[k->immediate].b-q[f].a-2;
          const int c1=side?q[f].b-q[k->later].a-2:q[k->later].b-q[f].a-2;
          h06r4e_rows.push_back({a.id,side,k->event,k->age,k->horizon,k->latency,k->immediate,k->trigger,k->later,c0,c1});k=a.atlas.erase(k);continue;
        }++k;
      }
      // Original 4D horizon labels; ordered quote resolution and running minimum.
      if(h06r4d_enabled){
       size_t keep=0;
       for(size_t i=0;i<a.surface.size();++i){
        auto*k=&a.surface[i];
        k->minimum=std::min(k->minimum,v);k->maximum=std::max(k->maximum,v);
        if(k->trigger<0&&now>=k->target)k->trigger=j;
        if(k->trigger>=0&&j>k->trigger){
          if(!k->nominal){h06r4d_rows.push_back({a.id,side,k->event,k->horizon,0,k->trigger,j,v-k->base,k->minimum-k->base,k->maximum-k->base});k->nominal=true;}
          if(now>=q[k->trigger].t+1000){h06r4d_rows.push_back({a.id,side,k->event,k->horizon,1,k->trigger,j,v-k->base,k->minimum-k->base,k->maximum-k->base});continue;}
        }
        if(keep!=i)a.surface[keep]=*k;
        ++keep;
       }
       a.surface.resize(keep);
      }
      wu40_rows.clear();
      size_t wu40_keep=0;
      for(size_t wu40_i=0;wu40_i<a.contracts.size();++wu40_i){
        auto *k=&a.contracts[wu40_i];
        if(k->trigger>=0){
          if(wu40_batch)wu40_rows.push_back({a.id,f,side,k->event,k->action,k->trigger,j,k->type,v});
          else if(!h06r4b_resolved(a.id,f,side,k->event,k->action,k->trigger,j,k->type,v))throw std::runtime_error("4B contract settlement rejected");
          wu34_call(4,j,{a.id,f,side,k->event,k->action,k->trigger,j,k->type,v});++h06r4b_resolutions;continue;
        }
        int c=v>=k->up?1:v<=k->down?0:now>=k->until?2:3;
        if(c!=3){k->trigger=j;k->type=c;}
        if(wu40_keep!=wu40_i)a.contracts[wu40_keep]=*k;
        ++wu40_keep;
      }
      a.contracts.resize(wu40_keep);
      if(!wu40_rows.empty()){
        if(!wu40_batch(wu40_rows.front().data(),int(wu40_rows.size())))throw std::runtime_error("4B batch settlement rejected");
        ++wu40_calls;wu40_records+=wu40_rows.size();
      }
      // The protected virtual books also begin strict extrema at f+2.
      // Capture those endpoint candidates even if f+1 exceeded them.
      if(h06r4f_enabled){
        if(a.seq_path<0){a.seq_path=int(h06r4f_paths.size());a.seq_peak=f;h06r4f_paths.push_back({a.id,f,side,f});}
        auto &sp=h06r4f_paths[a.seq_path];sp.last=j;
        if(j>=f+2){sp.best=std::max(sp.best,v);sp.worst=std::min(sp.worst,v);}
        if(v>a.hi)a.seq_peak=j;
        constexpr int latencies[3]={0,250,1000};
        if(sp.terminal<0&&age>=28000&&age<=29000)sp.terminal=j;
        if(sp.terminal>=0&&j>sp.terminal)for(int l=0;l<3;l++)if(sp.terminal_fill[l]<0&&now>=q[sp.terminal].t+latencies[l])sp.terminal_fill[l]=j;
        for(auto k=a.seq_pending.begin();k!=a.seq_pending.end();){
          auto &r=h06r4f_rows[k->row];
          for(int l=0;l<3;l++)if(!(k->mask&(1u<<l))&&j>r.event&&now>=q[r.event].t+latencies[l]){r.cash[l]=v;r.settle[l]=j;k->mask|=1u<<l;}
          if(k->mask==7)k=a.seq_pending.erase(k);else ++k;
        }
      }
      const bool extreme=v>a.hi||v<a.lo||(j>=f+2&&(v>a.strict_hi||v<a.strict_lo));
      if(j>=f+2){a.strict_hi=std::max(a.strict_hi,v);a.strict_lo=std::min(a.strict_lo,v);}
      a.hi=std::max(a.hi,v);a.lo=std::min(a.lo,v);a.ever|=v>0;
      const int st=v>0?2:a.ever?1:0,band=int(std::floor(v/double(cost)));
      const bool natural=age>=250&&((now-q[a.lastj].t>=1500)||(now-q[a.lastj].t>=500&&(band!=a.lastband||st!=a.laststate)));
      const auto pos=std::find_if(open.begin(),open.end(),[&](const Position&p){return p.i==a.id;});
      const bool actual_open=pos!=open.end()&&pos->phase!=3;
      const bool actual_request=a.actual==side&&((pos!=open.end()&&pos->phase==3&&pos->order.ord==j)||row(a.id)[2]==j);
      if(h06r4f_enabled){
        while(a.seq_slot<28&&age>(a.seq_slot+1)*1000+500)++a.seq_slot;
        if(a.seq_slot<28&&age>=(a.seq_slot+1)*1000){
          H06R4FRow r{};r.id=a.id;r.fill=f;r.side=side;r.actual=a.actual;r.event=j;r.slot=a.seq_slot++;r.group=side*3+st;r.actual_open=int(actual_open);r.actual_request=int(actual_request);
          std::fill(r.cash,r.cash+3,-1000000000);std::fill(r.settle,r.settle+3,-1);
          h06r4f_original::features(q,j+1,f,j,side,a.hi,a.lo,a.seq_peak,a.ever,r.x);
          a.seq_pending.push_back({h06r4f_rows.size(),0});h06r4f_rows.push_back(r);
        }
      }
      // Original 4E common-clock observations: use only the current prefix.
      if(h06r4e_observe){
        constexpr int ages[6]={1000,3000,5000,10000,15000,20000},hs[4]={1000,3000,5000,8000},ls[2]={0,1000};
        while(a.atlas_age<6&&age>=ages[a.atlas_age]){
          int ai=a.atlas_age++;if(age>ages[ai]+500)continue;
          auto prior=[&](int64_t t){return std::max(f,int(std::lower_bound(q+f,q+j+1,t,[](const Q&v,int64_t x){return v.t<x;})-q)-1);};
          int j1=prior(now-1000),j3=prior(now-3000),sg=side?-1:1;
          int d1=sg*((q[j].a+q[j].b)-(q[j1].a+q[j1].b)),d3=sg*((q[j].a+q[j].b)-(q[j3].a+q[j3].b));
          int ren=(d1>0&&d3>0)?2:(d1<0&&d3<0)?0:1;
          int ad=a.lo<=-100,range=std::max(1,a.hi-a.lo);
          int fib=st==2?1000LL*(a.hi-v)>=382LL*range:1000LL*(v-a.lo)>=618LL*range;
          int sp=q[j].a-q[j].b>q[f].a-q[f].b;
          if(!h06r4e_observe(a.id,f,side,j,a.actual,int(actual_open||actual_request),ai,st,ad,ren,fib,sp,v,a.hi,a.lo))throw std::runtime_error("4E observed common clock rejected");
          wu34_call(5,j,{a.id,f,side,j,a.actual,int(actual_open||actual_request),ai,st,ad,ren,fib,sp,v,a.hi,a.lo});++h06r4e_events;
          for(int hz:hs)if(now+hz<=q[f].t+29000)for(int lat:ls)a.atlas.push_back({j,ai,hz,lat,-1,-1,-1,now+hz});
        }
      }
      // Retain every causal adaptive clock induced by a potential endpoint.
      // Subsequent observations on such a branch remain hypothetical, never orders.
      bool branch_event=false;
      for(auto &c:a.branches){
        bool ev=c.count<64&&age>=250&&((now-q[c.lastj].t>=1500)||(now-q[c.lastj].t>=500&&(band!=c.lastband||st!=c.laststate)));
        if(ev){branch_event=true;c.lastj=j;c.lastband=band;c.laststate=st;++c.count;}
      }
      if(a.count<64&&(extreme||actual_request)&&!natural)a.branches.push_back({j,band,st,a.count+1});
      std::sort(a.branches.begin(),a.branches.end(),[](auto &x,auto &y){return std::tie(x.lastj,x.lastband,x.laststate,x.count)<std::tie(y.lastj,y.lastband,y.laststate,y.count);});
      a.branches.erase(std::unique(a.branches.begin(),a.branches.end(),[](auto &x,auto &y){return std::tie(x.lastj,x.lastband,x.laststate,x.count)==std::tie(y.lastj,y.lastband,y.laststate,y.count);}),a.branches.end());
      if((a.count<64&&(natural||extreme||actual_request))||branch_event){
        const int flags=int(natural)|(int(extreme)<<1)|(int(actual_request)<<2)|(int(branch_event)<<3);
        if(!h06r4b_observe(a.id,f,side,j,a.actual,int(actual_open),flags,a.hi,a.lo))throw std::runtime_error("4B observed grid rejected");
        wu34_call(6,j,{a.id,f,side,j,a.actual,int(actual_open),flags,a.hi,a.lo});++h06r4b_events;
        if(h06r4d_enabled){
          constexpr int horizons[7]={0,250,1000,3000,5000,8000,12000};
          for(int b=0;b<7;b++){
            int64_t target=now+horizons[b];if(target>q[f].t+29000)continue;
            a.surface.push_back({j,v,v,v,b,b==0?j:-1,target,false});
          }
        }

        if(natural){a.lastj=j;a.lastband=band;a.laststate=st;++a.count;}
        // Original 4A immediate action; next executable quote, separate
        // from the six original 4B competing-event contracts.
        a.contracts.push_back({j,6,0,0,j,2,now});
        const int width=std::max(cost,a.hi-a.lo);
        for(int b=0;b<6;b++){
          int h=b%3;int64_t until=now+(h==0?1000:h==1?3000:5000);
          if(until>q[f].t+29000)continue;
          int up=v+cost,down=v-cost;
          if(b>=3){int z=std::max(cost,int(std::round(.382*width)));up=v>0?std::max(v+cost,a.hi+z):std::max(cost,v+z);down=v>0?std::max(0,v-z):std::min(v-cost,a.lo-z);}
          a.contracts.push_back({j,b,up,down,-1,3,until});
        }
      }
      ++it;
    }
  }
  // Deliver only evidence strictly earlier than the current quote.
  // Source 4W maturity uses fill time + 32000, never eventual settlement.
  if(h06r4w_mature){
    while(!h06r4w_pending.empty()){
      size_t i=h06r4w_pending.front();const auto&a=dl41.actual.at(i);
      if(now<=a.ms+32000)break;
      for(int b=0;b<3;b++)for(int s=0;s<2;s++){
        if(b==0&&s!=a.side)continue;
        auto e=hgtrain::get(dl41,loss_book,i,b,s,b==0?0:2,j);
        int request=b==0?int(row(a.id)[2]):int(e[10]);
        if(!h06r4w_mature(int(a.id),int(a.fill),b,s,j,request,e.data()))throw std::runtime_error("4W maturity rejected");
        wu34_call(7,j,{a.id,a.fill,b,s,j,request},nullptr,0,e.data(),e.size());++h06r4w_deliveries;
      }
      h06r4w_pending.pop_front();
    }
  }
  // 4U: first actual quote at/after 5 seconds, no later than 6.5 s.
  // Virtual paths are observed without knowing their eventual extrema.
  // Independently resolve every original candidate contract at its first
  // observed trigger or timer; no replan or actual order execution.
  if(h06r4u_observe){
    constexpr int horizon[]={2000,5000,8000,8000,5000,10000};
    for(auto it=h06r4u_active.begin();it!=h06r4u_active.end();){
      auto &a=*it;const int f=a.fill,side=a.side;int64_t age=now-q[f].t;
      if(j==f){++it;continue;}
      if(a.observed<0){
        if(gap||age>6500){it=h06r4u_active.erase(it);continue;}
        if(age<5000){++it;continue;}
        const auto p=std::find_if(open.begin(),open.end(),[&](const Position&p){return p.i==a.id;});
        bool actual_open=p!=open.end()&&p->phase!=3;
        if(!h06r4u_observe(a.id,f,side,j,a.actual_side,int(actual_open),a.bar.data()))throw std::runtime_error("4U observation rejected");
        wu34_call(8,j,{a.id,f,side,j,a.actual_side,int(actual_open)},a.bar.data(),a.bar.size());a.observed=j;a.req[0]=j-f;a.done[0]=true;++h06r4u_observations;++it;continue;
      }
      const int w=side?q[f].b-q[j].a-2:q[j].b-q[f].a-2;
      bool all=true;
      for(int action=1;action<13;action++){
        if(!a.done[action]){
          const int target=a.bar[action*2],floor=a.bar[action*2+1];
          const int64_t deadline=std::min(q[a.observed].t+horizon[(action-1)%6],q[f].t+28000);
          if(gap||age>30000){a.done[action]=true;}
          else if(w>=target||w<=floor||now>=deadline){a.req[action]=j-f;a.done[action]=true;}
        }
        all=all&&a.done[action];
      }
      if(all){if(!h06r4u_resolved(a.id,f,side,a.observed,j,a.req.data()))throw std::runtime_error("4U contract resolution rejected");wu34_call(9,j,{a.id,f,side,a.observed,j},a.req.data(),a.req.size());++h06r4u_resolutions;it=h06r4u_active.erase(it);}
      else ++it;
    }
  }
 }
 void finish(){if(finalized||failed||next!=n)throw std::invalid_argument("premature finish");Activation active(*this);auto*out=receipt.data();auto*diag=diagnostics.data();auto row=[&](int i){return out+int64_t(i)*COLS;};
  for(auto&p:open){row(p.i)[6]=p.gap;row(p.i)[2]=p.order.ord;row(p.i)[3]=p.order.t;diag[16]++;}std::copy(hold.stats,hold.stats+8,hold_stats);diag[17]=cursor;diag[18]=open.size();

 rt.finish_state();finalized=true;
 }
 void expose(State* s,int64_t* o,int64_t* d)const{*s=st;std::copy(receipt.begin(),receipt.end(),o);std::copy(diagnostics.begin(),diagnostics.end(),d);}
};
extern "C" void* hg_event_begin(const Q*q,int n,int real_n,const int*f,const int8_t*side,int N,const int*off7,const int*j7,const int8_t*ch7,const int*off9,const int*j9,const float*score9,const float*pred9,const uint8_t*mask9,int mode,int lat,int risk,State*state,int64_t*out,int64_t*diag,const int*offE,const int*jE,const int8_t*eventE,const float*forecastE,double prior_mean,double loss_weight,double buffer,int earlyMode,int guard,int start_j){std::lock_guard<std::mutex> lk(event_mutex);try{return new ReplayState(q,n,real_n,f,side,N,off7,j7,ch7,off9,j9,score9,pred9,mask9,mode,lat,risk,state,out,diag,offE,jE,eventE,forecastE,prior_mean,loss_weight,buffer,earlyMode,guard,start_j);}catch(const std::exception& e){fprintf(stderr,"begin: %s\n",e.what());return nullptr;}}
extern "C" void* hg_event_clone(void* p){std::lock_guard<std::mutex> lk(event_mutex);try{if(!p||static_cast<ReplayState*>(p)->finalized||static_cast<ReplayState*>(p)->failed||static_cast<ReplayState*>(p)->h06r4r_observe||static_cast<ReplayState*>(p)->native_forward_schedule)return nullptr;return new ReplayState(*static_cast<ReplayState*>(p));}catch(...){return nullptr;}}
extern "C" int hg_event_advance(void* p,int limit){std::lock_guard<std::mutex> lk(event_mutex);if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.trail.online||a.failed||a.finalized||limit<a.next||limit>a.n)return 0;try{a.advance(limit);return 1;}catch(const std::exception&e){a.failed=true;fprintf(stderr,"advance: %s\n",e.what());return 0;}}
extern "C" int hg_event_skip(void* p,int i){std::lock_guard<std::mutex> lk(event_mutex);if(!p)return 0;auto& a=*static_cast<ReplayState*>(p);if(a.finalized||a.skip_i>=0||i<a.cursor||i>=a.N||a.f[i]<a.next)return 0;a.skip_i=i;return 1;}
extern "C" int hg_event_finish(void* p){std::lock_guard<std::mutex> lk(event_mutex);try{if(!p)return 0;static_cast<ReplayState*>(p)->finish();return 1;}catch(const std::exception& e){fprintf(stderr,"finish: %s\n",e.what());return 0;}}
extern "C" int hg_event_read(void* p,State* s,int64_t* o,int64_t* d){std::lock_guard<std::mutex> lk(event_mutex);if(!p||!s||!o||!d)return 0;static_cast<ReplayState*>(p)->expose(s,o,d);return 1;}
extern "C" int hg_event_frontier(void* p){return p?static_cast<ReplayState*>(p)->next:-1;}
extern "C" int hg_event_episode_count(void* p){return p?static_cast<ReplayState*>(p)->episodes.size():-1;}
extern "C" int hg_r08_commit_count(void*p){return p?int(static_cast<ReplayState*>(p)->r08_commit_records.size()):-1;}
extern "C" int hg_r08_commit_copy(void*p,int n,void*out){if(!p||n<0||(!out&&n))return 0;auto&a=*static_cast<ReplayState*>(p);if(!a.finalized||size_t(n)!=a.r08_commit_records.size())return 0;if(n)std::memcpy(out,a.r08_commit_records.data(),size_t(n)*sizeof(std::array<int,2>));return 1;}
extern "C" int hg_event_episodes(void* p,void* dest,int n){if(!p||n<0||!dest)return 0;auto& a=*static_cast<ReplayState*>(p);if(size_t(n)!=a.episodes.size())return 0;std::copy(a.episodes.begin(),a.episodes.end(),static_cast<hgtrail::Episode*>(dest));return 1;}
extern "C" int hg_event_evidence(void* p,int64_t* dest,int n){if(!p||n<0||!dest)return 0;auto& a=*static_cast<ReplayState*>(p);if(size_t(n)*12!=a.evidence_out.size())return 0;std::copy(a.evidence_out.begin(),a.evidence_out.end(),dest);return 1;}
extern "C" void hg_event_free(void* p){std::lock_guard<std::mutex> lk(event_mutex);delete static_cast<ReplayState*>(p);}
extern "C" int64_t hg_event_stat(void*p,int type,int k){std::lock_guard<std::mutex> lk(event_mutex);if(!p)return -1;ReplayState::Activation active(*static_cast<ReplayState*>(p));switch(type){case 0:return hgtrail::hg_trail_stat(k);case 1:return holding_stat(k);case 2:return governor_stat(k);case 3:return watchdog_stat();case 4:return hg_rt_stat(k);case 5:return hgbranch::hg_branch_stat(k);default:return -1;}}

extern "C" int hg_event_online(void*p){std::lock_guard<std::mutex> lk(event_mutex);try{if(!p)return 0;static_cast<ReplayState*>(p)->enable_online();return 1;}catch(const std::exception&e){fprintf(stderr,"online: %s\n",e.what());return 0;}}
static void deliver(ReplayState&a,const ReplayState&o,int j){
 size_t lo=a.source_cursor,hi=lo;while(hi<o.episodes.size()&&o.episodes[hi].end==j)++hi;
 if(hi==lo)return;std::vector<hgtrail::Episode> v(o.episodes.begin()+lo,o.episodes.begin()+hi);
 std::sort(v.begin(),v.end(),[](const auto&a,const auto&b){return hgtrail::Learner::episode_key(a.i,a.group)<hgtrail::Learner::episode_key(b.i,b.group);});
 for(const auto&e:v)a.trail.ingest(e,j);a.source_cursor=hi;
}
extern "C" int hg_event_pair_advance(void* obs,void* act,int limit,int sparse){
 std::lock_guard<std::mutex> lk(event_mutex);if(!obs||!act||obs==act||(sparse!=0&&sparse!=1))return 0;
 auto&o=*static_cast<ReplayState*>(obs);auto&a=*static_cast<ReplayState*>(act);
 if(o.finalized||a.finalized||o.failed||a.failed||o.lane_mode!=1||a.lane_mode!=4||!a.trail.online||o.q!=a.q||o.f!=a.f||o.side!=a.side||o.n!=a.n||o.next!=a.next||a.source_cursor!=o.episodes.size()||limit<a.next||limit>a.n||o.skip_i!=a.skip_i||o.rebound_i!=a.rebound_i)return 0;
 try{
  if(!sparse){for(int j=a.next;j<limit;++j){o.advance(j+1);a.advance(j+1);deliver(a,o,j);}}
  else{o.advance(limit);while(a.source_cursor<o.episodes.size()){int j=o.episodes[a.source_cursor].end;if(j<a.next||j>=limit)throw std::runtime_error("bad observer frontier");a.advance(j+1);deliver(a,o,j);}a.advance(limit);}
  return 1;
 }catch(const std::exception&e){a.failed=o.failed=true;fprintf(stderr,"pair: %s\n",e.what());return 0;}
}
extern "C" int64_t hg_event_online_stat(void*p,int k){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);switch(k){case 0:return a.trail.ingested;case 1:return a.trail.published;case 2:return a.trail.incoming.size();case 3:return a.trail.observed.size();case 4:return a.trail.waiting.size();case 5:return a.source_cursor;default:return -1;}}
extern "C" int64_t hg_event_equity(void*p){try{if(!p)return INT64_MIN;return static_cast<ReplayState*>(p)->equity();}catch(...){return INT64_MIN;}}

extern "C" int hg_event_rebind_pair(void* obs,void* act,int i,const int8_t*ss,const int*o7,const int*jj7,const int8_t*c7,const int*o9,const int*jj9,const float*sc9,const float*pr9,const uint8_t*mk9,const int*oe,const int*je,const int8_t*ke,const float*fe,const int*ho,const int8_t*ha,const int8_t*ht,const float*hp,const float*ep){
 std::lock_guard<std::mutex> lk(event_mutex);if(!obs||!act||obs==act)return 0;auto&o=*static_cast<ReplayState*>(obs);auto&a=*static_cast<ReplayState*>(act);
 if(o.lane_mode!=1||a.lane_mode!=4||!a.trail.online||o.q!=a.q||o.f!=a.f||o.side!=a.side||o.next!=a.next||a.source_cursor!=o.episodes.size())return 0;
 if(!o.check_rebind(i,ss,o7,jj7,c7,o9,jj9,sc9,pr9,mk9,oe,je,ke,fe,ho,ha,ht,hp,ep)||!a.check_rebind(i,ss,o7,jj7,c7,o9,jj9,sc9,pr9,mk9,oe,je,ke,fe,ho,ha,ht,hp,ep))return 0;
 o.apply_rebind(i,ss,o7,jj7,c7,o9,jj9,sc9,pr9,mk9,oe,je,ke,fe,ho,ha,ht,hp,ep);a.apply_rebind(i,ss,o7,jj7,c7,o9,jj9,sc9,pr9,mk9,oe,je,ke,fe,ho,ha,ht,hp,ep);return 1;
}

extern "C" int cap31_init(void* ptr,int mode,int conditional,const float*scores,const int8_t*old,const int8_t*oracle,const double*th){
 std::lock_guard<std::mutex> lk(event_mutex);if(!ptr||mode<0||mode>2||!scores||!old||!th||(conditional&&!oracle))return 0;
 auto&a=*static_cast<ReplayState*>(ptr);if(a.next!=a.start_j||a.N%2||a.finalized)return 0;
 a.cap31_mode=mode;a.cap31_cond=conditional;a.cap31_scores=scores;a.cap31_old=old;a.cap31_oracle=oracle;a.cap31_th[0]=th[0];a.cap31_th[1]=th[1];a.cap31_chosen.assign(a.N/2,-1);a.cap31_trace.assign(12LL*(a.N/2),0);return 1;}
extern "C" int cap31_arm(void* ptr,int idx,int action){
 std::lock_guard<std::mutex> lk(event_mutex);if(!ptr||action<-1||action>1)return 0;auto&a=*static_cast<ReplayState*>(ptr);
 if(a.finalized||a.failed||a.cap31_cond||a.cap31_override_i>=0||idx<0||idx>=a.N/2||a.cursor!=2*idx||a.next!=a.f[2*idx])return 0;
 a.cap31_override_i=idx;a.cap31_override_action=action;return 1;}
extern "C" int cap31_trace_read(void* ptr,int64_t*out,int n){if(!ptr||!out)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(n!=a.N/2)return 0;std::copy(a.cap31_trace.begin(),a.cap31_trace.end(),out);return 1;}
// Probe pre-fill state, no unreceived price or outcome is read.
extern "C" int cap31_probe(void* ptr,int idx,int64_t*out){if(!ptr||!out)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(idx<0||idx>=a.N/2||a.cursor!=2*idx||a.next!=a.f[2*idx]||a.next<1)return 0;
 auto*q=a.q;int j=a.next-1;const int64_t dt=q[j].t;auto tier=hg::governor::tier(int64_t(std::llround(a.st.bal)));int free=std::max(0,tier.slots-int(a.open.size()));if(!free)return 0;ReplayState::Activation act(a);auto*sw=session_at(dt);if(!sw||dt>=sw->entry_end)return 0;int64_t remain=INT64_MAX;int pend=0;double eq=a.st.bal,margin=0;for(auto&p:a.open){eq+=p.units*cash(q,p.f,j,p.s);margin+=p.margin;pend+=p.phase==3;remain=std::min(remain,std::max<int64_t>(0,(p.phase==3?p.order.t:std::min(p.due,p.session_flatten))-dt));}if(eq-margin<std::max(q[j].a,q[j].b)*tier.units/leverage+(q[j].a-q[j].b+2)*tier.units)return 0;
 int ef=a.cap31_mode==2?std::max(1,std::min(3,(3*free+tier.slots-1)/tier.slots)):std::min(3,free);int state=ef==3?6:(ef-1)*3+(remain<5000?0:remain<15000?1:2);out[0]=j;out[1]=tier.slots;out[2]=a.open.size();out[3]=pend;out[4]=state;out[5]=std::llround(a.st.bal);out[6]=std::llround(eq);out[7]=std::llround(margin);out[8]=tier.units;out[9]=remain;return 1;}

extern "C" int dl41_enable(void*ptr){if(!ptr)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(a.next!=a.start_j||a.dl41.enabled)return 0;a.dl41.init(a.N);a.loss_book.init(a.N);a.loss_views.assign(size_t(a.N/2)*hg41::View{}.size(),0);a.dl41_views.assign(size_t(a.N/2)*hg41::View{}.size(),0);a.dl41_authority.assign(3LL*(a.N/2),-1);return 1;}
extern "C" int dl41_mode(void*ptr,int mode){if(!ptr||mode!=0)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(a.next!=a.start_j||!a.dl41.enabled)return 0;a.dl41_mode=mode;return 1;}
extern "C" int dl41_authority(void*ptr,int64_t*out,int n){if(!ptr||!out)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(size_t(n)!=a.dl41_authority.size())return 0;std::copy(a.dl41_authority.begin(),a.dl41_authority.end(),out);return 1;}
extern "C" int dl41_count(void*ptr){return ptr?static_cast<ReplayState*>(ptr)->dl41.size():-1;}
extern "C" int dl41_read(void*ptr,int64_t*out,int n){if(!ptr||!out)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(size_t(n)!=a.dl41.size()||a.dl41.live_first()!=0)return 0;for(size_t i=0;i<a.dl41.size();++i){auto r=a.dl41.row_at(i);std::copy(r.begin(),r.end(),out);out+=r.size();}return 1;}
extern "C" int dl41_views(void*ptr,int64_t*out,int n){if(!ptr||!out)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(size_t(n)!=a.dl41_views.size())return 0;std::copy(a.dl41_views.begin(),a.dl41_views.end(),out);return 1;}
extern "C" int64_t dl41_stat(void*ptr,int k){if(!ptr)return -1;auto&a=static_cast<ReplayState*>(ptr)->dl41;return k==0?a.quote_count:k==1?a.max_pending:a.pending.size();}

extern "C" int hg42_enable(void*ptr){if(!ptr)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(a.next!=a.start_j||!a.dl41.enabled||a.sense42.enabled||a.N%2)return 0;a.sense42.warm(a.q,a.start_j);a.sense42_features.assign(180LL*(a.N/2),0);a.sense42_clocks.assign(80LL*(a.N/2),0);return 1;}
extern "C" int hg42_read(void*ptr,float*f,int64_t*c,int n){if(!ptr||!f||!c)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(!a.sense42.enabled||n!=a.N/2)return 0;std::copy(a.sense42_features.begin(),a.sense42_features.end(),f);std::copy(a.sense42_clocks.begin(),a.sense42_clocks.end(),c);return 1;}

extern "C" int sp43_init(void*p,int m,const float*a,const int8_t*st,const int8_t*g,const int8_t*l){if(!p||m<0||m>16||!a||!st||!g||!l)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.sense42.enabled||r.sp43.advice)return 0;r.sp43.init(r.N/2,m,a,st,g,l);r.top43.assign(84LL*(r.N/2),0);return 1;}
extern "C" int sp43_read(void*p,double*t,float*g,int n){if(!p||!t||!g)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=r.N/2||!r.sp43.advice)return 0;std::copy(r.sp43.trace.begin(),r.sp43.trace.end(),t);std::copy(r.top43.begin(),r.top43.end(),g);return 1;}

extern "C" int sp46_read_early(void*p,int64_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.dl41.perfect.size())||r.dl41.live_first()!=0)return 0;for(int i=0;i<n;i++){const auto&v=r.dl41.perfect[i];auto*z=out+8LL*i;z[0]=v.early_mature;z[1]=v.early_covered;z[2]=v.early_peak[0];z[3]=v.early_peak[1];z[4]=v.early_exit[0];z[5]=v.early_exit[1];z[6]=v.first_positive[0];z[7]=v.first_positive[1];}return 1;}

extern "C" int sp49_read_persistence(void*p,int32_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.dl41.perfect.size())||r.dl41.live_first()!=0)return 0;for(int i=0;i<n;i++){const auto&v=r.dl41.perfect[i];for(int h=0;h<2;h++)for(int sd=0;sd<2;sd++){auto z=v.persistence[h][sd].receipt();std::copy(z.begin(),z.end(),out+32LL*i+16*h+8*sd);}}return 1;}

extern "C" int sp49_read_executable(void*p,int64_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.dl41.perfect.size())||r.dl41.live_first()!=0)return 0;for(int i=0;i<n;i++)for(int h=0;h<2;h++)for(int sd=0;sd<2;sd++){const auto&e=r.dl41.perfect[i].executable[h][sd];auto*z=out+40LL*i+20*h+10*sd;z[0]=e.request;z[1]=e.request_ms;for(int l=0;l<4;l++){z[2+l]=e.settle[l];z[6+l]=e.cash[l];}}return 1;}

// Third ledger native readouts. No write or switch of original selected direction.
extern "C" int ml_count(void*p){return p?static_cast<ReplayState*>(p)->loss_book.size():-1;}
extern "C" int ml_read(void*p,int64_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.loss_book.size())||r.loss_book.live_first()!=0)return 0;for(int i=0;i<n;i++){auto v=r.loss_book.signed_row(i);std::copy(v.begin(),v.end(),out+23LL*i);}return 1;}
// R99 chronological receiver: consume only new rows with a strictly received
// 32-second maturity witness. The original full read APIs remain unchanged.
extern "C" int r99_read_matured(void*p,int first,int d,int64_t*dual,int64_t*loss,int capacity){
 if(!p||!dual||!loss||first<0||capacity<=0||d<0)return -1;
 auto&r=*static_cast<ReplayState*>(p);
 if(d>=r.n||d>r.dl41.last||d>r.loss_book.last||r.dl41.size()!=r.loss_book.size()||size_t(first)>r.dl41.size())return -1;
 if(d==0)return 0;
 const int64_t now=r.q[d].t;
 const auto* prior=std::lower_bound(r.q,r.q+d,now,[](const auto&q,int64_t t){return q.t<t;});
 if(prior==r.q)return 0;
 const int64_t cutoff=(prior-1)->t;
 int out=0;
 for(size_t i=std::max(size_t(first),r.dl41.live_first());i<r.dl41.size()&&out<capacity;++i){
  const auto&a=r.dl41.actual[i];
  if(a.fill>=d||cutoff<=a.ms+32000)break;
  auto x=r.dl41.row_at(i);auto y=r.loss_book.signed_row(i);
  std::copy(x.begin(),x.end(),dual+23LL*out);std::copy(y.begin(),y.end(),loss+23LL*out);++out;
 }
 return out;
}
extern "C" int ml_views(void*p,int64_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.loss_views.size()))return 0;std::copy(r.loss_views.begin(),r.loss_views.end(),out);return 1;}
extern "C" int ml_early(void*p,int64_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.loss_book.size())||r.loss_book.live_first()!=0)return 0;for(int i=0;i<n;i++){const auto&v=r.loss_book.virtual_at(i);auto*z=out+8LL*i;z[0]=v.early_mature;z[1]=v.early_covered;z[2]=v.early_exit[0]>=0?-v.early_peak[0]:hg41::none;z[3]=v.early_exit[1]>=0?-v.early_peak[1]:hg41::none;z[4]=v.early_exit[0];z[5]=v.early_exit[1];z[6]=v.first_positive[0];z[7]=v.first_positive[1];}return 1;}
extern "C" int ml_persistence(void*p,int32_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.loss_book.size())||r.loss_book.live_first()!=0)return 0;for(int i=0;i<n;i++){const auto&v=r.loss_book.virtual_at(i);for(int h=0;h<2;h++)for(int sd=0;sd<2;sd++){auto z=v.persistence[h][sd].receipt();std::copy(z.begin(),z.end(),out+32LL*i+16*h+8*sd);}}return 1;}
extern "C" int ml_executable(void*p,int64_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.loss_book.size())||r.loss_book.live_first()!=0)return 0;for(int i=0;i<n;i++)for(int h=0;h<2;h++)for(int sd=0;sd<2;sd++){const auto&e=r.loss_book.virtual_at(i).executable[h][sd];auto*z=out+40LL*i+20*h+10*sd;z[0]=e.request;z[1]=e.request_ms;for(int l=0;l<4;l++){z[2+l]=e.settle[l];z[6+l]=-e.cash[l];}}return 1;}
extern "C" int ml_specialist_init(void*p,int m,const float*a,const int8_t*st,const int8_t*g,const int8_t*l){if(!p||m<0||m>16||!a||!st||!g||!l)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.sense42.enabled||!r.loss_book.enabled||r.loss_specialist.advice)return 0;r.loss_specialist.init(r.N/2,m,a,st,g,l);return 1;}
extern "C" int hg3_entry_peer_enable(void*p){
 if(!p)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||!r.reciprocal.enabled()||r.entry_peers)return 0;
 if(r.sp43.advice)r.dual_on_loss.init(r.N/2,r.sp43.mode,r.sp43.advice,r.sp43.original_state,r.sp43.group,r.sp43.legacy);
 r.entry_peers=true;return 1;
}
extern "C" int ml_specialist_init_masked(void*p,int m,const float*a,const int8_t*st,const int8_t*g,const int8_t*l,const uint8_t*valid,const int64_t*fit){
 if(!p||!a||!st||!g||!l||!valid||!fit||m<0||m>16)return 0;
 auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.sense42.enabled||!r.loss_book.enabled||!r.reciprocal.enabled()||!r.entry_peers||r.loss_specialist.advice)return 0;
 for(int k=0;k<r.N/2;++k){if(valid[k]>1)return 0;if(!valid[k])continue;
  if(fit[k]<0||st[k]<-1||st[k]>6||g[k]<-1||g[k]>3||l[2*k]<0||l[2*k]>1||l[2*k+1]<0||l[2*k+1]>1)return 0;
  for(int j=0;j<7;++j)for(int e=0;e<5;++e)if(!std::isfinite(a[(7LL*k+j)*9+e]))return 0;
 }
 r.loss_specialist.init(r.N/2,m,a,st,g,l);r.loss_on_dual.init(r.N/2,m,a,st,g,l);
 r.loss_available=valid;r.loss_fit_end=fit;r.loss_masked=true;return 1;
}
extern "C" int hg3_entry_read(void*p,int k,int recipient,int side,int source,int64_t cutoff,int64_t*meta,float*a,double*t){
 if(!p||!meta||!a||!t)return 0;auto&r=*static_cast<ReplayState*>(p);
 const auto*e=r.reciprocal.entry(k,recipient,side,source,cutoff);if(!e)return 0;
 const int64_t v[]={e->ordinal,e->time,e->fit_end,e->state,e->input,e->output,e->group};
 std::copy_n(v,7,meta);std::copy(e->advice.begin(),e->advice.end(),a);std::copy(e->trace.begin(),e->trace.end(),t);return 1;
}
// Explicit research forward scheduler: original native generator supplies new identities.
extern "C" int hg3_native_forward_enable(void*p){
 if(!p)return 0;try{auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||r.start_j!=1||r.native_forward_schedule||r.cap31_cond||r.cap31_mode||!r.cap31_old||!r.reciprocal.enabled()||!r.reciprocal.aovl().native_offer_enabled()||r.N<2||r.N%2)return 0;
 for(int i=0;i<r.N;i+=2)if(r.f[i]!=r.n||r.f[i+1]!=r.n||r.side[i]!=0||r.side[i+1]!=1)return 0;
 r.reciprocal.aovl().enable_native_forward_state();r.native_dynamic_fills.assign(r.N,r.n);r.f=r.native_dynamic_fills.data();r.native_forward_schedule=true;return 1;
 }catch(const std::exception&e){fprintf(stderr,"native forward enable: %s\n",e.what());return 0;}}
// Deployment source selection is per engine, immutable after received execution begins.
extern "C" int hg3_native_source_catalog_bind(void*p,int count,const int64_t*available,const int32_t*ids){
 std::lock_guard<std::mutex> lk(event_mutex);
 if(!p||!available||!ids||count<1||count>9)return 0;
 auto&r=*static_cast<ReplayState*>(p);
 if(!r.native_forward_schedule||r.next!=r.start_j||r.failed||r.finalized||!r.source_catalog.empty())return 0;
 try{
  hgsource::Catalog c; c.reserve(count);
  for(int i=0;i<count;i++){
   if(ids[i]<1||ids[i]>9||(i&&(available[i]<=available[i-1]||ids[i]<=ids[i-1])))return 0;
   c.push_back({available[i],ids[i]});
  }
  if(c.front().available_ms>r.q[0].t)return 0;
  r.source_catalog=std::move(c);return 1;
 }catch(...){return 0;}
}
extern "C" int hg3_native_source_catalog_select(void*p,int64_t ms){
 if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);if(r.source_catalog.empty())return -1;
 try{return hgsource::select(r.source_catalog,ms);}catch(...){return -1;}
}
// Grow the original live book/specialist/source containers without resetting their state.
// Quote buffer is caller-owned and must contain the complete received prefix unchanged.
// Forward entry mode has no historical exit menus or preloaded experimental origins.
extern "C" int hg3_native_forward_grow(void*p,const Q*quotes,int quote_capacity,int offer_capacity,
 const float*advice,const int8_t*states,const int8_t*groups,const int8_t*legacy,
 const float*loss_advice,const int8_t*loss_states,const int8_t*loss_groups,const int8_t*loss_legacy,const uint8_t*loss_valid,const int64_t*loss_fit){
 std::lock_guard<std::mutex> lk(event_mutex);if(!p||!quotes||offer_capacity<1||offer_capacity>INT_MAX/2)return 0;
 auto&r=*static_cast<ReplayState*>(p);const int Nnew=offer_capacity*2;
 if(!r.native_forward_schedule||r.failed||r.finalized||quote_capacity<r.n||Nnew<r.N||r.joint_entry_live||(r.advanced.enabled()&&!r.advanced.forward_grow_supported())||r.range05.enabled()||r.range05full.enabled()||r.e07policy.enabled()||r.rt.p)return 0;
 if(r.off7[r.N]||r.off9[r.N]||r.offE[r.N]||r.cap31_cond||r.cap31_mode)return 0;
 if(quotes!=r.q&&std::memcmp(quotes,r.q,size_t(r.next)*sizeof(Q)))return 0;
 if(r.sp43.advice&&(!advice||!states||!groups||!legacy))return 0;
 if(r.loss_specialist.advice&&(!loss_advice||!loss_states||!loss_groups||!loss_legacy||(r.loss_masked&&(!loss_valid||!loss_fit))))return 0;
 try{
  const int oldN=r.N;const size_t k=offer_capacity;
  auto grow_sp=[&](hg43::Specialist&s,const float*a,const int8_t*st,const int8_t*g,const int8_t*l){if(!s.advice)return;s.records.resize(k);s.trace.resize(k*12);s.advice=a;s.original_state=st;s.group=g;s.legacy=l;};
  if(Nnew>oldN){
   r.receipt.resize(size_t(Nnew)*COLS);for(int i=oldN;i<Nnew;++i)std::fill_n(r.receipt.data()+size_t(i)*COLS+1,4,-1);
   r.dl41.by_id.resize(Nnew,-1);r.loss_book.grow_forward(Nnew);r.dl41_views.resize(k*hg41::View{}.size());r.loss_views.resize(k*hg41::View{}.size());r.dl41_authority.resize(k*3,-1);
   r.sense42_features.resize(k*180);r.sense42_clocks.resize(k*80);if(r.sp43.advice)r.top43.resize(k*84);
   r.reciprocal.grow_forward(k);if(r.routes.enabled())r.routes.grow_forward(k);if(r.advanced.enabled())r.advanced.grow_forward(k);
   if(r.e07.enabled())r.e07.grow_forward(Nnew);
   
   r.cap31_chosen.resize(k,-1);r.cap31_trace.resize(k*12);if(r.joint_entry_consumer)r.joint_entry_journal.resize(k,{-1,-1,-1,-1,-1,-1,-1,-1});
   r.native_dynamic_fills.resize(Nnew,quote_capacity);r.native_dynamic_sides.resize(Nnew);for(int i=0;i<Nnew;i++)r.native_dynamic_sides[i]=i%2;r.native_empty_offsets.resize(size_t(Nnew)+1,0);
   r.side=r.native_dynamic_sides.data();r.off7=r.off9=r.offE=r.native_empty_offsets.data();r.N=Nnew;
  }
  grow_sp(r.sp43,advice,states,groups,legacy);grow_sp(r.dual_on_loss,advice,states,groups,legacy);
  grow_sp(r.loss_specialist,loss_advice,loss_states,loss_groups,loss_legacy);grow_sp(r.loss_on_dual,loss_advice,loss_states,loss_groups,loss_legacy);
  if(r.loss_masked){r.loss_available=loss_valid;r.loss_fit_end=loss_fit;}
  std::fill(r.native_dynamic_fills.begin()+r.cursor,r.native_dynamic_fills.end(),quote_capacity);r.f=r.native_dynamic_fills.data();r.q=quotes;r.trail.quotes=quotes;r.n=r.real_n=quote_capacity;return 1;
 }catch(const std::exception&e){r.failed=true;fprintf(stderr,"forward growth: %s\n",e.what());return 0;}
}
extern "C" int hg3_native_forward_seal(void*p){std::lock_guard<std::mutex> lk(event_mutex);if(!p)return 0;auto&r=*static_cast<ReplayState*>(p);if(!r.native_forward_schedule||r.failed||r.finalized||r.next<2)return 0;r.n=r.real_n=r.next;std::fill(r.native_dynamic_fills.begin()+r.cursor,r.native_dynamic_fills.end(),r.n);return 1;}
extern "C" int hg3_native_forward_count(void*p){if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);return r.native_forward_schedule?r.cursor/2:-1;}
extern "C" int hg3_native_forward_fill(void*p,int k){if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);return r.native_forward_schedule&&k>=0&&k<r.N/2&&r.f[2*k]<r.n?r.f[2*k]:-1;}
extern "C" int hg3_joint_entry_bind(void*p,ReplayState::JointEntryConsumer cb,int authority){
 if(!p||!cb||authority<0||authority>2)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||!r.reciprocal.enabled()||!r.entry_peers||r.joint_entry_consumer)return 0;
 // Mode 2 is isolated historical research, never the ordinary driver.
 if(authority==2){
  if(r.cap31_cond||!r.cap31_old||!r.reciprocal.aovl().native_offer_enabled()||r.N%2)return 0;
  if(!r.native_forward_schedule)for(int i=0;i<r.N;i+=2)if(r.f[i]<r.start_j||r.f[i]>=r.n||r.f[i]!=r.f[i+1]||r.side[i]!=0||r.side[i+1]!=1||(i&&r.f[i]<=r.f[i-2]))return 0;
 }
 r.joint_full_offer_research=authority==2;
 r.joint_entry_consumer=cb;r.joint_entry_authority=authority!=0;r.joint_entry_journal.assign(r.N/2,{-1,-1,-1,-1,-1,-1,-1,-1});return 1;
}
extern "C" int hg3_joint_entry_coverage(void*p,int64_t*out,int n){
 if(!p||!out||n!=5)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(!r.joint_entry_consumer||!r.reciprocal.aovl().native_offer_enabled())return 0;
 std::copy(r.joint_offer_coverage.begin(),r.joint_offer_coverage.end(),out);return 1;
}
extern "C" int hg3_joint_entry_gap_count(void*p){return p?int(static_cast<ReplayState*>(p)->joint_offer_gaps.size()):-1;}
extern "C" int hg3_joint_entry_gap_read(void*p,int64_t*out,int n){
 if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.joint_offer_gaps.size()))return 0;
 for(int i=0;i<n;++i)std::copy(r.joint_offer_gaps[i].begin(),r.joint_offer_gaps[i].end(),out+2LL*i);return 1;
}
extern "C" int hg3_joint_entry_context(void*p,int k,int64_t d,float*geo,int64_t*clock){
 if(!p||!geo||!clock)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(!r.joint_entry_live||r.joint_entry_k!=k||r.joint_entry_d!=d)return 0;
 const auto&c=r.reciprocal.entry_context(k,d);std::copy(c.context.g.begin(),c.context.g.end(),geo);std::copy(c.clocks.begin(),c.clocks.end(),clock);return 1;
}
extern "C" int hg3_joint_entry_read(void*p,int64_t*out,int n){
 if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(!r.joint_entry_consumer||n!=int(r.joint_entry_journal.size()))return 0;
 for(int k=0;k<n;k++)std::copy(r.joint_entry_journal[k].begin(),r.joint_entry_journal[k].end(),out+8LL*k);return 1;
}
extern "C" int ml_specialist_read(void*p,double*t,int n){if(!p||!t)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=r.N/2||!r.loss_specialist.advice)return 0;std::copy(r.loss_specialist.trace.begin(),r.loss_specialist.trace.end(),t);return 1;}

// Native per-recipient learned peer state. No selected-side rewrite, no new
// R99/R61 fit or authority. The new learning component is part of ReplayState.
extern "C" int hg3_enable(void*p){
 if(!p)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||!r.dl41.enabled||!r.loss_book.enabled||!r.sense42.enabled||r.reciprocal.enabled())return 0;
 r.reciprocal.init(r.N/2);return 1;
}
extern "C" int64_t hg3_decisions(void*p){return p?static_cast<ReplayState*>(p)->reciprocal.decisions():-1;}
extern "C" int hg3_read_pair(void*p,int edge,int ts,int rs,int th,int rh,double*out,int n){
 if(!p||!out||edge<0||edge>=6||ts<0||ts>1||rs<0||rs>1||th<0||th>2||rh<0||rh>2||n!=55)return 0;
 auto&f=static_cast<ReplayState*>(p)->reciprocal;if(!f.enabled())return 0;
 const auto&m=f.pathway(edge).at(ts,rs,th,rh);int i=0;
 for(double v:{m.weight,m.teacher_sum,m.receiver_sum,m.teacher_sq,m.receiver_sq,m.cross,
 m.teacher_total,m.receiver_total,double(m.count),double(m.latest)})out[i++]=v;
 for(double v:m.signs)out[i++]=v;for(double v:m.unique)out[i++]=v;
 for(double v:m.latency_weight)out[i++]=v;for(double v:m.latency_teacher)out[i++]=v;
 for(double v:m.latency_receiver)out[i++]=v;for(double v:m.latency_cross)out[i++]=v;
 for(double v:m.persistence_teacher)out[i++]=v;for(double v:m.persistence_receiver)out[i++]=v;
 return i==n;
}
extern "C" int hg3_read_calibration(void*p,int edge,int origin,int ts,int rs,int th,int rh,double*out,int n){
 if(!p||!out||edge<0||edge>=6||origin<0||origin>=3||ts<0||ts>1||rs<0||rs>1||th<0||th>2||rh<0||rh>2||n!=9)return 0;
 auto&f=static_cast<ReplayState*>(p)->reciprocal;if(!f.enabled())return 0;
 const auto&m=f.pathway(edge).transfer(origin,ts,rs,th,rh);
 const double a[]={m.weight,m.sum_forecast,m.sum_outcome,m.forecast_sq,m.outcome_sq,m.cross,m.squared_error,double(m.count),double(m.latest)};
 std::copy(a,a+9,out);return 1;
}
extern "C" int hg3_read_publication(void*p,int recipient,int origin,int side,int horizon,double*out,int n){
 if(!p||!out||recipient<0||recipient>=3||origin<0||origin>=3||side<0||side>1||horizon<0||horizon>2||n!=4)return 0;
 auto&f=static_cast<ReplayState*>(p)->reciprocal;if(!f.enabled())return 0;
 const auto&a=f.learner(recipient).published[origin][side][horizon];
 out[0]=a.w;out[1]=a.sum;out[2]=a.square;out[3]=a.latest;return 1;
}
extern "C" int hg3_read_windows(void*p,int edge,int64_t*out,int n){
 if(!p||!out||edge<0||edge>=6||n!=68)return 0;
 auto&f=static_cast<ReplayState*>(p)->reciprocal;if(!f.enabled())return 0;
 int i=0;for(const auto&w:f.pathway(edge).window_count)for(auto v:w)out[i++]=v;return i==n;
}

// Bind the source-exact, causal route publications at the same account frontier.
// The original score, capacity, specialist, protection and lifecycle authority is unchanged.
extern "C" int hg3_routes_enable(void*p,const hgroute3::Frame*frames,int n){
 if(!p||!frames||n<=0)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||!r.reciprocal.enabled()||r.routes.enabled()||n!=r.N/2)return 0;
 for(int k=0;k<n;k++)if(frames[k].fill!=r.f[2*k])return 0;
 r.route_frames=frames;r.routes.init(n);return 1;
}
extern "C" int hg3_routes_bind(void*p,hgroute3::SourceCallback provider){
 if(!p||!provider)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||!r.reciprocal.enabled()||r.routes.enabled())return 0;
 r.route_source=provider;r.routes.init(r.N/2);return 1;
}
extern "C" int hg3_routes_publication(void*p,int k,hgroute3::Frame*out){if(!p||!out)return 0;try{auto&r=static_cast<ReplayState*>(p)->routes;if(!r.enabled())return 0;*out=r.publication(k);return 1;}catch(...){return 0;}}
extern "C" int64_t hg3_routes_decisions(void*p){return p?static_cast<ReplayState*>(p)->routes.decisions():-1;}
extern "C" int hg3_routes_read(void*p,int edge,int ts,int rs,int h,int field,double*out,int n){
 if(!p||!out||n!=8||edge<0||edge>=6||ts<0||ts>=2||rs<0||rs>=2||h<0||h>=3||field<0||field>=hgroute3::F)return 0;
 auto&r=static_cast<ReplayState*>(p)->routes;if(!r.enabled())return 0;const auto&m=r.moment(edge,ts,rs,h,field);
 const double a[]={m.w,m.x,m.y,m.xx,m.yy,m.xy,double(m.n),double(m.latest)};std::copy(a,a+8,out);return 1;
}
extern "C" int hg3_routes_counts(void*p,int64_t*out,int n){if(!p||!out||n!=9)return 0;auto&r=static_cast<ReplayState*>(p)->routes;if(!r.enabled())return 0;std::copy(r.counts().begin(),r.counts().end(),out);std::copy(r.published().begin(),r.published().end(),out+6);return 1;}

extern "C" int hg3_advanced_enable(void*p,const char*root){if(!p||!root)return 0;try{auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.reciprocal.enabled()||!r.routes.enabled()||r.advanced.enabled())return 0;r.advanced.init(r.N/2,root);for(int j=0;j<r.start_j;j++)r.advanced.receive(j,r.q[j].t,r.q[j].b,r.q[j].a);return 1;}catch(const std::exception&e){fprintf(stderr,"advanced enable: %s\n",e.what());return 0;}}
extern "C" int hg3_advanced_read(void*p,int k,hgadvanced::Frame*out){if(!p||!out)return 0;try{*out=static_cast<ReplayState*>(p)->advanced.at(k);return 1;}catch(...){return 0;}}
extern "C" int hg3_advanced_evidence(void*p,int k,int b,int s,int h,hgadvanced::Target*out){if(!p||!out)return 0;try{*out=static_cast<ReplayState*>(p)->advanced.target(k,b,s,h);return 1;}catch(...){return 0;}}

extern "C" int hg3_family_enable(void*p,const char*path){if(!p||!path)return 0;try{auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.advanced.enabled())return 0;r.advanced.attach_families_warmed(path);return 1;}catch(const std::exception&e){fprintf(stderr,"family enable: %s\n",e.what());return 0;}}
extern "C" int hg3_family_count(void*p){if(!p)return 0;return static_cast<ReplayState*>(p)->advanced.family_count();}
extern "C" int hg3_family_width(void*p,int f){if(!p||f<0)return 0;try{return static_cast<ReplayState*>(p)->advanced.family_width(f);}catch(...){return 0;}}
extern "C" int64_t hg3_family_ordinal(void*p,int k,int f){if(!p||k<0||f<0)return -1;try{return static_cast<ReplayState*>(p)->advanced.family_ordinal(k,f);}catch(...){return -1;}}
extern "C" int hg3_family_read(void*p,int k,int f,float*out,int n){if(!p||!out||k<0||f<0||n<0)return 0;try{return static_cast<ReplayState*>(p)->advanced.family_read(k,f,out,n);}catch(...){return 0;}}
extern "C" int hg3_family_pair(void*p,int k,int f,int edge,int ts,int rs,int th,int rh,float*out,int n,hgadvanced::Target*t,hgadvanced::Target*r){if(!p||k<0||f<0||n<0)return 0;try{return static_cast<ReplayState*>(p)->advanced.family_pair(k,f,edge,ts,rs,th,rh,out,n,t,r);}catch(...){return 0;}}

extern "C" int hg3_full_training_evidence(void*p,int trade,int b,int s,int h,int64_t cutoff,int64_t*out,int n){if(!p||!out||trade<0||n!=36)return 0;try{auto&r=*static_cast<ReplayState*>(p);auto z=r.advanced.full_evidence(r.dl41,r.loss_book,trade,b,s,h,cutoff);std::copy(z.begin(),z.end(),out);return 1;}catch(...){return 0;}}
extern "C" int hg3_full_training_pair(void*p,int trade,int f,int edge,int ts,int rs,int th,int rh,int64_t cutoff,float*out,int n,hgtrain::Evidence*t,hgtrain::Evidence*r,hgtrain::PairClock*c){if(!p||!out||trade<0||f<0||n<0)return 0;try{auto&a=*static_cast<ReplayState*>(p);return a.advanced.full_pair(a.dl41,a.loss_book,trade,f,edge,ts,rs,th,rh,cutoff,out,n,t,r,c);}catch(...){return 0;}}

extern "C" int hg_stage_bind(void*p,const hgstage19::Origin*o,int n,hgstage19::Predict cb,const float*prior){try{if(!p||!o||n<=0)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||r.stage19.enabled()||!r.dl41.enabled)return 0;r.stage19.init(o,n,cb,prior);for(int j=0;j<r.start_j;j++)r.stage19.receive(j,r.q[j].t,r.q[j].b,r.q[j].a);return 1;}catch(const std::exception&e){fprintf(stderr,"V19 bind: %s\n",e.what());return 0;}}
extern "C" int hg_stage_read(void*p,int r,int k,int64_t cutoff,hgstage19::Event*out){try{return p&&out&&static_cast<ReplayState*>(p)->stage19.read(r,k,cutoff,*out);}catch(...){return 0;}}
extern "C" int hg_stage_book(void*p,int trade,int k,int b,int side,int h,int64_t cutoff,hgstage19::Event*out,hgtrain::Evidence*e){try{if(!p||!out||!e||trade<0||b<0||b>2||side<0||side>1||(b==0?h!=0:(h<1||h>2)))return 0;auto&r=*static_cast<ReplayState*>(p);if(!r.stage19.enabled()||!hgtrain::aligned(r.dl41,r.loss_book,trade)||cutoff>r.stage19.frontier())return 0;const auto&a=r.dl41.actual.at(trade);int i=r.stage19.find(a.fill-1);hgstage19::Event v{};if(i<0||!r.stage19.read(i,k,cutoff,v))return 0;auto z=hgtrain::get(r.dl41,r.loss_book,trade,b,side,h,cutoff);if(!z[7]||v.ordinal>=z[8]||v.ordinal>=z[10])return 0;*out=v;*e=z;return 1;}catch(...){return 0;}}
extern "C" int hg_stage_pair(void*p,int trade,int k,int edge,int ts,int rs,int th,int rh,int64_t cutoff,hgstage19::Event*out,hgtrain::Evidence*t,hgtrain::Evidence*r){if(!p||!out||!t||!r||edge<0||edge>=hg3::E)return 0;auto b=hg3::edges[edge];hgstage19::Event a{},other{};hgtrain::Evidence x{},y{};if(!hg_stage_book(p,trade,k,b[0],ts,th,cutoff,&a,&x)||!hg_stage_book(p,trade,k,b[1],rs,rh,cutoff,&other,&y)||a.ordinal!=other.ordinal)return 0;*out=a;*t=x;*r=y;return 1;}

extern "C" int hg_passage_bind(void*p,const int32_t*d,int n,hgpass::Predict cb){try{if(!p||!d||n<=0)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||r.passage.enabled()||!r.dl41.enabled)return 0;r.passage.init(d,n,cb);for(int j=0;j<r.start_j;j++)r.passage.receive(j,r.q[j].t,r.q[j].b,r.q[j].a);return 1;}catch(...){return 0;}}
extern "C" int hg_passage_read(void*p,int origin,int64_t cutoff,hgpass::Event*out){try{return p&&out&&static_cast<ReplayState*>(p)->passage.read(origin,cutoff,*out);}catch(...){return 0;}}
extern "C" int hg_passage_book(void*p,int trade,int b,int side,int h,int64_t cutoff,hgpass::Event*out,hgtrain::Evidence*e){try{if(!p||!out||!e||trade<0||b<0||b>2||side<0||side>1||(b==0?h!=0:(h<1||h>2)))return 0;auto&r=*static_cast<ReplayState*>(p);if(!r.passage.enabled()||!hgtrain::aligned(r.dl41,r.loss_book,trade)||cutoff>r.passage.frontier())return 0;auto a=r.dl41.actual.at(trade);hgpass::Event v{};if(!r.passage.read(a.fill-1,cutoff,v))return 0;auto z=hgtrain::get(r.dl41,r.loss_book,trade,b,side,h,cutoff);if(!z[7]||v.ordinal>=z[8]||v.ordinal>=z[10])return 0;*out=v;*e=z;return 1;}catch(...){return 0;}}
extern "C" int hg_passage_pair(void*p,int trade,int edge,int ts,int rs,int th,int rh,int64_t cutoff,hgpass::Event*out,hgtrain::Evidence*t,hgtrain::Evidence*r){if(!p||!out||!t||!r||edge<0||edge>=hg3::E)return 0;auto b=hg3::edges[edge];hgpass::Event a{},o{};hgtrain::Evidence x{},y{};if(!hg_passage_book(p,trade,b[0],ts,th,cutoff,&a,&x)||!hg_passage_book(p,trade,b[1],rs,rh,cutoff,&o,&y)||a.ordinal!=o.ordinal)return 0;*out=a;*t=x;*r=y;return 1;}

extern "C" int hg_policy_bind(void*p,hgstage19::Action cb){try{if(!p||!cb)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j)return 0;r.stage19.bind_action(cb);return 1;}catch(...){return 0;}}
extern "C" int hg_policy_read(void*p,int row,int k,int64_t cutoff,hgstage19::PolicyEvent*out){try{return p&&out&&static_cast<ReplayState*>(p)->stage19.read_policy(row,k,cutoff,*out);}catch(...){return 0;}}
extern "C" int hg_policy_book(void*p,int trade,int k,int b,int side,int h,int64_t cutoff,hgstage19::PolicyEvent*out,hgtrain::Evidence*e){try{if(!p||!out||!e)return 0;auto&r=*static_cast<ReplayState*>(p);hgstage19::Event original{};hgtrain::Evidence z{};if(!hg_stage_book(p,trade,k,b,side,h,cutoff,&original,&z))return 0;int i=r.stage19.find(r.dl41.actual.at(trade).fill-1);hgstage19::PolicyEvent v{};if(!r.stage19.read_policy(i,k,cutoff,v)||v.ordinal!=original.ordinal)return 0;*out=v;*e=z;return 1;}catch(...){return 0;}}
extern "C" int hg_policy_pair(void*p,int trade,int k,int edge,int ts,int rs,int th,int rh,int64_t cutoff,hgstage19::PolicyEvent*out,hgtrain::Evidence*t,hgtrain::Evidence*r){if(!p||!out||!t||!r||edge<0||edge>=hg3::E)return 0;auto b=hg3::edges[edge];hgstage19::PolicyEvent a{},o{};hgtrain::Evidence x{},y{};if(!hg_policy_book(p,trade,k,b[0],ts,th,cutoff,&a,&x)||!hg_policy_book(p,trade,k,b[1],rs,rh,cutoff,&o,&y)||a.ordinal!=o.ordinal)return 0;*out=a;*t=x;*r=y;return 1;}

extern "C" int hg_struct_bind(void*p,const int32_t*d,int n,hgstruct::Predict cb){try{if(!p||!d||n<=0)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||r.structural.enabled()||!r.dl41.enabled)return 0;r.structural.init(d,n,cb);for(int j=0;j<r.start_j;j++)r.structural.receive(j,r.q[j].t,r.q[j].b,r.q[j].a);return 1;}catch(...){return 0;}}
extern "C" int hg_struct_read(void*p,int origin,int64_t cutoff,hgstruct::Frame*out){try{return p&&out&&static_cast<ReplayState*>(p)->structural.read(origin,cutoff,*out);}catch(...){return 0;}}
extern "C" int hg_struct_book(void*p,int trade,int b,int side,int h,int64_t cutoff,hgstruct::Frame*out,hgtrain::Evidence*e){try{if(!p||!out||!e||trade<0||b<0||b>2||side<0||side>1||(b==0?h!=0:(h<1||h>2)))return 0;auto&r=*static_cast<ReplayState*>(p);if(!r.structural.enabled()||!hgtrain::aligned(r.dl41,r.loss_book,trade)||cutoff>r.structural.frontier())return 0;auto a=r.dl41.actual.at(trade);hgstruct::Frame v{};if(!r.structural.read(a.fill-1,cutoff,v))return 0;auto z=hgtrain::get(r.dl41,r.loss_book,trade,b,side,h,cutoff);if(!z[7]||v.ordinal>=z[8]||v.ordinal>=z[10])return 0;*out=v;*e=z;return 1;}catch(...){return 0;}}
extern "C" int hg_struct_pair(void*p,int trade,int edge,int ts,int rs,int th,int rh,int64_t cutoff,hgstruct::Frame*out,hgtrain::Evidence*t,hgtrain::Evidence*r){if(!p||!out||!t||!r||edge<0||edge>=hg3::E)return 0;auto b=hg3::edges[edge];hgstruct::Frame a{},o{};hgtrain::Evidence x{},y{};if(!hg_struct_book(p,trade,b[0],ts,th,cutoff,&a,&x)||!hg_struct_book(p,trade,b[1],rs,rh,cutoff,&o,&y)||a.ordinal!=o.ordinal)return 0;*out=a;*t=x;*r=y;return 1;}

extern "C" int hg_early_bind(void*p,const int32_t*d,int n){try{if(!p||!d||n<=0)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||r.early.enabled()||!r.dl41.enabled)return 0;r.early.init(d,n);for(int j=0;j<r.start_j;j++)r.early.receive(j,r.q[j].t,r.q[j].b,r.q[j].a);return 1;}catch(...){return 0;}}
extern "C" int hg_early_read(void*p,int origin,int64_t cutoff,hgearly::Frame*out){try{return p&&out&&static_cast<ReplayState*>(p)->early.read(origin,cutoff,*out);}catch(...){return 0;}}
extern "C" int hg_early_event_count(void*p,int64_t cutoff){try{return p?static_cast<ReplayState*>(p)->early.event_count(cutoff):0;}catch(...){return 0;}}
extern "C" int hg_early_event_read(void*p,int row,int64_t cutoff,hgearly::Event*out){try{return p&&out&&static_cast<ReplayState*>(p)->early.read_event(row,cutoff,*out);}catch(...){return 0;}}
extern "C" int hg_early_book(void*p,int trade,int b,int side,int h,int64_t cutoff,hgearly::Frame*out,hgtrain::Evidence*e){try{if(!p||!out||!e||trade<0||b<0||b>2||side<0||side>1||(b==0?h!=0:(h<1||h>2)))return 0;auto&r=*static_cast<ReplayState*>(p);if(!r.early.enabled()||!hgtrain::aligned(r.dl41,r.loss_book,trade)||cutoff>r.early.frontier())return 0;auto a=r.dl41.actual.at(trade);hgearly::Frame v{};if(!r.early.read(a.fill-1,cutoff,v))return 0;auto z=hgtrain::get(r.dl41,r.loss_book,trade,b,side,h,cutoff);if(!z[7]||v.ordinal>=z[8]||v.ordinal>=z[10])return 0;*out=v;*e=z;return 1;}catch(...){return 0;}}
extern "C" int hg_early_pair(void*p,int trade,int edge,int ts,int rs,int th,int rh,int64_t cutoff,hgearly::Frame*out,hgtrain::Evidence*t,hgtrain::Evidence*r){if(!p||!out||!t||!r||edge<0||edge>=hg3::E)return 0;auto b=hg3::edges[edge];hgearly::Frame a{},o{};hgtrain::Evidence x{},y{};if(!hg_early_book(p,trade,b[0],ts,th,cutoff,&a,&x)||!hg_early_book(p,trade,b[1],rs,rh,cutoff,&o,&y)||a.ordinal!=o.ordinal)return 0;*out=a;*t=x;*r=y;return 1;}

extern "C" int hg_received_lifecycle_bind(void*p,hgreceived::Callback cb){try{if(!p||!cb)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.dl41.enabled||r.received_lifecycle.enabled())return 0;r.received_lifecycle.bind(cb);return 1;}catch(...){return 0;}}
extern "C" int hg_received_lifecycle_count(void*p){return p?static_cast<ReplayState*>(p)->received_lifecycle.size():-1;}
extern "C" int hg_received_lifecycle_read(void*p,int idx,int64_t cutoff,int64_t*out){try{if(!p||!out)return 0;return static_cast<ReplayState*>(p)->received_lifecycle.read(idx,cutoff,out);}catch(...){return 0;}}
extern "C" int hg_received_lifecycle_book(void*p,int idx,int b,int h,int64_t cutoff,int64_t*out){try{if(!p||!out||b<0||b>2||(b==0?h!=0:(h<1||h>2)))return 0;auto&r=*static_cast<ReplayState*>(p);int64_t e[5];if(!r.received_lifecycle.read(idx,cutoff,e)||!hgtrain::aligned(r.dl41,r.loss_book,e[0]))return 0;auto z=hgtrain::get(r.dl41,r.loss_book,e[0],b,e[2],h,cutoff);if(!z[7]||e[3]>=z[8]||e[3]>=z[10])return 0;std::copy(z.begin(),z.end(),out);return 1;}catch(...){return 0;}}
extern "C" int hg_received_lifecycle_pair(void*p,int idx,int edge,int rs,int th,int rh,int64_t cutoff,int64_t*t,int64_t*u){try{if(!p||!t||!u||edge<0||edge>=hg3::E||rs<0||rs>1)return 0;auto&r=*static_cast<ReplayState*>(p);auto b=hg3::edges[edge];int64_t e[5];if(!r.received_lifecycle.read(idx,cutoff,e)||!hgtrain::aligned(r.dl41,r.loss_book,e[0])||!hg_received_lifecycle_book(p,idx,b[0],th,cutoff,t)||(b[1]==0?rh!=0:(rh<1||rh>2)))return 0;auto z=hgtrain::get(r.dl41,r.loss_book,e[0],b[1],rs,rh,cutoff);if(!z[7]||e[3]>=z[8]||e[3]>=z[10])return 0;std::copy(z.begin(),z.end(),u);return 1;}catch(...){return 0;}}

extern "C" int hg_v5_parent_book(void*p,int trade,int book,int side,int horizon,int64_t cutoff,int64_t*out){try{if(!p||!out||trade<0)return 0;auto&r=*static_cast<ReplayState*>(p);auto z=hgtrain::get(r.dl41,r.loss_book,trade,book,side,horizon,cutoff);if(!z[7])return 0;std::copy(z.begin(),z.end(),out);return 1;}catch(...){return 0;}}

// Source-native AOVL inputs consumed by the existing reciprocal framework.
extern "C" int hg_aovl_bind(void*p,hgaovl::HistFn h,hgaovl::OracleFn o,hgaovl::GradeFn g,hgaovl::R1Fn r,hgaovl::R1LabelFn l){try{if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||!a.reciprocal.enabled())return 0;a.reciprocal.aovl().bind(a.N/2,h,o,g,r,l);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_count(void*p){return p?static_cast<ReplayState*>(p)->reciprocal.aovl().count():-1;}
extern "C" int hg_aovl_lane_count(void*p,int r,int rs,int t,int ts){try{return p?static_cast<ReplayState*>(p)->reciprocal.aovl_count(r,rs,t,ts):-1;}catch(...){return -1;}}
extern "C" int hg_aovl_lane_read(void*p,int r,int rs,int t,int ts,int i,int64_t cutoff,int64_t*out,double*h,double*path,float*r1){try{return p&&i>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl_read(r,rs,t,ts,i,cutoff,out,h,path,r1);}catch(...){return 0;}}
extern "C" int hg_aovl_record(void*p,int i,int64_t cutoff,int64_t*out,double*path,int64_t*meta,double*grade,float*label,int32_t*rmeta){try{if(!p||i<0||!out||!path||!meta||!grade||!label||!rmeta)return 0;auto&a=*static_cast<ReplayState*>(p);if(cutoff>=a.next)return 0;const auto&z=a.reciprocal.aovl().record(i);if(z.grade_ready<0||z.grade_ready>=cutoff)return 0;int64_t v[]={z.id,z.fill,z.decision,z.actual_ready,z.path_ready,z.grade_ready,z.actual_side,z.units,z.actual_cash,z.raw_valid,z.r1_label_ready,z.r1_valid};std::copy(v,v+12,out);std::copy(z.path.begin(),z.path.end(),path);std::copy(z.meta.begin(),z.meta.end(),meta);std::copy(z.grade.begin(),z.grade.end(),grade);if(z.r1_label_ready>=0&&z.r1_label_ready<cutoff){std::copy(z.r1_label.begin(),z.r1_label.end(),label);std::copy(z.r1_meta.begin(),z.r1_meta.end(),rmeta);}return 1;}catch(...){return 0;}}

extern "C" int hg_aovl_decision_read(void*p,int r,int s,int i,int64_t cutoff,int64_t*out,double*h,float*r1){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_decision_read(r,s,i,cutoff,out,h,r1);}catch(...){return 0;}}

extern "C" int hg_aovl_r2_bind(void*p,hgaovl::R1Fn f){try{if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j)return 0;auto&c=a.reciprocal.aovl();c.bind_r2(f);for(int j=0;j<a.start_j;j++)c.observe_probes(a.q,j);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_r2_read(void*p,int k,int64_t c,float*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().r2_read(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_r2_probe_count(void*p){return p?static_cast<ReplayState*>(p)->reciprocal.aovl().probe_count():-1;}
extern "C" int hg_aovl_r2_probe_read(void*p,int k,int64_t c,int64_t*m,float*x,float*y,int32_t*meta){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().probe_read(k,c,m,x,y,meta);}catch(...){return 0;}}

extern "C" int hg_aovl_r34_bind(void*p,hgaovl::R1Fn f,hgaovl::R3Fn r,hgaovl::ExecFn e,hgaovl::MemFn m){try{if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j)return 0;auto&c=a.reciprocal.aovl();c.bind_r2(f);c.bind_r3(r,e,m);for(int j=0;j<a.start_j;j++)c.observe_probes(a.q,j);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_r34_read(void*p,int k,int64_t c,float*x,float*y){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().extended_read(k,c,x,y);}catch(...){return 0;}}
extern "C" int hg_aovl_r3_exec(void*p,int k,int64_t c,float*x,int32_t*e){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().exec_read(k,c,x,e);}catch(...){return 0;}}
extern "C" int hg_aovl_r34_probe(void*p,int k,int64_t c,float*x,float*y,float*z,int32_t*e){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().probe_extended(k,c,x,y,z,e);}catch(...){return 0;}}

extern "C" int hg_aovl_r34_decision(void*p,int r,int s,int i,int64_t c,float*x,float*y,int32_t*a){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_r34_decision(r,s,i,c,x,y,a);}catch(...){return 0;}}
extern "C" int hg_aovl_r34_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,float*x,float*y,int32_t*a,float*z,int32_t*e){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_r34_lane(r,s,t,ts,i,c,x,y,a,z,e);}catch(...){return 0;}}
extern "C" int hg_aovl_r34_probe_action(void*p,int k,int64_t c,int32_t*a){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().probe_action(k,c,a);}catch(...){return 0;}}

extern "C" int hg_aovl_r5_bind(void*p,hgaovl::R5Fn a){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_r5(a);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_r5_decision(void*p,int r,int s,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_r5_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_r5_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_r5_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_r5_probe(void*p,int k,int64_t c,float*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().r5_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_r5b_bind(void*p,hgaovl::R5Fn a){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_r5b(a);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_r5b_decision(void*p,int r,int s,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_r5b_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_r5b_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_r5b_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_r5b_probe(void*p,int k,int64_t c,float*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().r5b_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_r5cde_bind(void*p,hgaovl::R5CDEFn a){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_r5cde(a);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_r5cde_decision(void*p,int r,int s,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_r5cde_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_r5cde_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_r5cde_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_r5cde_probe(void*p,int k,int64_t c,float*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().r5cde_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v4_bind(void*p,hgaovl::V4Fn a,hgaovl::V4PathFn path){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v4(a,path);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v4_decision(void*p,int r,int s,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v4_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v4_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v4_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v4_probe(void*p,int k,int64_t c,float*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v4_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v5_bind(void*p,hgaovl::V5Fn a){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v5(a);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v5_decision(void*p,int r,int s,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v5_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v5_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v5_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v5_probe(void*p,int k,int64_t c,double*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v5_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v4_lane_path(void*p,int r,int s,int t,int ts,int i,int which,int64_t c,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v4_lane_path(r,s,t,ts,i,which,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v4_probe_path(void*p,int k,int which,int64_t c,int32_t*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v4_probe_path(k,which,c,x);}catch(...){return 0;}}


extern "C" int hg_aovl_transition_bind(void*p,hgaovl::TransitionFn a){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_transition(a);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_transition_decision(void*p,int r,int s,int i,int k,int64_t c,int64_t*m,double*x,int32_t*y){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_transition_decision(r,s,i,k,c,m,x,y);}catch(...){return 0;}}
extern "C" int hg_aovl_transition_lane(void*p,int r,int s,int t,int ts,int i,int k,int64_t c,int64_t*m,double*x,int32_t*y){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_transition_lane(r,s,t,ts,i,k,c,m,x,y);}catch(...){return 0;}}
extern "C" int hg_aovl_transition_probe(void*p,int i,int k,int64_t c,int64_t*m,double*x,int32_t*y){try{return p&&i>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().transition_probe(i,k,c,m,x,y);}catch(...){return 0;}}

extern "C" int hg_aovl_local_bind(void*p,hgaovl::LocalFn a){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_local(a);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_local_decision(void*p,int r,int s,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_local_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_local_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_local_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_local_probe(void*p,int k,int64_t c,double*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().local_probe(k,c,x);}catch(...){return 0;}}

extern "C" int hg_aovl_v6_bind(void*p,hgaovl::V6Fn a,double threshold){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v6(a,threshold);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v6_decision(void*p,int r,int s,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v6_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v6_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v6_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v6_probe(void*p,int k,int64_t c,double*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v6_probe(k,c,x);}catch(...){return 0;}}

extern "C" int hg_aovl_v6_final_decision(void*p,int r,int s,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v6_final_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v6_final_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v6_final_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v6_final_probe(void*p,int k,int64_t c,float*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v6_final_probe(k,c,x);}catch(...){return 0;}}

extern "C" int hg_aovl_v7_bind(void*p,hgaovl::V7Fn a){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v7(a);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v7_decision(void*p,int r,int s,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v7_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v7_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v7_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v7_probe(void*p,int k,int64_t c,double*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v7_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v7_final_decision(void*p,int r,int s,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v7_final_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v7_final_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v7_final_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v7_final_probe(void*p,int k,int64_t c,float*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v7_final_probe(k,c,x);}catch(...){return 0;}}

extern "C" int hg_aovl_v8_bind(void*p,hgaovl::V8Fn a){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v8(a);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v8_decision(void*p,int r,int s,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v8_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v8_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v8_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v8_probe(void*p,int k,int64_t c,double*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v8_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v8_final_decision(void*p,int r,int s,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v8_final_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v8_final_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,float*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v8_final_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v8_final_probe(void*p,int k,int64_t c,float*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v8_final_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v8_stress_decision(void*p,int r,int s,int i,int64_t c,int64_t*m,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v8_stress_decision(r,s,i,c,m,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v8_stress_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,int64_t*m,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v8_stress_lane(r,s,t,ts,i,c,m,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v8_stress_probe(void*p,int k,int64_t c,int64_t*m,int32_t*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v8_stress_probe(k,c,m,x);}catch(...){return 0;}}

extern "C" int hg_aovl_v9_bind(void*p,hgaovl::V9StaticFn a,hgaovl::V9PolicyFn b){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v9(a,b);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v9_decision(void*p,int r,int s,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v9_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v9_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v9_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v9_probe(void*p,int k,int64_t c,double*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v9_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v9_final_decision(void*p,int r,int s,int i,int64_t c,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v9_final_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v9_final_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v9_final_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v9_final_probe(void*p,int k,int64_t c,int32_t*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v9_final_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v9_path_decision(void*p,int r,int s,int i,int64_t c,int64_t*ready,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v9_path_decision(r,s,i,c,ready,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v9_path_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,int64_t*ready,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v9_path_lane(r,s,t,ts,i,c,ready,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v9_path_probe(void*p,int k,int64_t c,int64_t*ready,int32_t*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v9_path_probe(k,c,ready,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v10_bind(void*p,hgaovl::V10StaticFn a,hgaovl::V10PolicyFn b){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v10(a,b);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v10_decision(void*p,int r,int s,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v10_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v10_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v10_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v10_probe(void*p,int k,int64_t c,double*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v10_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v10_final_decision(void*p,int r,int s,int i,int64_t c,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v10_final_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v10_final_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v10_final_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v10_final_probe(void*p,int k,int64_t c,int32_t*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v10_final_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v11_event_bind(void*p,hgaovl::V11EventFn a,hgaovl::V11UnionFn b){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v11_event(a,b);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v11_event_count(void*p,int r,int s,int t,int ts){try{return p?static_cast<ReplayState*>(p)->reciprocal.aovl_event_count(r,s,t,ts):0;}catch(...){return 0;}}
extern "C" int hg_aovl_v11_event_read(void*p,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*y,int32_t*o,int32_t*f){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_event_read(r,s,t,ts,k,c,m,x,y,o,f);}catch(...){return 0;}}
extern "C" int hg_aovl_v11_event_native_probe(void*p,int k,int64_t c,int64_t*m,float*x,int32_t*o,int32_t*f){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().event_native_probe(k,c,m,x,o,f);}catch(...){return 0;}}
extern "C" int hg_aovl_v11_bind(void*p,hgaovl::V11StaticFn a,hgaovl::V11PolicyFn b){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v11(a,b);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v11_event_frame_decision(void*p,int r,int s,int i,int64_t c,int64_t*m,float*x,int32_t*o,int32_t*f){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_event_frame_decision(r,s,i,c,m,x,o,f);}catch(...){return 0;}}
extern "C" int hg_aovl_v11_event_frame_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,int64_t*m,float*x,int32_t*o,int32_t*f){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_event_frame_lane(r,s,t,ts,i,c,m,x,o,f);}catch(...){return 0;}}
extern "C" int hg_aovl_v11_decision(void*p,int r,int s,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v11_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v11_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,double*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v11_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v11_probe(void*p,int k,int64_t c,double*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v11_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v11_final_decision(void*p,int r,int s,int i,int64_t c,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v11_final_decision(r,s,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v11_final_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v11_final_lane(r,s,t,ts,i,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v11_final_probe(void*p,int k,int64_t c,int32_t*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v11_final_probe(k,c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v10_path_decision(void*p,int r,int s,int i,int64_t c,int64_t*ready,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v10_path_decision(r,s,i,c,ready,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v10_path_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,int64_t*ready,int32_t*x){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v10_path_lane(r,s,t,ts,i,c,ready,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v10_path_probe(void*p,int k,int64_t c,int64_t*ready,int32_t*x){try{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v10_path_probe(k,c,ready,x);}catch(...){return 0;}}

extern "C" int hg_aovl_v12_bind(void*p,hgaovl12::StaticFn a,hgaovl12::PolicyFn b,hgaovl12::TeachFn c){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v12(a,b,c);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v12_event(void*p,int r,int s,int t,int ts,int i,int64_t c,int64_t*m,double*x,int32_t*f,int32_t*y){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);int64_t a[6];double z[131];int32_t b[2],o[14],l[14];if(!v.reciprocal.aovl_event_read(r,s,t,ts,i,c,a,z,b,o,l))return 0;return v.reciprocal.aovl().v12_read(int(a[0]),c,m,x,f,y);}catch(...){return 0;}}
extern "C" int hg_aovl_v12_probe(void*p,int i,int64_t c,int64_t*m,double*x,int32_t*f,int32_t*y){try{if(!p||i<0)return 0;auto&v=*static_cast<ReplayState*>(p);int64_t a[3];float z[64];int32_t o[14],l[14];if(!v.reciprocal.aovl().event_native_probe(i,c,a,z,o,l))return 0;return v.reciprocal.aovl().v12_read(int(a[0]),c,m,x,f,y);}catch(...){return 0;}}
extern "C" int hg_aovl_v12_decision(void*p,int r,int s,int i,int64_t c,int64_t*m,double*x,int32_t*f,int32_t*y){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);int64_t a[3];float z[64];int32_t o[14],l[14];if(!v.reciprocal.aovl_event_frame_decision(r,s,i,c,a,z,o,l)||!a[2])return 0;return v.reciprocal.aovl().v12_read(int(a[0]),c,m,x,f,y);}catch(...){return 0;}}
extern "C" int hg_aovl_v12_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,int64_t*m,double*x,int32_t*f,int32_t*y){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);int64_t a[3];float z[64];int32_t o[14],l[14];if(!v.reciprocal.aovl_event_frame_lane(r,s,t,ts,i,c,a,z,o,l)||!a[2])return 0;return v.reciprocal.aovl().v12_read(int(a[0]),c,m,x,f,y);}catch(...){return 0;}}

extern "C" int hg_aovl_v12_event_targets(void*p,int r,int s,int t,int ts,int i,int64_t c,double*x){try{int64_t m[5];double a[631];int32_t f[28],y[15];if(!hg_aovl_v12_event(p,r,s,t,ts,i,c,m,a,f,y))return 0;return static_cast<ReplayState*>(p)->reciprocal.aovl().v12_targets(int(m[0]),c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v12_probe_targets(void*p,int i,int64_t c,double*x){try{int64_t m[5];double a[631];int32_t f[28],y[15];if(!hg_aovl_v12_probe(p,i,c,m,a,f,y))return 0;return static_cast<ReplayState*>(p)->reciprocal.aovl().v12_targets(int(m[0]),c,x);}catch(...){return 0;}}
extern "C" int hg_aovl_v12_lane_targets(void*p,int r,int s,int t,int ts,int i,int64_t c,double*x){try{int64_t m[5];double a[631];int32_t f[28],y[15];if(!hg_aovl_v12_lane(p,r,s,t,ts,i,c,m,a,f,y))return 0;return static_cast<ReplayState*>(p)->reciprocal.aovl().v12_targets(int(m[0]),c,x);}catch(...){return 0;}}

extern "C" int hg_aovl_v13_bind(void*p,hgaovl13::StaticFn a,hgaovl13::PolicyFn b,hgaovl13::TeachFn c){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v13(a,b,c);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v13_count(void*p,int r,int s,int t,int ts){try{return p?static_cast<ReplayState*>(p)->reciprocal.aovl_v13_count(r,s,t,ts):0;}catch(...){return 0;}}
extern "C" int hg_aovl_v13_read(void*p,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*n,double*tg){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v13_read(r,s,t,ts,k,c,m,x,o,y,n,tg);}catch(...){return 0;}}
extern "C" int hg_aovl_v14_bind(void*p,hgaovl14::StaticFn a,hgaovl14::PolicyFn b,hgaovl14::TeachFn c){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v14(a,b,c);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v14_count(void*p,int r,int s,int t,int ts){try{return p?static_cast<ReplayState*>(p)->reciprocal.aovl_v14_count(r,s,t,ts):0;}catch(...){return 0;}}
extern "C" int hg_aovl_v14_read(void*p,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*n,double*tg){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v14_read(r,s,t,ts,k,c,m,x,o,y,n,tg);}catch(...){return 0;}}
extern "C" int hg_aovl_v15_bind(void*p,hgaovl15::StaticFn a,hgaovl15::PolicyFn b,hgaovl15::TeachFn c){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v15(a,b,c);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v15_count(void*p,int r,int s,int t,int ts){try{return p?static_cast<ReplayState*>(p)->reciprocal.aovl_v15_count(r,s,t,ts):0;}catch(...){return 0;}}
extern "C" int hg_aovl_v15_read(void*p,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*n,double*tg){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v15_read(r,s,t,ts,k,c,m,x,o,y,n,tg);}catch(...){return 0;}}
extern "C" int hg_aovl_v16_bind(void*p,hgaovl16::OfferFn a,hgaovl16::StaticFn b,hgaovl16::PolicyFn c,hgaovl16::TeachFn d){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v16(a,b,c,d);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v16_count(void*p,int r,int s,int t,int ts){try{return p?static_cast<ReplayState*>(p)->reciprocal.aovl_v16_count(r,s,t,ts):0;}catch(...){return 0;}}
extern "C" int hg_aovl_v16_read(void*p,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*n,double*tg){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v16_read(r,s,t,ts,k,c,m,x,o,y,n,tg);}catch(...){return 0;}}
extern "C" int hg_aovl_v17_bind(void*p,hgaovl17::StaticFn a,hgaovl17::PolicyFn b,hgaovl17::TeachFn c){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v17(a,b,c);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v17_count(void*p,int r,int s,int t,int ts){try{return p?static_cast<ReplayState*>(p)->reciprocal.aovl_v17_count(r,s,t,ts):0;}catch(...){return 0;}}
extern "C" int hg_aovl_v17_read(void*p,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*n,double*tg){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v17_read(r,s,t,ts,k,c,m,x,o,y,n,tg);}catch(...){return 0;}}
extern "C" int hg_aovl_v18_bind(void*p,hgaovl18::FrameFn a,hgaovl18::TeachFn b){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v18(a,b);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v18_count(void*p,int r,int s,int t,int ts){try{return p?static_cast<ReplayState*>(p)->reciprocal.aovl_v18_count(r,s,t,ts):0;}catch(...){return 0;}}
extern "C" int hg_aovl_v18_read(void*p,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,float*y,int32_t*n,int32_t*tg){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v18_read(r,s,t,ts,k,c,m,x,o,y,n,tg);}catch(...){return 0;}}
extern "C" int hg_aovl_v19_bind(void*p,hgaovl19::FrameFn a){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v19(a);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v19_count(void*p,int r,int s,int t,int ts){try{return p?static_cast<ReplayState*>(p)->reciprocal.aovl_v19_count(r,s,t,ts):0;}catch(...){return 0;}}
extern "C" int hg_aovl_v19_read(void*p,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,float*pr,int32_t*y,int32_t*n){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v19_read(r,s,t,ts,k,c,m,x,o,pr,y,n);}catch(...){return 0;}}
extern "C" int hg_aovl_v20_bind(void*p,hgaovl20::FrameFn a){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v20(a);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v20_count(void*p,int r,int s,int t,int ts){try{return p?static_cast<ReplayState*>(p)->reciprocal.aovl_v20_count(r,s,t,ts):0;}catch(...){return 0;}}
extern "C" int hg_aovl_v20_read(void*p,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,float*pr,float*y,int32_t*n){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v20_read(r,s,t,ts,k,c,m,x,o,pr,y,n);}catch(...){return 0;}}
extern "C" int hg_aovl_v21_bind(void*p,hgaovl21::FrameFn a,hgaovl21::TargetFn b){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v21(a,b);return 1;}catch(...){return 0;}}
extern "C" int hg_aovl_v21_count(void*p,int r,int s,int t,int ts){try{return p?static_cast<ReplayState*>(p)->reciprocal.aovl_v21_count(r,s,t,ts):0;}catch(...){return 0;}}
extern "C" int hg_aovl_v21_read(void*p,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,double*x,int32_t*o,float*pr,float*y,int32_t*n){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v21_read(r,s,t,ts,k,c,m,x,o,pr,y,n);}catch(...){return 0;}}

#ifdef HGAOVL_RESEARCH_SOURCE_REPLAY
extern "C" int hg_aovl_v6_enable_source_state_replay(void*p){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j||v.mode!=0)return 0;v.reciprocal.aovl().enable_v6_source_state_replay();return 1;}catch(...){return 0;}}
#endif

extern "C" int hg_aovl_observed_count(void*p,int r,int s,int t,int ts){try{return p?static_cast<ReplayState*>(p)->reciprocal.aovl_observed_count(r,s,t,ts):0;}catch(...){return 0;}}
extern "C" int hg_aovl_observed_read(void*p,int r,int s,int t,int ts,int k,int64_t c,int64_t*m,float*x,float*raw,float*y,int32_t*cols){try{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_observed_read(r,s,t,ts,k,c,m,x,raw,y,cols);}catch(...){return 0;}}

extern "C" int hg_aovl_r99_evidence(void*p,int r,int rs,int t,int ts,int k,int64_t c,int64_t*m,float*x,float*y,float*peer){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);return v.reciprocal.aovl_r99_evidence(v.q,r,rs,t,ts,k,c,m,x,y,peer);}catch(...){return 0;}}
extern "C" int hg_aovl_r61_evidence(void*p,int r,int rs,int t,int ts,int k,int64_t c,int64_t*m,float*x,int32_t*worst){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);return v.reciprocal.aovl_r61_evidence(v.q,r,rs,t,ts,k,c,m,x,worst);}catch(...){return 0;}}

// Additive LN evidence-only activation. The original route-gated advanced
// enable remains unchanged; this path has no route publication or authority.
extern "C" int hg3_ln_evidence_enable(void*p,const char*root){if(!p||!root)return 0;try{auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.reciprocal.enabled()||r.advanced.enabled())return 0;r.advanced.init(r.N/2,root);for(int j=0;j<r.start_j;j++)r.advanced.receive(j,r.q[j].t,r.q[j].b,r.q[j].a);return 1;}catch(const std::exception&e){fprintf(stderr,"LN evidence enable: %s\n",e.what());return 0;}}
extern "C" int hg3_ln_source_frame(void*p,int k,int64_t c,int64_t*m,float*x,double*pred){try{if(!p||!m||!x||!pred||k<0)return 0;auto&r=*static_cast<ReplayState*>(p);if(!r.advanced.enabled()||c<0||c>r.advanced.received())return 0;const auto&f=r.advanced.at(k);if(f.ordinal<0||f.decision<0||f.decision>c||f.ordinal>f.decision||f.time>f.decision_time)return 0;m[0]=f.ordinal;m[1]=f.time;m[2]=f.decision;m[3]=f.decision_time;std::copy_n(f.ln15,320,x);std::copy_n(f.ln16,416,x+320);std::copy_n(f.ln04,360,x+736);std::copy_n(f.ln12,112,x+1096);std::copy_n(f.raw15,8,pred);std::copy_n(f.raw16,8,pred+8);std::copy_n(f.raw04,3,pred+16);std::copy_n(f.raw12,3,pred+19);std::copy_n(f.fusion,4,pred+22);return 1;}catch(...){return 0;}}
extern "C" int hg3_ln_recipient_evidence(void*p,int r,int rs,int t,int ts,int i,int64_t c,int64_t*m,float*x,double*pred){try{if(!p||!m||!x||!pred||i<0)return 0;auto&v=*static_cast<ReplayState*>(p);int64_t a[14];double history[300],path[24];float r1[134];if(!v.reciprocal.aovl_read(r,rs,t,ts,i,c,a,history,path,r1))return 0;if(!hg3_ln_source_frame(p,int(a[0]/2),c,m,x,pred))return 0;std::copy_n(a,14,m+4);return 1;}catch(...){return 0;}}

// Native E07 lifecycle frames and source-qualified book endpoints. This is a
// connection-only evidence interface, not an exit request or new fitted policy.
extern "C" int hg_e07_enable(void*p,hge07::Predict cb){try{if(!p)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.dl41.enabled||!r.reciprocal.enabled())return 0;r.e07.bind(r.N,cb,r.start_j);return 1;}catch(...){return 0;}}
extern "C" int hg_e07_count(void*p){try{return p?static_cast<ReplayState*>(p)->e07.size():0;}catch(...){return 0;}}
static void e07_export(const hge07::Frame&f,int64_t*m,float*x,float*pr){m[0]=f.ordinal;m[1]=f.fill;m[2]=f.id;m[3]=f.side;m[4]=f.month;m[5]=f.available;m[6]=f.actual;std::copy(f.x.begin(),f.x.end(),x);std::copy(f.pred.begin(),f.pred.end(),pr);}
extern "C" int hg_e07_frame(void*p,int i,int64_t c,int64_t*m,float*x,float*pr){try{if(!p||!m||!x||!pr)return 0;auto&r=*static_cast<ReplayState*>(p);auto*f=r.e07.frame(i,c);if(!f)return 0;e07_export(*f,m,x,pr);return 1;}catch(...){return 0;}}
extern "C" int hg_e07_gate(const float*z,const double*r,double eq,double margin,int risk,double*out){if(!z||!r||!out)return 0;hge07::gate(z,r,eq,margin,risk,out);return 1;}
// Endpoint 0 is the recipient's own book/side; endpoint 1 the peer source.
// The original lane enforces strict maturation of both endpoints.
extern "C" int hg_e07_lane(void*p,int r,int rs,int t,int ts,int i,int endpoint,int event,int64_t c,int64_t*m,float*x,float*pr,float*y){try{
 if(!p||!m||!x||!pr||!y||event<0||endpoint<0||endpoint>1||(endpoint==1&&t<0))return 0;
 auto&v=*static_cast<ReplayState*>(p);if(!v.e07.enabled()||c>v.e07.received())return 0;
 int64_t a[14];double hist[300],path[24];float r1[134];if(!v.reciprocal.aovl_read(r,rs,t,ts,i,c,a,hist,path,r1))return 0;
 int id=int(a[0]),b=endpoint?t:r,s=endpoint?ts:rs;
 if(id<0||size_t(id)>=v.dl41.by_id.size()||v.dl41.by_id[id]<0)return 0;const size_t idx=v.dl41.by_id[id];const auto&act=v.dl41.actual[idx];
 if(b==0&&s!=act.side)return 0;int64_t exit=act.settle,ready=act.settle,net=act.unit_cash;
 if(b!=0){const auto&z=b==1?v.dl41.perfect[idx]:v.loss_book.virtual_at(idx);if(!z.strict_covered)return 0;exit=z.strict_exit[s];ready=z.mature;net=(b==1?1:-1)*z.strict_peak[s];}
 if(exit<0||ready<0||ready>=c)return 0;
 int count=0;for(auto k:v.e07.indices(id,s)){const auto*f=v.e07.frame(k,c);if(!f||f->ordinal>=exit)continue;if(b==0&&!f->actual)continue;if(count++!=event)continue;
  e07_export(*f,m,x,pr);std::copy_n(a,14,m+7);m[21]=b;m[22]=s;m[23]=exit;m[24]=ready;m[25]=net;m[26]=0;
  std::fill(y,y+6,std::numeric_limits<float>::quiet_NaN());
  // Exact E01/E07 label contract only for a real settled continuation;
  // peak/worst virtual paths stay separately typed, not counterfeit E07 targets.
  if(b==0){const auto*rr=v.receipt.data()+int64_t(id)*COLS;int j=f->ordinal,ff=act.fill,e=exit;int8_t side8=s;
    if(rr[14]==1&&rr[6]==0&&rr[7]==0&&j+1<=e&&v.q[j].t<rr[3]&&v.q[j+1].t-v.q[j].t<=2000&&v.q[j+1].t-v.q[ff].t<30000){double now=cash(v.q,ff,j+1,s)/100.,end=net/100.;y[0]=now-end;y[1]=std::min(now,0.)-std::min(end,0.);y[2]=end>0;y[3]=end;int off[2]={0,1};e07_tail(v.q,e+1,&ff,&side8,&e,1,off,&j,y+4);m[26]=1;}}
  return 1;
 }return 0;
 }catch(...){return 0;}}

#ifdef HGAOVL_RESEARCH_SOURCE_REPLAY
extern "C" int hg_e07_enable_research_policy(void*p,int mode){try{if(!p)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.e07.enabled()||r.earlyMode!=0)return 0;r.e07policy.enable(mode,r.N);return 1;}catch(...){return 0;}}
#endif
extern "C" int hg_e07_policy_count(void*p){return p?static_cast<ReplayState*>(p)->e07policy.size():0;}
extern "C" int hg_e07_policy_read(void*p,int i,int64_t c,int64_t*m,double*x){try{if(!p||!m||!x)return 0;auto&r=*static_cast<ReplayState*>(p);if(c>r.e07.received())return 0;auto*v=r.e07policy.read(i,c);if(!v)return 0;m[0]=v->ordinal;m[1]=v->id;m[2]=v->side;m[3]=v->mode;m[4]=v->b;std::copy(v->correction.begin(),v->correction.end(),x);std::copy(v->gate.begin(),v->gate.end(),x+3);return 1;}catch(...){return 0;}}
extern "C" int hg_e07_policy_counts(void*p,int64_t*x){if(!p||!x)return 0;auto c=static_cast<ReplayState*>(p)->e07policy.counts();std::copy(c.begin(),c.end(),x);return 1;}

extern "C" int hg_indicator_count(){return hgindicator::variants().size();}
extern "C" int hg_indicator_descriptor(int i,int64_t*m){auto&v=hgindicator::variants();if(!m||i<0||size_t(i)>=v.size())return 0;auto&r=v[i];m[0]=r.bank;m[1]=r.kind;m[2]=r.offset;m[3]=r.width;m[4]=r.horizon;return 1;}
extern "C" int hg_indicator_read(void*p,int row,int variant,int64_t c,int64_t*m,float*x,int cap){try{if(!p||!m||!x||row<0||variant<0||size_t(variant)>=hgindicator::variants().size())return 0;auto&r=*static_cast<ReplayState*>(p);if(!r.advanced.enabled()||c>r.advanced.received()||c<0)return 0;auto&f=r.advanced.at(row);auto&v=hgindicator::variants()[variant];if(f.ordinal<0||f.decision<0||f.decision>c||f.ordinal>f.decision||cap<v.width)return 0;m[0]=f.ordinal;m[1]=f.time;m[2]=f.decision;m[3]=f.decision_time;std::copy_n(hgindicator::bank(f,v.bank)+v.offset,v.width,x);return 1;}catch(...){return 0;}}
extern "C" int hg_indicator_recipient(void*p,int r,int rs,int t,int ts,int i,int variant,int64_t c,int64_t*m,float*x,int cap){try{if(!p||!m||!x||i<0)return 0;auto&v=*static_cast<ReplayState*>(p);int64_t a[14];double hist[300],path[24];float r1[134];if(!v.reciprocal.aovl_read(r,rs,t,ts,i,c,a,hist,path,r1)||!hg_indicator_read(p,int(a[0]/2),variant,c,m,x,cap))return 0;std::copy_n(a,14,m+4);return 1;}catch(...){return 0;}}
extern "C" int hg_range05_bind(void*p,const int32_t*f,int n){try{if(!p)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.reciprocal.enabled())return 0;r.range05.bind(r.q,r.start_j,r.n,r.N/2,f,n);return 1;}catch(...){return 0;}}
extern "C" int hg_range05_read(void*p,int row,int64_t c,int64_t*m,float*x){try{if(!p||!m||!x)return 0;auto&r=*static_cast<ReplayState*>(p);auto*f=r.range05.read(row,c);if(!f)return 0;m[0]=f->ordinal;std::copy(f->path.begin(),f->path.end(),x);std::copy(f->bilateral.begin(),f->bilateral.end(),x+70);return 1;}catch(...){return 0;}}
extern "C" int hg_range05_recipient(void*p,int r,int rs,int t,int ts,int i,int64_t c,int64_t*m,float*x){try{if(!p||!m||!x||i<0)return 0;auto&v=*static_cast<ReplayState*>(p);int64_t a[14];double hist[300],path[24];float r1[134];if(!v.reciprocal.aovl_read(r,rs,t,ts,i,c,a,hist,path,r1)||!hg_range05_read(p,int(a[0]/2),c,m,x))return 0;std::copy_n(a,14,m+1);return 1;}catch(...){return 0;}}
// Batched exact variant projection; one shared verified lane, original variant order.
extern "C" int hg_indicator_recipient_all(void*p,int r,int rs,int t,int ts,int i,int64_t c,int64_t*m,float*x,int cap){try{if(!p||!m||!x||i<0||cap<1208)return 0;auto&v=*static_cast<ReplayState*>(p);int64_t a[14];double hist[300],path[24];float r1[134];if(!v.reciprocal.aovl_read(r,rs,t,ts,i,c,a,hist,path,r1)||!v.advanced.enabled()||c>v.advanced.received()||c<0)return 0;auto&f=v.advanced.at(int(a[0]/2));if(f.ordinal<0||f.decision<0||f.decision>c||f.ordinal>f.decision)return 0;m[0]=f.ordinal;m[1]=f.time;m[2]=f.decision;m[3]=f.decision_time;std::copy_n(a,14,m+4);int off=0;for(auto&z:hgindicator::variants()){std::copy_n(hgindicator::bank(f,z.bank)+z.offset,z.width,x+off);off+=z.width;}return off==1208;}catch(...){return 0;}}

// Source-research activation is absent from the ordinary executable. No order authority.
#ifdef HGAOVL_RESEARCH_SOURCE_REPLAY
extern "C" int hg_range05_full_bind(void*p,int month,const int32_t*f,const int32_t*pop,const int32_t*s,int n,hgrange05full::FrameFn a,hgrange05full::TargetFn b){try{if(!p)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.reciprocal.enabled())return 0;r.range05full.bind(r.q,r.n,r.start_j,month,f,pop,s,n,a,b);r.reciprocal.publish_range05(r.range05full.size(),r.range05full.matured());return 1;}catch(const std::exception&e){fprintf(stderr,"RANGE05 bind: %s\n",e.what());return 0;}}
extern "C" int hg_range05_full_bind_with_reference(void*p,int month,const int32_t*f,const int32_t*pop,const int32_t*s,int n,hgrange05full::FrameFn a,hgrange05full::TargetFn b,hgrange05full::RefFn ref){try{if(!p||!ref)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.reciprocal.enabled())return 0;r.range05full.bind(r.q,r.n,r.start_j,month,f,pop,s,n,a,b,ref);r.reciprocal.publish_range05(r.range05full.size(),r.range05full.matured());return 1;}catch(const std::exception&e){fprintf(stderr,"RANGE05 reference bind: %s\n",e.what());return 0;}}
#endif
#ifdef HGAOVL_PRETRAINING_TEACHER
extern "C" int hg_range05_pretraining_reference_bind(void*p,int month,const int32_t*f,const int32_t*pop,const int32_t*s,int n,hgrange05full::FrameFn a,hgrange05full::TargetFn b,hgrange05full::RefFn ref){try{if(!p||!ref)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.reciprocal.enabled())return 0;r.range05full.bind(r.q,r.n,r.start_j,month,f,pop,s,n,a,b,ref);r.reciprocal.publish_range05(r.range05full.size(),r.range05full.matured());return 1;}catch(const std::exception&e){fprintf(stderr,"RANGE05 reference bind: %s\n",e.what());return 0;}}
#endif
// Separate original R64 source domain, no Actual/Profit/Loss settlement identity forged.
extern "C" int hg_range05_source_count(void*p,int r,int s,int kind){return p?static_cast<ReplayState*>(p)->reciprocal.range05_source_count(r,s,kind):0;}
extern "C" int hg_range05_source_read(void*p,int r,int s,int i,int64_t c,int64_t*m,float*x,double*v){try{if(!p||!m||!x||!v)return 0;auto&a=*static_cast<ReplayState*>(p);int idx=a.reciprocal.range05_source_index(r,s,0,i);if(!a.range05full.read(idx,c,m,x,v))return 0;m[7]=64;m[8]=r;m[9]=s;m[10]=idx;return 1;}catch(...){return 0;}}
extern "C" int hg_range05_source_target(void*p,int r,int s,int i,int64_t c,int64_t*m,float*x,double*v,int32_t*y,uint8_t*k,int32_t*req,int32_t*ref,uint8_t*refk,int32_t*refrq){try{if(!p||!m||!x||!v||!y||!k||!req||!ref||!refk||!refrq)return 0;auto&a=*static_cast<ReplayState*>(p);int idx=a.reciprocal.range05_source_index(r,s,1,i);if(!a.range05full.targets(idx,c,y,k,req)||!a.range05full.reference(idx,c,ref,refk,refrq)||!a.range05full.read(idx,c,m,x,v))return 0;m[7]=64;m[8]=r;m[9]=s;m[10]=idx;return 1;}catch(...){return 0;}}
extern "C" int hg_range05_full_count(void*p){return p?static_cast<ReplayState*>(p)->range05full.size():0;}
extern "C" int hg_range05_full_read(void*p,int i,int64_t c,int64_t*m,float*x,double*v){return p&&static_cast<ReplayState*>(p)->range05full.read(i,c,m,x,v);}
extern "C" int hg_range05_full_targets(void*p,int i,int64_t c,int32_t*y,uint8_t*k,int32_t*req){return p&&static_cast<ReplayState*>(p)->range05full.targets(i,c,y,k,req);}
extern "C" int hg_range05_full_recipient(void*p,int r,int rs,int t,int ts,int i,int64_t c,int64_t*m,float*x,double*v){try{if(!p||!m||!x||!v||i<0)return 0;auto&a=*static_cast<ReplayState*>(p);int64_t lm[14];double hist[300],path[24];float r1[134];if(!a.reciprocal.aovl_read(r,rs,t,ts,i,c,lm,hist,path,r1))return 0;if(lm[0]<0||lm[0]>=a.N)return 0;int d=a.f[lm[0]]-1,idx=a.range05full.find(d);if(!a.range05full.read(idx,c,m,x,v))return 0;std::copy_n(lm,14,m+7);return 1;}catch(...){return 0;}}

// Research evidence only: do not promote or change original decision authority.
#if defined(HGAOVL_RESEARCH_SOURCE_REPLAY) || defined(HGAOVL_PRETRAINING_LIFECYCLE)
extern "C" int hg_hft_lifecycle_enable(void*p){try{if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||!a.reciprocal.enabled()||!a.hold.enabled()||a.mode!=2)return 0;a.hft_journal.enabled=true;return 1;}catch(...){return 0;}}
#endif
extern "C" int hg_hft_lifecycle_count(void*p){return p?static_cast<ReplayState*>(p)->hft_journal.size():0;}
extern "C" int hg_hft_lifecycle_read(void*p,int i,int64_t c,int64_t*m,double*v){if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);return a.hft_journal.read(i,c,a.next,m,v);}
extern "C" int hg_hft_lifecycle_recipient(void*p,int r,int rs,int t,int ts,int lane,int rec,int64_t c,int64_t*m,double*v){try{if(!p||!m||!v)return 0;auto&a=*static_cast<ReplayState*>(p);int64_t lm[14],hm[13];double hist[300],path[24],z[5];float r1[134];if(!a.reciprocal.aovl_identity(r,rs,t,ts,lane,c,lm)||!a.hft_journal.read(rec,c,a.next,hm,z)||hm[1]!=lm[0]||hm[2]!=lm[1])return 0;std::copy_n(hm,13,m);std::copy_n(lm,14,m+13);std::copy_n(z,5,v);return 1;}catch(...){return 0;}}

// Original observed-anchor candidate menu. No future anchor, request, outcome or
// unexecuted-side Actual settlement is returned. Recipient side and peer labels
// retain their native identities. HFT07: eligible action, two scores, persistence;
// HFT09: original 13 actions, score, prediction, eligibility mask.
static bool hft_menu(const ReplayState&a,int id,int family,int i,int64_t c,int64_t*m,int32_t*actions,float*values){
 if(!a.hft_journal.enabled||id<0||id>=a.N||i<0||c>=a.next||c<0||!m||!actions||!values||(family!=7&&family!=9))return false;
 if(a.forward_hft){
  const auto& vv=family==7?a.vm7:a.vm9;
  auto it=vv.find(id);if(it==vv.end()||i>=int(it->second.size()))return false;
  const auto&r=it->second[i];if(r.j>=c)return false;
  m[0]=family;m[1]=id;m[2]=a.f[id];m[3]=a.side[id];m[4]=r.j;m[5]=r.row;m[6]=r.n;m[7]=r.trend;
  std::copy_n(r.fixed.data(),4,m+8);std::copy_n(r.actions.data(),71,actions);std::copy_n(r.values.data(),213,values);return true;
 }
 const int*off=family==7?a.off7:a.off9;const int*jj=family==7?a.j7:a.j9;
 if(!off||!jj||i>=off[id+1]-off[id])return false;int row=off[id]+i,j=jj[row];if(j<a.f[id]||j>=c)return false;
 std::fill_n(actions,71,-1);std::fill_n(values,213,0.f);
 m[0]=family;m[1]=id;m[2]=a.f[id];m[3]=a.side[id];m[4]=j;m[5]=row;m[7]=0;std::fill_n(m+8,4,-1);
 if(family==7){if(!a.hold.enabled())return false;int lo=a.hold.off[row],hi=a.hold.off[row+1];if(hi-lo<0||hi-lo>71)return false;m[6]=hi-lo;m[7]=a.hold.trend[row];for(int k=0;k<4;++k)m[8+k]=a.ch7[row*4+k];for(int k=lo;k<hi;++k){actions[k-lo]=a.hold.act[k];std::copy_n(a.hold.pred+3LL*k,3,values+3LL*(k-lo));}}
 else{m[6]=13;for(int k=0;k<13;++k){actions[k]=k;values[3*k]=a.score9[13LL*row+k];values[3*k+1]=a.pred9[13LL*row+k];values[3*k+2]=a.mask9[13LL*row+k];}}
 return true;
}
extern "C" int hg_hft_menu_read(void*p,int id,int family,int i,int64_t c,int64_t*m,int32_t*ac,float*v){try{return p&&hft_menu(*static_cast<ReplayState*>(p),id,family,i,c,m,ac,v);}catch(...){return 0;}}
extern "C" int hg_hft_menu_recipient(void*p,int r,int rs,int t,int ts,int lane,int family,int i,int64_t c,int64_t*m,int32_t*ac,float*v){try{if(!p||!m||rs<0||rs>1)return 0;auto&a=*static_cast<ReplayState*>(p);int64_t lm[14];double h[300],z[24];float r1[134];if(!a.reciprocal.aovl_identity(r,rs,t,ts,lane,c,lm)||lm[0]<0||lm[0]>=a.N)return 0;int id=int(lm[0]/2)*2+rs;if(id>=a.N||a.f[id]!=lm[1]||a.side[id]!=rs||(r==0&&id!=lm[0]))return 0;if(!hft_menu(a,id,family,i,c,m,ac,v))return 0;std::copy_n(lm,14,m+12);return 1;}catch(...){return 0;}}

#if defined(HGAOVL_RESEARCH_SOURCE_REPLAY) || defined(HGAOVL_PRETRAINING_LIFECYCLE)
extern "C" int hg_plerci_note_transport(const double* v,int n){if(!v||n!=23)return 0;auto* c=hgplerci::transport_capture;if(!c)return 0;std::copy_n(v,23,c->values.begin());c->present=true;return 1;}
extern "C" int hg_r03_received_enable(void*p){try{if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||!a.reciprocal.enabled()||!a.watchdog_journal.enabled)return 0;ReplayState::Activation active(a);if(cap_mode!=2||!window_count||leverage<=0)return 0;a.r03_journal.enabled=true;return 1;}catch(...){return 0;}}
extern "C" int hg_r03_received_count(void*p){return p?int(static_cast<ReplayState*>(p)->r03_journal.rows.size()):0;}
extern "C" int hg_r03_received_read(void*p,int i,int64_t c,int64_t*m,double*v){if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);return a.r03_journal.read(i,c,a.next,m,v);}
extern "C" int hg_r03_received_recipient(void*p,int r,int rs,int t,int ts,int lane,int rec,int64_t c,int64_t*m,double*v){try{if(!p||!m||!v)return 0;auto&a=*static_cast<ReplayState*>(p);int64_t lm[14],pm[24];double h[300],z[24];float r1[134];if(!a.reciprocal.aovl_identity(r,rs,t,ts,lane,c,lm)||!a.r03_journal.read(rec,c,a.next,pm,v)||pm[1]!=lm[0]||pm[2]!=lm[1])return 0;std::copy_n(pm,24,m);std::copy_n(lm,14,m+24);return 1;}catch(...){return 0;}}
extern "C" int hg_watchdog_received_enable(void*p){try{if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||!a.reciprocal.enabled()||!a.plerci_journal.enabled||!a.trail.journal.enabled)return 0;ReplayState::Activation active(a);if(!watchdog_enabled)return 0;a.watchdog_journal.enabled=true;return 1;}catch(...){return 0;}}
extern "C" int hg_watchdog_received_count(void*p){return p?int(static_cast<ReplayState*>(p)->watchdog_journal.rows.size()):0;}
extern "C" int hg_watchdog_received_read(void*p,int i,int64_t c,int64_t*m,double*v){if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);return a.watchdog_journal.read(i,c,a.next,m,v);}
extern "C" int hg_watchdog_received_recipient(void*p,int r,int rs,int t,int ts,int lane,int rec,int64_t c,int64_t*m,double*v){try{if(!p||!m||!v)return 0;auto&a=*static_cast<ReplayState*>(p);int64_t lm[14],pm[18];double h[300],z[24];float r1[134];if(!a.reciprocal.aovl_identity(r,rs,t,ts,lane,c,lm)||!a.watchdog_journal.read(rec,c,a.next,pm,v)||pm[1]!=lm[0]||pm[2]!=lm[1])return 0;std::copy_n(pm,18,m);std::copy_n(lm,14,m+18);return 1;}catch(...){return 0;}}
extern "C" int hg_trail_received_enable(void*p){try{if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||!a.reciprocal.enabled()||!a.plerci_journal.enabled||a.lane_mode==0)return 0;a.trail.journal.enabled=true;return 1;}catch(...){return 0;}}
extern "C" int hg_trail_received_count(void*p){return p?int(static_cast<ReplayState*>(p)->trail.journal.rows.size()):0;}
extern "C" int hg_trail_received_read(void*p,int i,int64_t c,int64_t*m,double*v){if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);return a.trail.journal.read(i,c,a.next,m,v);}
extern "C" int hg_trail_received_recipient(void*p,int r,int rs,int t,int ts,int lane,int rec,int64_t c,int64_t*m,double*v){try{if(!p||!m||!v)return 0;auto&a=*static_cast<ReplayState*>(p);int64_t lm[14],pm[24];double h[300],z[24];float r1[134];if(!a.reciprocal.aovl_identity(r,rs,t,ts,lane,c,lm)||!a.trail.journal.read(rec,c,a.next,pm,v)||pm[1]!=lm[0]||pm[2]!=lm[1])return 0;std::copy_n(pm,24,m);std::copy_n(lm,14,m+24);return 1;}catch(...){return 0;}}
extern "C" int hg_plerci_enable(void*p){try{if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||!a.reciprocal.enabled()||!a.seqRoute||!a.hft_journal.enabled)return 0;a.plerci_journal.enabled=true;return 1;}catch(...){return 0;}}
#endif
extern "C" int hg_plerci_count(void*p){return p?int(static_cast<ReplayState*>(p)->plerci_journal.rows.size()):0;}
extern "C" int hg_plerci_read(void*p,int i,int64_t c,int64_t*m,double*v){if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);return a.plerci_journal.read(i,c,a.next,m,v);}
extern "C" int hg_plerci_recipient(void*p,int r,int rs,int t,int ts,int lane,int rec,int64_t c,int64_t*m,double*v){try{if(!p||!m||!v)return 0;auto&a=*static_cast<ReplayState*>(p);int64_t lm[14],pm[12];double h[300],z[24];float r1[134];if(!a.reciprocal.aovl_identity(r,rs,t,ts,lane,c,lm)||!a.plerci_journal.read(rec,c,a.next,pm,v)||pm[1]!=lm[0]||pm[2]!=lm[1])return 0;std::copy_n(pm,12,m);std::copy_n(lm,14,m+12);return 1;}catch(...){return 0;}}
static bool plerci_menu(const ReplayState&a,int id,int k,int64_t c,int64_t*m,float*v){if(a.forward_protection){
 if(!a.plerci_journal.enabled||id<0||k<0||c<0||c>=a.next||!m||!v)return false;
 auto it=a.vmE.find(id);if(it==a.vmE.end()||k>=int(it->second.size()))return false;
 const auto&r=it->second[k];if(r.j>=c)return false;
 m[0]=id;m[1]=a.f[id];m[2]=a.side[id];m[3]=r.j;m[4]=r.kind;m[5]=r.row;
 std::copy_n(r.values.data(),65,v);return true;
 }if(!a.plerci_journal.enabled||id<0||id>=a.N||k<0||c<0||c>=a.next||!m||!v||!a.seqRoute||!a.offE||!a.jE||!a.forecastE||k>=a.offE[id+1]-a.offE[id])return false;int h=a.offE[id]+k,j=a.jE[h];if(j<a.f[id]||j>=c)return false;m[0]=id;m[1]=a.f[id];m[2]=a.side[id];m[3]=j;m[4]=a.eventE[h];m[5]=h;std::copy_n(a.forecastE+65LL*h,65,v);return true;}
extern "C" int hg_plerci_menu_read(void*p,int id,int k,int64_t c,int64_t*m,float*v){try{return p&&plerci_menu(*static_cast<ReplayState*>(p),id,k,c,m,v);}catch(...){return 0;}}
extern "C" int hg_plerci_menu_recipient(void*p,int r,int rs,int t,int ts,int lane,int k,int64_t c,int64_t*m,float*v){try{if(!p||!m||rs<0||rs>1)return 0;auto&a=*static_cast<ReplayState*>(p);int64_t lm[14];double h[300],z[24];float r1[134];if(!a.reciprocal.aovl_identity(r,rs,t,ts,lane,c,lm)||lm[0]<0||lm[0]>=a.N)return 0;int id=int(lm[0]/2)*2+rs;if(id>=a.N||a.f[id]!=lm[1]||a.side[id]!=rs||(r==0&&id!=lm[0])||!plerci_menu(a,id,k,c,m,v))return 0;std::copy_n(lm,14,m+6);return 1;}catch(...){return 0;}}

// R05 original 56-coordinate observation, per native handle. No authority.
extern "C" int hg_r05_receive_enable(void*p){if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||a.r05_receive)return 0;a.r05_receive=true;return 1;}
extern "C" int64_t hg_r05_receive_count(void*p){return p?int64_t(static_cast<ReplayState*>(p)->r05_records.size()):-1;}
extern "C" int hg_r05_receive_copy(void*p,int64_t n,int cut,void*out){if(!p||n<0||(!out&&n))return 0;auto&a=*static_cast<ReplayState*>(p);if(!a.r05_receive||cut!=a.next-1||size_t(n)!=a.r05_records.size())return 0;if(n)std::memcpy(out,a.r05_records.data(),size_t(n)*sizeof(CoopRow));return 1;}

extern "C" int hg_r08_financial_enable(void*p){if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||a.r08_financial_receive)return 0;a.r08_financial_receive=true;return 1;}
extern "C" int hg_r08_financial_size(){return sizeof(R08FinancialRow);}
extern "C" int64_t hg_r08_financial_count(void*p){return p?int64_t(static_cast<ReplayState*>(p)->r08_financial_records.size()):-1;}
extern "C" int hg_r08_financial_copy(void*p,int64_t n,int cut,void*out){if(!p||n<0||(!out&&n))return 0;auto&a=*static_cast<ReplayState*>(p);if(!a.r08_financial_receive||!a.finalized||cut!=a.next-1||size_t(n)!=a.r08_financial_records.size())return 0;if(n)std::memcpy(out,a.r08_financial_records.data(),size_t(n)*sizeof(R08FinancialRow));return 1;}

extern "C" int hg_roll_first(void*p){if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);return r.dl41.live_first()==r.loss_book.live_first()?int(r.dl41.live_first()):-1;}
extern "C" int hg_roll_count(void*p){if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);return r.dl41.live_count()==r.loss_book.live_count()?int(r.dl41.live_count()):-1;}
extern "C" int hg_roll_read(void*p,int64_t*a,int64_t*b,int n){if(!p||n<0||(!a&&n)||(!b&&n))return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=hg_roll_count(p))return 0;size_t j=r.dl41.live_first();for(int i=0;i<n;++i){auto u=r.dl41.row_at(j+i);auto v=r.loss_book.signed_row(j+i);std::copy(u.begin(),u.end(),a+23LL*i);std::copy(v.begin(),v.end(),b+23LL*i);}return 1;}
extern "C" int hg_roll_stats(void*p,int64_t*out){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);out[0]=r.dl41.size();out[1]=r.dl41.live_count();out[2]=r.dl41.actual.resident();out[3]=r.dl41.max_resident;out[4]=r.loss_book.live_count();out[5]=r.loss_book.max_resident;out[6]=r.dl41.live_first();return 1;}

extern "C" int hg_roll_derived(void*p,int64_t*out){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);out[0]=r.sp43.records.resident()+r.loss_specialist.records.resident()+r.dual_on_loss.records.resident()+r.loss_on_dual.records.resident();out[1]=r.reciprocal.resident_book_context();out[2]=r.routes.resident_book_context();out[3]=r.advanced.resident_book_context();out[4]=r.reciprocal.aovl().resident_book_context();return 1;}

extern "C" int hg_source_view_stats(void*p,int64_t*out){
 if(!p||!out)return 0;out[0]=tlquote::appended;out[1]=tlquote::borrowed;out[2]=tlquote::slices;out[3]=tlquote::prefix_writes;out[4]=sizeof(Q);return 1;
}

extern "C" int hg_policy_delta_stats(void*p,int64_t*out){
 if(!p||!out)return 0;out[0]=tlv8delta::calls;out[1]=tlv8delta::commits;out[2]=tlv8delta::speculative;out[3]=tlv8delta::avoided_rows;out[4]=tlv8delta::parity_checks;out[5]=tlv8delta::released_labels;return 1;
}

extern "C" int hg_policy_stream_stats(void*p,int64_t*out){if(!p||!out)return 0;for(int k=0;k<8;k++)out[k]=tlv67delta::stats[k];return 1;}

extern "C" int hg_projection_stats(void*p,int64_t*out){if(!p||!out)return 0;for(int k=0;k<16;k++)out[k]=tlproject::stats[k];return 1;}

extern "C" int hg_h06r4r_observed_bind(void*p,H06R4RObserve cb){
 if(!p||!cb)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||a.h06r4r_observe||!a.dl41.enabled||!a.loss_book.enabled||!a.reciprocal.enabled())return 0;
 a.h06r4r_observe=cb;return 1;
}
extern "C" int64_t hg_h06r4r_observed_count(void*p){return p?static_cast<ReplayState*>(p)->h06r4r_deliveries:-1;}

extern "C" int hg_h06r4t_fill_bind(void*p,H06R4TFill cb){
 if(!p||!cb)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4r_observe||a.h06r4t_fill)return 0;
 a.h06r4t_fill=cb;return 1;
}
extern "C" int64_t hg_h06r4t_fill_count(void*p){return p?static_cast<ReplayState*>(p)->h06r4t_deliveries:-1;}

extern "C" int hg_h06r4u_bind(void*p,H06R4UObserve obs,H06R4UResolved res){
 if(!p||!obs||!res)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4t_fill||a.h06r4u_observe)return 0;
 a.h06r4u_observe=obs;a.h06r4u_resolved=res;return 1;
}
extern "C" int64_t hg_h06r4u_count(void*p,int kind){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);return kind==0?a.h06r4u_observations:kind==1?a.h06r4u_resolutions:-1;}

extern "C" int hg_h06r4w_bind(void*p,H06R4WMature cb){
 if(!p||!cb)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4u_observe||a.h06r4w_mature)return 0;
 a.h06r4w_mature=cb;return 1;
}
extern "C" int64_t hg_h06r4w_count(void*p){return p?static_cast<ReplayState*>(p)->h06r4w_deliveries:-1;}

extern "C" int hg_h06r4n_bind(void*p,H06R4NObserve cb){
 if(!p||!cb)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4w_mature||a.h06r4n_observe)return 0;
 a.h06r4n_observe=cb;return 1;
}
extern "C" int64_t hg_h06r4n_count(void*p){return p?static_cast<ReplayState*>(p)->h06r4n_deliveries:-1;}

extern "C" int hg_h06r4b_bind(void*p,H06R4BObserve obs,H06R4BResolved res){
 if(!p||!obs||!res)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4n_observe||a.h06r4b_observe)return 0;
 a.h06r4b_observe=obs;a.h06r4b_resolved=res;return 1;
}
extern "C" int hg_wu40_bind_4b(void*p,ReplayState::WU40Batch cb){
 if(!p||!cb)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.finalized||a.failed||!a.h06r4b_resolved||a.wu40_batch)return 0;
 a.wu40_batch=cb;return 1;
}
extern "C" int hg_wu40_stats(void*p,uint64_t*out){
 if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);out[0]=a.wu40_calls;out[1]=a.wu40_records;return 1;
}
extern "C" int64_t hg_h06r4b_count(void*p,int kind){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);return kind==0?a.h06r4b_events:kind==1?a.h06r4b_resolutions:-1;}

extern "C" int hg_h06r4d_enable(void*p){if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4b_observe||a.h06r4d_enabled)return 0;a.h06r4d_enabled=true;return 1;}
extern "C" int64_t hg_h06r4d_count(void*p){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);return a.h06r4d_rows.size();}
extern "C" int hg_h06r4d_copy(void*p,int32_t*out,int64_t n){if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);if(n!=int64_t(a.h06r4d_rows.size()))return 0;static_assert(sizeof(H06R4DRow)==10*sizeof(int32_t),"row layout");try{a.h06r4d_rows.read(0,n,reinterpret_cast<H06R4DRow*>(out));return 1;}catch(...){return 0;}}

extern "C" int hg_h06r4e_bind(void*p,H06R4EObserve cb){if(!p||!cb)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4d_enabled||a.h06r4e_observe)return 0;a.h06r4e_observe=cb;return 1;}
extern "C" int64_t hg_h06r4e_count(void*p,int kind){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);return kind==0?a.h06r4e_events:kind==1?a.h06r4e_rows.size():-1;}
extern "C" int hg_h06r4e_copy(void*p,int32_t*out,int64_t n){if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);if(n!=int64_t(a.h06r4e_rows.size()))return 0;static_assert(sizeof(H06R4ERow)==11*sizeof(int32_t),"row layout");try{a.h06r4e_rows.read(0,n,reinterpret_cast<H06R4ERow*>(out));return 1;}catch(...){return 0;}}

extern "C" int hg_h06r4f_enable(void*p){if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4e_observe||a.h06r4f_enabled)return 0;a.h06r4f_enabled=true;return 1;}
extern "C" int64_t hg_h06r4f_count(void*p,int kind){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);return kind==0?a.h06r4f_rows.size():kind==1?a.h06r4f_paths.size():-1;}
extern "C" int hg_h06r4f_copy(void*p,int32_t*ids,float*features,int64_t n){if(!p||!ids||!features)return 0;auto&a=*static_cast<ReplayState*>(p);if(n!=int64_t(a.h06r4f_rows.size()))return 0;try{std::array<H06R4FRow,wu35j::BLOCK> rows;for(int64_t i=0;i<n;){size_t k=std::min<int64_t>(rows.size(),n-i);a.h06r4f_rows.read(i,k,rows.data());for(size_t j=0;j<k;j++){auto&r=rows[j];std::memcpy(ids+(i+j)*15,&r,15*sizeof(int32_t));std::memcpy(features+(i+j)*29,r.x,29*sizeof(float));}i+=k;}return 1;}catch(...){return 0;}}
extern "C" int hg_h06r4f_paths(void*p,int32_t*out,int64_t n){if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);if(n!=int64_t(a.h06r4f_paths.size()))return 0;static_assert(sizeof(H06R4FPath)==10*sizeof(int32_t),"4F path ABI");try{a.h06r4f_paths.read(0,n,reinterpret_cast<H06R4FPath*>(out));return 1;}catch(...){return 0;}}

extern "C" int hg_forward_hft_bind(void*p,ForwardHft cb){
 if(!p||!cb)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||(!r.native_forward_schedule&&r.lane_mode!=1)||r.forward_hft||!r.hold.enabled()||r.mode!=2)return 0;
 r.forward_hft=cb;return 1;
}
extern "C" int64_t hg_forward_hft_count(void*p,int k){
 return p&&k>=0&&k<4?static_cast<ReplayState*>(p)->fh_count[k]:-1;
}

extern "C" int hg_forward_protection_bind(void*p,ReplayState::ForwardProtection cb){
 if(!p||!cb)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||!r.seqRoute||r.forward_protection||(!r.native_forward_schedule&&r.lane_mode!=1))return 0;
 r.forward_protection=cb;return 1;
}
extern "C" int64_t hg_forward_protection_count(void*p){return p?static_cast<ReplayState*>(p)->plerci_forecast_count:-1;}
// The original mode-1 independently settled V5 account observes the actual
// engine's issued native choice and current real quote, then provides only
// already settled episodes. It has its own balance, admissions and learners.
// It never supplies a different entry side or an oracle opportunity.
extern "C" int hg_forward_protected_pair(void*obs,void*act,int limit){
 std::lock_guard<std::mutex> lk(event_mutex);if(!obs||!act||obs==act)return 0;
 auto&o=*static_cast<ReplayState*>(obs);auto&a=*static_cast<ReplayState*>(act);
 if(o.finalized||a.finalized||o.failed||a.failed||o.lane_mode!=1||a.lane_mode!=4||!a.trail.online||!a.native_forward_schedule||o.native_forward_schedule||o.q!=a.q||o.n!=a.n||o.N!=a.N||o.next!=a.next||a.source_cursor!=o.episodes.size()||o.cursor!=a.cursor||limit<a.next||limit>a.n)return 0;
 try{
  for(int j=a.next;j<limit;++j){
   int before=a.cursor;a.advance(j+1);
   if(a.cursor!=before){
    if(a.cursor!=before+2||a.f[before]!=j||a.f[before+1]!=j)throw std::logic_error("native paired identity");
    auto*f=const_cast<int*>(o.f);f[before]=f[before+1]=j;
    const_cast<int8_t*>(o.cap31_old)[before/2]=a.cap31_chosen[before/2];
   }
   o.advance(j+1);
   if(o.cursor!=a.cursor)throw std::logic_error("native paired cursor");
   deliver(a,o,j);
  }
  return 1;
 }catch(const std::exception&e){a.failed=o.failed=true;fprintf(stderr,"forward protected pair: %s\n",e.what());return 0;}
}

// Each batch consists of genuinely received, endpoint-mature pairs in their
// native ledger identity. Original static-layout forecast source arrays.
extern "C" int hg_forward_virtual_menus(void*p,int first,int n,const int*o7,const int*j7,const int8_t*fixed,const int*oA,const int8_t*act,const int8_t*trend,const float*pred,const int*o9,const int*j9,const float*score9,const float*pred9,const uint8_t*mask9,const int*oe,const int*je,const int8_t*kind,const float*pe){
 if(!p||n<=0||first<0)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(!a.forward_hft||!a.forward_protection||first!=a.vm_frontier||first+n>a.cursor||a.next<=0||a.finalized||a.failed)return 0;
 try{
  
  for(int k=0;k<n;++k){
   int id=first+k;if(a.q[a.next-1].t<=a.q[a.f[id]].t+CUT)return 0;
   auto valid=[&](int j){return j>a.f[id]&&j<a.next&&a.q[j].t-a.q[a.f[id]].t<CUT;};
   for(int h=o7[k];h<o7[k+1];++h){
    if(!valid(j7[h])||oA[h+1]-oA[h]<0||oA[h+1]-oA[h]>71)return 0;
    ReplayState::VirtualHftMenu r{};r.j=j7[h];r.row=a.vm_rows7++;r.n=oA[h+1]-oA[h];r.trend=trend[h];r.actions.fill(-1);
    std::copy_n(fixed+4LL*h,4,r.fixed.data());std::copy_n(act+oA[h],r.n,r.actions.data());std::copy_n(pred+3LL*oA[h],3*r.n,r.values.data());a.vm7[id].push_back(r);++a.vm_resident_rows;
   }
   for(int h=o9[k];h<o9[k+1];++h){
    if(!valid(j9[h]))return 0;ReplayState::VirtualHftMenu r{};r.j=j9[h];r.row=a.vm_rows9++;r.n=13;r.fixed.fill(-1);r.actions.fill(-1);
    for(int k0=0;k0<13;++k0){r.actions[k0]=k0;r.values[3*k0]=score9[13LL*h+k0];r.values[3*k0+1]=pred9[13LL*h+k0];r.values[3*k0+2]=mask9[13LL*h+k0];}a.vm9[id].push_back(r);++a.vm_resident_rows;
   }
   for(int h=oe[k];h<oe[k+1];++h){if(!valid(je[h]))return 0;ReplayState::VirtualPlerciMenu r{};r.j=je[h];r.row=a.vm_rowsE++;r.kind=kind[h];std::copy_n(pe+65LL*h,65,r.values.data());a.vmE[id].push_back(r);++a.vm_resident_rows;}
  }
  a.vm_frontier+=n;
  a.vm_peak_rows=std::max(a.vm_peak_rows,a.vm_resident_rows);
  int64_t bytes=0;
  for(const auto& x:a.vm7)bytes+=x.second.capacity()*sizeof(ReplayState::VirtualHftMenu);
  for(const auto& x:a.vm9)bytes+=x.second.capacity()*sizeof(ReplayState::VirtualHftMenu);
  for(const auto& x:a.vmE)bytes+=x.second.capacity()*sizeof(ReplayState::VirtualPlerciMenu);
  a.vm_peak_bytes=std::max(a.vm_peak_bytes,bytes);
  return 1;
 }catch(...){return 0;}
}
extern "C" int hg_forward_virtual_menu_stat(void*p,int k){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);switch(k){case 0:return a.vm_frontier;case 1:return a.vm_rows7;case 2:return a.vm_rows9;case 3:return a.vm_rowsE;default:return -1;}}

extern "C" int hg_bl_count(void*p){return p?int(static_cast<ReplayState*>(p)->baseline_trades.size()):-1;}
extern "C" int hg_bl_copy(void*p,int start,int count,int64_t*out){if(!p||start<0||count<0||(!out&&count))return 0;auto&a=*static_cast<ReplayState*>(p);if(size_t(start)+count>a.baseline_trades.size())return 0;static_assert(sizeof(ReplayState::BaselineTrade)==12*sizeof(int64_t));if(count)std::memcpy(out,a.baseline_trades.data()+start,count*sizeof(ReplayState::BaselineTrade));return 1;}
extern "C" int hg_bl_state(void*p,double*out){if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);std::memcpy(out,&a.st,sizeof(State));return 1;}

extern "C" int hg_bl_pair_grow(void*obs,void*act,int n,const int*ff,const int8_t*ss,const int*off,const float*score,const int8_t*old,const float*ep,const float*entry){
 std::lock_guard<std::mutex> lock(event_mutex);
 if(!obs||!act||!ff||!ss||!off||!score||!old||!ep||!entry||n<=0||n%2)return 0;
 auto&o=*static_cast<ReplayState*>(obs);auto&a=*static_cast<ReplayState*>(act);
 if(o.failed||a.failed||o.finalized||a.finalized||o.native_forward_schedule||!a.native_forward_schedule||o.cursor!=a.cursor||o.next!=a.next||n!=a.N||n<o.N||o.q!=a.q||o.n!=a.n||o.lane_mode!=1||a.lane_mode!=4||o.cap31_cond||o.cap31_mode)return 0;
 try{
  for(int k=0;k<o.cursor;k++)if(ff[k]!=a.f[k]||ss[k]!=a.side[k])return 0;
  for(int k=o.cursor;k<n;k++)if(ff[k]!=a.n||ss[k]!=k%2)return 0;
  int oldN=o.N;o.receipt.resize(size_t(n)*COLS);for(int k=oldN;k<n;k++)std::fill_n(o.receipt.data()+size_t(k)*COLS+1,4,-1);
  o.cap31_chosen.resize(n/2,-1);o.cap31_trace.resize(12LL*(n/2));
  o.f=ff;o.side=ss;o.off7=o.off9=o.offE=off;o.cap31_old=old;o.cap31_scores=score;o.N=n;
  {ReplayState::Activation active(o);entry_util=ep;hgtrail::entry=entry;hgtrail::entry_n=n;}
  {ReplayState::Activation active(a);entry_util=ep;hgtrail::entry=entry;hgtrail::entry_n=n;}
  return 1;
 }catch(const std::exception&e){o.failed=a.failed=true;fprintf(stderr,"paired storage grow: %s\n",e.what());return 0;}
}

// Observer commits before calling this function. Native identities and
// cumulative counters remain unchanged; only expired immutable menu rows go.
extern "C" int hg_forward_virtual_menu_expire(void*p,int cutoff){
 if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next<=0||cutoff!=a.next-1||a.failed||a.finalized)return 0;
 const int64_t oldest=a.q[cutoff].t-120000;
 auto remove=[&](auto& map,int id){auto i=map.find(id);if(i!=map.end()){int64_t n=i->second.size();a.vm_retired_rows+=n;a.vm_resident_rows-=n;map.erase(i);}};
 while(a.vm_retired_frontier<a.vm_frontier){
  int id=a.vm_retired_frontier;if(a.q[a.f[id]].t>=oldest)break;
  remove(a.vm7,id);remove(a.vm9,id);remove(a.vmE,id);++a.vm_retired_frontier;
 }
 return a.vm_resident_rows+a.vm_retired_rows==int64_t(a.vm_rows7)+a.vm_rows9+a.vm_rowsE;
}
extern "C" int hg_forward_virtual_menu_memory(void*p,int64_t*out){
 if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);
 out[0]=a.vm_frontier;out[1]=a.vm_retired_frontier;out[2]=a.vm_resident_rows;out[3]=a.vm_retired_rows;
 out[4]=a.vm_peak_rows;out[5]=a.vm_peak_bytes;out[6]=a.vm7.size()+a.vm9.size()+a.vmE.size();
 return 1;
}

// Native batch verifier: invoke the original individual recipient ABI,
// including strict rejection at its exact maturity boundary. Compare each
// immutable source record and recipient identity against the original source
// delivered to Python. Do not aggregate or suppress any independent record.
extern "C" int hg_verify_recipient_batch(void*p,int fam,int r,int rs,int t,int ts,int lane,int64_t cut,const int64_t*ident,int n,const uint64_t*rows){
 if(!p||!ident||!rows||n<=0||fam<0||fam>=5)return 0;
 using Fn=int(*)(void*,int,int,int,int,int,int,int64_t,int64_t*,double*);
 static const Fn fns[]={hg_hft_lifecycle_recipient,hg_plerci_recipient,hg_trail_received_recipient,hg_watchdog_received_recipient,hg_r03_received_recipient};
 static const int mw[]={13,12,24,18,24},vw[]={5,60,128,8,12},ready[]={11,9,7,5,5};
 auto fn=fns[fam];int64_t out[38];double values[128];
 for(int i=0;i<n;++i){
  const auto* rec=rows+3LL*i;
  if(rec[0]>uint64_t(INT32_MAX)||!rec[1]||!rec[2])return -(i+1);
  int row=int(rec[0]);const auto*m=reinterpret_cast<const int64_t*>(uintptr_t(rec[1]));const auto*v=reinterpret_cast<const double*>(uintptr_t(rec[2]));
  if(!fn(p,r,rs,t,ts,lane,row,cut,out,values))return -(i+1);
  for(int j=0;j<mw[fam];++j)if(out[j]!=m[j])return -(i+1);
  for(int j=0;j<14;++j)if(out[mw[fam]+j]!=ident[j])return -(i+1);
  for(int j=0;j<vw[fam];++j)if(values[j]!=v[j])return -(i+1);
  int64_t early=std::max(std::max(ident[5],ident[10]),m[ready[fam]]);
  if(fn(p,r,rs,t,ts,lane,row,early,out,values))return -(i+1);
 }
 return 1;
}
// Appended to the qualified native engine translation unit. No trading writes.
// ABI is fixed-width scalar values, no pointers or platform struct dumps.
extern "C" int hg_recovery_boundary_v1(void* p,int64_t* header,int64_t* pos,double* account,int capacity){
 if(!p||!header||!pos||!account||capacity<1)return 0;
 std::lock_guard<std::mutex> lock(event_mutex);
 auto& r=*static_cast<ReplayState*>(p);
 if(r.failed||r.next<1||r.next>r.n||r.open.size()>size_t(capacity))return 0;
 const Q& q=r.q[r.next-1];
 const int64_t h[]={1,r.next,int64_t(r.open.size()),q.t,q.b,q.a,r.N,r.start_j};
 std::copy(h,h+8,header);
 std::memcpy(account,&r.st,sizeof(State));
 for(size_t k=0;k<r.open.size();++k){
  const auto& a=r.open[k];const Q& f=r.q[a.f];
  const int64_t v[]={a.i,a.f,a.s,a.units,f.t,a.s?f.b:f.a,a.phase,a.order.ord,a.order.t,a.due,a.session_flatten,a.act7,a.act9,a.target,a.floor,a.hi,a.lo,a.peak_j,a.protect,a.hold_anchor};
  std::copy(v,v+20,pos+k*20);
 }
 return 1;
}
// WU27 wire format: canonical little-endian scalars; no padding, addresses,
// compiler object representations, historical by-id vector, or callback pointers.
#include <type_traits>
#include <cstdint>
#include <cstring>
#include <limits>
#include <set>
namespace wu27 {
constexpr uint64_t MAX_BYTES=32ULL*1024*1024;
static_assert(sizeof(size_t)==8 && sizeof(int)==4 && sizeof(float)==4 && sizeof(double)==8,"qualified 64-bit scalar ABI");
static_assert(std::numeric_limits<float>::is_iec559&&std::numeric_limits<double>::is_iec559,"IEEE754 required");
template<bool Read> struct Archive {
 static constexpr bool reading=Read;
 size_t max_slots; const uint8_t* in=nullptr;size_t length=0,cursor=0;std::vector<uint8_t> bytes;
 explicit Archive(size_t cap,const uint8_t* src=nullptr,size_t len=0):max_slots(cap),in(src),length(len){}
 void block(uint8_t* p,size_t n){
  if constexpr(Read){if(n>length-cursor)throw std::runtime_error("truncated state");std::memcpy(p,in+cursor,n);cursor+=n;}
  else{if(n>MAX_BYTES-bytes.size())throw std::runtime_error("state byte bound");bytes.insert(bytes.end(),p,p+n);}
 }
 template<class U> void unsigned_value(U& v){uint8_t b[sizeof(U)]{};
  if constexpr(!Read)for(size_t i=0;i<sizeof(U);i++)b[i]=uint8_t(v>>(8*i));
  block(b,sizeof(U));if constexpr(Read){v=0;for(size_t i=0;i<sizeof(U);i++)v|=U(b[i])<<(8*i);}
 }
 template<class T> void item(T& t){
  if constexpr(std::is_same_v<T,bool>){uint8_t v=t?1:0;unsigned_value(v);if(v>1)throw std::runtime_error("invalid bool");if constexpr(Read)t=v!=0;}
  else if constexpr(std::is_integral_v<T>){using U=std::make_unsigned_t<T>;U b=0;if constexpr(!Read)std::memcpy(&b,&t,sizeof(T));unsigned_value(b);if constexpr(Read)std::memcpy(&t,&b,sizeof(T));}
  else if constexpr(std::is_floating_point_v<T>){using U=std::conditional_t<sizeof(T)==4,uint32_t,uint64_t>;U b=0;if constexpr(!Read)std::memcpy(&b,&t,sizeof(T));unsigned_value(b);if constexpr(Read)std::memcpy(&t,&b,sizeof(T));}
  else fields(*this,t);
 }
 template<class... T> void operator()(T&... t){(item(t),...);}
 size_t count(size_t n){uint64_t x=n;item(x);if(x>MAX_BYTES|| (Read&&x>length-cursor))throw std::runtime_error("collection size bound");return size_t(x);}
};
template<class A,class T,size_t N> void fields(A&a,std::array<T,N>&s){for(auto&x:s)a(x);}
template<class A,class T,size_t N> void fields(A&a,T(&s)[N]){for(auto&x:s)a(x);}
template<class A,class T,class U> void fields(A&a,std::pair<T,U>&s){a(s.first,s.second);}
template<class A,class T,class Alloc> void fields(A&a,std::vector<T,Alloc>&s){auto n=a.count(s.size());if constexpr(A::reading)s.resize(n);for(auto&x:s)a(x);}
template<class A,class T,class Alloc> void fields(A&a,std::deque<T,Alloc>&s){auto n=a.count(s.size());if constexpr(A::reading)s.resize(n);for(auto&x:s)a(x);}
template<class A,class K,class T> void fields(A&a,std::map<K,T>&s){auto n=a.count(s.size());if constexpr(A::reading){s.clear();for(size_t i=0;i<n;i++){K k{};T v{};a(k,v);if(!s.emplace(k,std::move(v)).second)throw std::runtime_error("duplicate map key");}}else for(auto&kv:s){K k=kv.first;a(k,kv.second);}}
template<class A,class T> void fields(A&a,std::set<T>&s){auto n=a.count(s.size());if constexpr(A::reading){s.clear();for(size_t i=0;i<n;i++){T v{};a(v);if(!s.insert(v).second)throw std::runtime_error("duplicate set key");}}else for(auto x:s)a(x);}
template<class A,class T> auto fields(A&a,T&s)->decltype(s.wu27_state(a),void()){s.wu27_state(a);}
#define WU27_FIELDS(Type,...) template<class A> void fields(A&a,Type&x){a(__VA_ARGS__);}
WU27_FIELDS(hg49::Run,x.start,x.floor,x.longest,x.runs,x.first,x.best)
WU27_FIELDS(hg49::Executable,x.request,x.request_ms,x.settle,x.cash)
WU27_FIELDS(hg41::Actual,x.id,x.fill,x.ms,x.side,x.units,x.bid,x.ask,x.settle,x.settle_ms,x.unit_cash,x.total_cash)
WU27_FIELDS(hg41::Virtual,x.id,x.fill,x.ms,x.units,x.bid,x.ask,x.mature,x.mature_ms,x.gap,x.peak,x.exit,x.strict_peak,x.strict_exit,x.covered,x.strict_covered,x.early_mature,x.early_covered,x.early_peak,x.early_exit,x.first_positive,x.persistence,x.executable)
WU27_FIELDS(hg43::Context,x.g,x.a,x.group,x.original,x.valid,x.recent_cash)
WU27_FIELDS(hg3::Moments,x.weight,x.teacher_sum,x.receiver_sum,x.teacher_sq,x.receiver_sq,x.cross,x.signs,x.unique,x.latency_weight,x.latency_teacher,x.latency_receiver,x.latency_cross,x.persistence_teacher,x.persistence_receiver,x.teacher_total,x.receiver_total,x.count,x.latest)
WU27_FIELDS(hg3::Forecast,x.w,x.sum,x.square,x.latest)
WU27_FIELDS(hg3::Calibration,x.weight,x.sum_forecast,x.sum_outcome,x.forecast_sq,x.outcome_sq,x.cross,x.squared_error,x.count,x.latest)
WU27_FIELDS(hg3::Relationship,x.teacher,x.recipient,x.pair,x.window_count,x.cases,x.calibration)
WU27_FIELDS(hg3::EntryEvidence,x.ordinal,x.time,x.fit_end,x.state,x.input,x.output,x.group,x.valid,x.advice,x.trace)
WU27_FIELDS(hg3::ContextRecord,x.context,x.clocks,x.ordinal,x.time,x.published,x.entry)
WU27_FIELDS(hgobserved::Path,x.ready,x.duration,x.reason,x.raw,x.payload,x.cols,x.basis)
WU27_FIELDS(hgaovl::V4Horizon,x.h15,x.h30,x.a15,x.a30)
WU27_FIELDS(hgaovl::Record,x.observed,x.id,x.fill,x.decision,x.actual_ready,x.path_ready,x.grade_ready,x.actual_side,x.units,x.actual_cash,x.path,x.strict_profit,x.strict_loss,x.strict_valid,x.meta,x.grade,x.raw_valid,x.r1_label_ready,x.r1_label,x.r1_meta,x.r1_valid,x.exec,x.exits,x.exec_ready,x.v4path)
WU27_FIELDS(hgtrail::Context,x.x,x.group,x.side)
WU27_FIELDS(hgtrail::Episode,x.i,x.f,x.s,x.group,x.anchor,x.end,x.units,x.mark,x.peak,x.minmark,x.giveback,x.net,x.time,x.ctx,x.request,x.request_time,x.research_trigger)
WU27_FIELDS(hgtrail::Visit,x.used,x.e)
WU27_FIELDS(hgtrail::Track,x.visits,x.floor,x.last_j,x.last_group,x.last_t,x.triggered,x.policy_route,x.first_commit,x.policy_start)
WU27_FIELDS(Order,x.ord,x.t)
WU27_FIELDS(Position,x.native_plerci_seen,x.native_plerci_first,x.native_plerci_relmark,x.native_plerci_reclaimed,x.trailing,x.coop_bin,x.coop_phase,x.coop_h7,x.coop_h9,x.coop_pe,x.coop_h7ord,x.coop_h7score,x.coop_h7prob,x.coop_h7adj,x.coop_h7bonus,x.coop_h9score,x.coop_e_gain,x.coop_e_benefit,x.coop_e_util,x.coop_e_adv,x.coop_e_rho,x.coop_e_seq,x.coop_cu,x.coop_cb,x.coop_cg,x.coop_eord,x.coop_cord,x.coop_kind,x.i,x.f,x.s,x.units,x.phase,x.act7,x.act9,x.row7,x.rowE,x.anchor,x.mark9,x.age9,x.sh,x.target,x.floor,x.due,x.session_flatten,x.order,x.gap,x.forced,x.pred,x.margin,x.tail95,x.tailmark,x.tailvalid,x.protect,x.protect_kind,x.protect_mark,x.protect_age,x.protect_shadow,x.protect_close,x.protect_hold,x.hi,x.lo,x.peak_j,x.cliff_shadow,x.seen,x.prev_mark,x.hold_anchor,x.hold_act,x.hold_trend,x.hold_mark,x.hold_reached,x.prev_valid,x.override_seen,x.block_until)
WU27_FIELDS(State,x.bal,x.peak,x.min_eq,x.max_dd,x.max_dd_pct,x.min_bal,x.min_free,x.min_level,x.max_margin,x.max_open,x.quote_count)
#undef WU27_FIELDS
}
// Rehydrate bounded cooperative components, not the entire ReplayState.
// No callback pointer or raw process address is written into the snapshot.
namespace wu27 {
using Slot=hg41::TimedSlots<hg43::Context>;
struct SpecialistState{
 int mode=0;Slot records;
 template<class A> void wu27_state(A&a){a(mode,records);}
};
struct Slice{
 uint64_t magic=0x313043504d4f4354ULL;uint32_t version=1;
 int64_t next=-1,utc=-1,bid=0,ask=0,native_rows=0;
 State account{};std::vector<Position> open;
 hg41::Ledger dual;maxloss::Ledger loss;
 std::array<SpecialistState,4> specialists;
 hg3::Framework::WU27Cooperation cooperative;
 template<class A> void wu27_state(A&a){
  a(magic,version,next,utc,bid,ask,native_rows,account,open,dual,loss,specialists,cooperative);
  if(magic!=0x313043504d4f4354ULL||version!=1||next<1||native_rows<0||size_t(native_rows)!=a.max_slots||ask<bid||open.size()>1)throw std::runtime_error("component schema or frontier");
  if(dual.enabled && (dual.last!=next-1||dual.last_ms!=utc))throw std::runtime_error("dual frontier");
  if(loss.enabled && (loss.last!=next-1||loss.last_ms!=utc))throw std::runtime_error("loss frontier");
  for(auto&p:open)if(p.i<0||p.i>=native_rows||p.f<0||p.f>=next||p.units<1||p.s<0||p.s>1)throw std::runtime_error("invalid open position");
 }
};
inline std::array<hg43::Specialist*,4> specialists(ReplayState&r){return {&r.sp43,&r.loss_specialist,&r.dual_on_loss,&r.loss_on_dual};}
inline std::vector<uint8_t> pack_live(ReplayState&r,int64_t*out){
 if(r.failed||r.finalized||r.next<1||r.next>r.n||r.open.size()>1)throw std::runtime_error("invalid component boundary");
 // Encode live fields in the same order as Slice, without copying the
 // growing by_id vector or any historical report buffers.
 uint64_t magic=0x313043504d4f4354ULL;uint32_t version=1;
 const auto&q=r.q[r.next-1];int64_t next=r.next,utc=q.t,bid=q.b,ask=q.a,native_rows=r.N;
 Archive<false>a(size_t(r.N));
 a(magic,version,next,utc,bid,ask,native_rows,r.st,r.open,r.dl41,r.loss_book);
 auto sp=specialists(r);for(auto*p:sp)a(p->mode,p->records);
 auto c=r.reciprocal.wu27_capture();a(c);
 if(out){const int64_t v[]={next,int64_t(r.open.size()),int64_t(r.dl41.actual.resident()),int64_t(r.dl41.perfect.resident()),int64_t(r.loss_book.live_count()),
 int64_t(sp[0]->records.resident()),int64_t(sp[1]->records.resident()),int64_t(sp[2]->records.resident()),int64_t(sp[3]->records.resident()),
 int64_t(c.contexts.resident()),int64_t(c.source.records.resident()),int64_t(a.bytes.size()),native_rows};std::copy(v,v+13,out);}
 return std::move(a.bytes);
}
inline std::vector<uint8_t> pack(Slice&s){Archive<false>a(size_t(s.native_rows));a(s);return std::move(a.bytes);}
inline std::unique_ptr<Slice> unpack(const uint8_t* data,size_t len,size_t cap){
 if(!data||!len||len>MAX_BYTES||cap>100000000ULL)throw std::runtime_error("component input bound");
 auto s=std::make_unique<Slice>();Archive<true>a(cap,data,len);a(*s);
 if(a.cursor!=len)throw std::runtime_error("unexpected state suffix");
 return s;
}
inline void stats(Slice&s,int64_t* out,size_t bytes){
 if(!out)return;
 const int64_t v[]={s.next,int64_t(s.open.size()),int64_t(s.dual.actual.resident()),int64_t(s.dual.perfect.resident()),int64_t(s.loss.live_count()),
 int64_t(s.specialists[0].records.resident()),int64_t(s.specialists[1].records.resident()),int64_t(s.specialists[2].records.resident()),int64_t(s.specialists[3].records.resident()),
 int64_t(s.cooperative.contexts.resident()),int64_t(s.cooperative.source.records.resident()),int64_t(bytes),s.native_rows};
 std::copy(v,v+13,out);
}
}
// Positive byte length on success; negative if invalid/error. No engine writes.
extern "C" int64_t hg_wu27_component_export(void*p,uint8_t*out,uint64_t cap,int64_t*stats){
 try{if(!p)return -1;std::lock_guard<std::mutex> lock(event_mutex);auto&r=*static_cast<ReplayState*>(p);
 auto b=wu27::pack_live(r,stats);
 if(out){if(cap!=b.size())return -2;std::copy(b.begin(),b.end(),out);}return int64_t(b.size());}
 catch(...){return -3;}
}
// Decode in a new process with no quote tape, engine, models or callbacks.
extern "C" int hg_wu27_component_verify(const uint8_t*data,uint64_t len,uint64_t slots,int64_t*stats){
 try{auto s=wu27::unpack(data,len,slots);auto b=wu27::pack(*s);
 if(b.size()!=len||!std::equal(b.begin(),b.end(),data))return 0;wu27::stats(*s,stats,len);return 1;}
 catch(...){return 0;}
}
// Restore ONLY this component group at an independently established matching
// native frontier. The remainder of the runtime is NOT restored by this ABI.
extern "C" int hg_wu27_component_restore(void*p,const uint8_t*data,uint64_t len){
 try{if(!p)return 0;std::lock_guard<std::mutex> lock(event_mutex);auto&r=*static_cast<ReplayState*>(p);
 if(r.failed||r.finalized||r.next<1||r.next>r.n)return 0;
 auto s=wu27::unpack(data,len,r.N);const auto&q=r.q[r.next-1];
 if(s->next!=r.next||s->utc!=q.t||s->bid!=q.b||s->ask!=q.a||s->open.size()!=r.open.size()||s->dual.by_id.size()!=r.dl41.by_id.size()||s->loss.size()!=r.loss_book.size()||s->dual.size()!=r.dl41.size()||s->dual.enabled!=r.dl41.enabled||s->loss.enabled!=r.loss_book.enabled)return 0;
 auto sp=wu27::specialists(r);
 for(size_t i=0;i<sp.size();i++)if(s->specialists[i].mode!=sp[i]->mode||s->specialists[i].records.size()!=sp[i]->records.size())return 0;
 for(size_t i=0;i<s->open.size();i++)if(s->open[i].i!=r.open[i].i||s->open[i].f!=r.open[i].f||s->open[i].s!=r.open[i].s||s->open[i].units!=r.open[i].units)return 0;
 if(s->cooperative.contexts.size()!=r.reciprocal.wu27_capture().contexts.size())return 0;
 auto canonical=wu27::pack(*s);if(canonical.size()!=len||!std::equal(canonical.begin(),canonical.end(),data))return 0;
 // All checks and allocations complete before replacement. The incoming
 // ledgers/contexts/positions own new containers, not views of old objects.
 r.st=s->account;r.open=std::move(s->open);r.dl41=std::move(s->dual);r.loss_book=std::move(s->loss);
 for(size_t i=0;i<sp.size();i++)sp[i]->records=std::move(s->specialists[i].records);
 r.reciprocal.wu27_restore(std::move(s->cooperative));return 1;}
 catch(...){return 0;}
}
// Independent ledger-only continuation. Input events are already-observed
// execution acknowledgements (engineering simulation here), NOT predictions.
// It never receives the pre-checkpoint quote prefix, the engine or callbacks.
extern "C" int hg_wu27_ledger_continue(const uint8_t*initial,uint64_t initial_len,
 const Q* suffix,uint64_t count,const int64_t* events,uint64_t n_events,
 const uint8_t* terminal,uint64_t terminal_len,uint64_t slots,int64_t*out){
 try{
  if(!suffix||!count||count>100000000ULL||(!events&&n_events)||n_events>2*count||!out)return 0;
  static_assert(sizeof(Q)==16,"received quote representation");
  auto s=wu27::unpack(initial,initial_len,slots);if(!s->dual.enabled||!s->loss.enabled)return 0;
  const int64_t start=s->next;size_t cursor=0;int64_t fills=0,settles=0;
  for(size_t k=0;k<count;k++){
   int64_t j=start+int64_t(k);const Q&q=suffix[k];
   s->dual.quote(int(j),q.t,q.b,q.a);s->loss.quote(int(j),q.t,q.b,q.a);
   int previous=-1;
   while(cursor<n_events&&events[6*cursor]==j){
    const int64_t*e=events+6*cursor++;
    int kind=int(e[1]),id=int(e[2]),side=int(e[3]),units=int(e[4]),net=int(e[5]);
    if(kind<previous||kind<0||kind>1||id<0||uint64_t(id)>=slots||side<0||side>1||units<1)return 0;
    previous=kind;
    if(kind==0){s->dual.settle(id,int(j),q.t,net);s->loss.settle(id,int(j),q.t,net);++settles;}
    else{s->dual.fill(id,int(j),q.t,q.b,q.a,side,units);s->loss.fill(id,int(j),q.t,q.b,q.a,side,units);++fills;}
   }
   if(cursor<n_events&&events[6*cursor]<j)return 0;
  }
  if(cursor!=n_events)return 0;
  // Only after the continuation, independently decode the terminal witness.
  auto target=wu27::unpack(terminal,terminal_len,slots);
  if(target->next!=start+int64_t(count)||target->utc!=suffix[count-1].t||target->bid!=suffix[count-1].b||target->ask!=suffix[count-1].a)return 0;
  wu27::Archive<false>a(slots),b(slots);a(s->dual,s->loss);b(target->dual,target->loss);
  const bool exact=a.bytes==b.bytes;
  const int64_t v[]={start,int64_t(count),fills,settles,int64_t(s->dual.actual.resident()),int64_t(s->loss.live_count()),int64_t(a.bytes.size()),exact};
  std::copy(v,v+8,out);return exact?1:0;
 }catch(...){return 0;}
}
// WU28: canonical lifecycle state, preserving independent side-specific learners.
// Historical diagnostic rows, frozen model assets and pointer bindings are not serialized.
namespace wu27 {
#define WU28_FIELDS(T,...) template<class A> void fields(A&a,T&x){a(__VA_ARGS__);}
WU28_FIELDS(H7Record,x.action,x.mark,x.age,x.trend,x.cash,x.success,x.t)
WU28_FIELDS(H7Pending,x.f,x.s,x.anchor,x.action,x.trend,x.mark,x.net,x.closed,x.reached)
WU28_FIELDS(Rec,x.t,x.act,x.mark,x.age,x.value)
WU28_FIELDS(Alt,x.act,x.target,x.floor,x.order,x.done,x.val)
WU28_FIELDS(Shadow,x.i,x.f,x.s,x.anchor,x.mark,x.age,x.due,x.gap,x.actual_done,x.actual,x.alt)
WU28_FIELDS(ProtectShadow,x.s,x.f,x.kind,x.mark,x.age,x.due,x.deadline,x.gap,x.actual_done,x.alt_done,x.actual,x.alt)
WU28_FIELDS(CliffRecord,x.t,x.side,x.role,x.reserve,x.mark,x.age,x.value)
WU28_FIELDS(CliffShadow,x.f,x.s,x.role,x.anchor,x.reserve,x.mark,x.age,x.due,x.deadline,x.gap,x.actual_done,x.alt_done,x.actual,x.alt)
WU28_FIELDS(hgtrail::Pending,x.a,x.c,x.maturity,x.paired,x.mature_time,x.unresolved)
WU28_FIELDS(hgtrail::PathValues,x.net,x.loss,x.worst,x.wait_net,x.wait_loss,x.wait_worst,x.valid)
WU28_FIELDS(hgtrail::Sample,x.e,x.relative,x.path,x.prior)
WU28_FIELDS(hgtrail::Book,x.cells)
WU28_FIELDS(hgtrail::PairMoment,x.mass,x.mass2,x.aa,x.cc,x.ac,x.t)
WU28_FIELDS(hgtrail::Reliability,x.cell)
WU28_FIELDS(policy_lifecycle::Moment,x.n,x.sum,x.sq,x.t)
WU28_FIELDS(policy_lifecycle::Book,x.cells)
WU28_FIELDS(policy_lifecycle::Pending,x.actual,x.route)
#undef WU28_FIELDS
}
namespace wu28 {
// Keep stable indices without copying completed shadow history.
template<class T> struct LiveSlots {
 uint64_t total=0; std::vector<int> active; std::vector<std::pair<int,T>> rows;
 template<class A> void wu27_state(A&a){a(total,active,rows);if(rows.size()>total||active.size()>rows.size())throw std::runtime_error("shadow bounds");int prior=-1;for(auto&v:rows){if(v.first<=prior||uint64_t(v.first)>=total)throw std::runtime_error("shadow index");prior=v.first;}std::set<int> ids;for(int i:active){auto it=std::lower_bound(rows.begin(),rows.end(),i,[](const auto&v,int k){return v.first<k;});if(it==rows.end()||it->first!=i||!ids.insert(i).second)throw std::runtime_error("active shadow index");}}
 static LiveSlots capture(const std::vector<T>&all,const std::vector<int>&active,int ref){LiveSlots s;s.total=all.size();s.active=active;std::set<int> ids(active.begin(),active.end());if(ref>=0)ids.insert(ref);for(int i:ids)s.rows.emplace_back(i,all.at(i));return s;}
 bool matches(const std::vector<T>&all,const std::vector<int>&act,int ref)const{if(total!=all.size()||active!=act)return false;std::set<int> ids(act.begin(),act.end());if(ref>=0)ids.insert(ref);if(ids.size()!=rows.size())return false;auto it=ids.begin();for(auto&v:rows)if(v.first!=*it++)return false;return true;}
 void apply(std::vector<T>&all,std::vector<int>&act){for(auto&v:rows)all[v.first]=std::move(v.second);act=std::move(active);}
};
struct Slice{
 uint64_t magic=0x31385043564c4c54ULL;uint32_t version=1;int64_t next=-1,utc=-1,bid=0,ask=0,native_rows=0,open_id=-1,open_fill=-1;int hold_mode=0,trail_mode=0,trail_variant=0,policy_n=0,shadow_n=0;bool hold_bound=false,trail_bound=false,policy_ready=false; 
 LiveSlots<Shadow> shadow;LiveSlots<CliffShadow> cliff;LiveSlots<ProtectShadow> protect;
 std::array<int64_t,8> hold_stats{};std::array<int64_t,24> trail_stats{};std::array<int64_t,12> policy_stats{};
 std::decay_t<decltype(std::declval<ReplayState&>().actual)> r_actual{};
 std::decay_t<decltype(std::declval<ReplayState&>().correct)> r_correct{};
 std::decay_t<decltype(std::declval<ReplayState&>().pend_actual)> r_pend_actual{};
 std::decay_t<decltype(std::declval<ReplayState&>().pend_correct)> r_pend_correct{};
 std::decay_t<decltype(std::declval<ReplayState&>().protection_floor)> r_protection_floor{};
 std::decay_t<decltype(std::declval<ReplayState&>().episode_debt)> r_episode_debt{};
 std::decay_t<decltype(std::declval<ReplayState&>().episode_started)> r_episode_started{};
 std::decay_t<decltype(std::declval<ReplayState&>().ca)> r_ca{};
 std::decay_t<decltype(std::declval<ReplayState&>().cc)> r_cc{};
 std::decay_t<decltype(std::declval<ReplayState&>().pend_ca)> r_pend_ca{};
 std::decay_t<decltype(std::declval<ReplayState&>().pend_cc)> r_pend_cc{};
 std::decay_t<decltype(std::declval<ReplayState&>().pending_debt)> r_pending_debt{};
 std::decay_t<decltype(std::declval<ReplayState&>().prot_actual)> r_prot_actual{};
 std::decay_t<decltype(std::declval<ReplayState&>().prot_correct)> r_prot_correct{};
 std::decay_t<decltype(std::declval<ReplayState&>().pa)> r_pa{};
 std::decay_t<decltype(std::declval<ReplayState&>().pc)> r_pc{};
 std::decay_t<decltype(std::declval<ReplayState&>().attempts)> r_attempts{};
 std::decay_t<decltype(std::declval<ReplayState&>().hold.actual)> r_hold_actual{};
 std::decay_t<decltype(std::declval<ReplayState&>().hold.correct)> r_hold_correct{};
 std::decay_t<decltype(std::declval<ReplayState&>().hold.pa)> r_hold_pa{};
 std::decay_t<decltype(std::declval<ReplayState&>().hold.pc)> r_hold_pc{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.actual)> r_trail_actual{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.correct)> r_trail_correct{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.regret)> r_trail_regret{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.reliability)> r_trail_reliability{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.waiting)> r_trail_waiting{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.shadow_order)> r_trail_shadow_order{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.cursor)> r_trail_cursor{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.initialized)> r_trail_initialized{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.online)> r_trail_online{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.incoming)> r_trail_incoming{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.observed)> r_trail_observed{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.expiry)> r_trail_expiry{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.ingested)> r_trail_ingested{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.published)> r_trail_published{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.actual)> r_trail_policy_actual{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.corrective)> r_trail_policy_corrective{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.order)> r_trail_policy_order{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.episode_weight)> r_trail_policy_episode_weight{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.cursor)> r_trail_policy_cursor{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.init)> r_trail_policy_init{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.pending)> r_trail_policy_pending{};
 template<class A> void wu27_state(A&a){a(magic,version,next,utc,bid,ask,native_rows,open_id,open_fill,hold_mode,trail_mode,trail_variant,policy_n,shadow_n,hold_bound,trail_bound,policy_ready,shadow,cliff,protect,hold_stats,trail_stats,policy_stats,
r_actual,r_correct,r_pend_actual,r_pend_correct,r_protection_floor,r_episode_debt,r_episode_started,r_ca,r_cc,r_pend_ca,r_pend_cc,r_pending_debt,r_prot_actual,r_prot_correct,r_pa,r_pc,r_attempts,r_hold_actual,r_hold_correct,r_hold_pa,r_hold_pc,r_trail_actual,r_trail_correct,r_trail_regret,r_trail_reliability,r_trail_waiting,r_trail_shadow_order,r_trail_cursor,r_trail_initialized,r_trail_online,r_trail_incoming,r_trail_observed,r_trail_expiry,r_trail_ingested,r_trail_published,r_trail_policy_actual,r_trail_policy_corrective,r_trail_policy_order,r_trail_policy_episode_weight,r_trail_policy_cursor,r_trail_policy_init,r_trail_policy_pending);if(magic!=0x31385043564c4c54ULL||version!=1||next<1||native_rows<0||uint64_t(native_rows)!=a.max_slots||ask<bid||open_id>=native_rows||open_fill>=next||open_id< -1||open_fill< -1||(open_id<0)!=(open_fill<0))throw std::runtime_error("lifecycle frontier");}
};
inline std::unique_ptr<Slice> capture(ReplayState&r){
 if(r.failed||r.finalized||r.next<1||r.next>r.n||r.open.size()>1)throw std::runtime_error("invalid lifecycle boundary");
 auto s=std::make_unique<Slice>();auto&q=r.q[r.next-1];s->next=r.next;s->utc=q.t;s->bid=q.b;s->ask=q.a;s->native_rows=r.N;
 int sh=-1,cs=-1,ps=-1;if(!r.open.empty()){auto&p=r.open.front();s->open_id=p.i;s->open_fill=p.f;sh=p.sh;cs=p.cliff_shadow;ps=p.protect_shadow;}
 s->shadow=LiveSlots<Shadow>::capture(r.shadows,r.active_shadows,sh);
 s->cliff=LiveSlots<CliffShadow>::capture(r.cs,r.active_cs,cs);
 s->protect=LiveSlots<ProtectShadow>::capture(r.ps,r.active_ps,ps);
 s->hold_mode=r.hold.mode;s->hold_bound=r.hold.enabled();s->trail_bound=r.trail.quotes!=nullptr;s->trail_mode=hgtrail::mode;s->trail_variant=hgtrail::variant;s->policy_n=policy_lifecycle::pair_n;s->shadow_n=hgtrail::shadow_n;s->policy_ready=policy_lifecycle::ready;
 std::copy_n(r.hold.stats,8,s->hold_stats.begin());std::copy_n(hgtrail::stats,24,s->trail_stats.begin());std::copy_n(policy_lifecycle::counters,12,s->policy_stats.begin());
 s->r_actual=r.actual;
 s->r_correct=r.correct;
 s->r_pend_actual=r.pend_actual;
 s->r_pend_correct=r.pend_correct;
 s->r_protection_floor=r.protection_floor;
 s->r_episode_debt=r.episode_debt;
 s->r_episode_started=r.episode_started;
 s->r_ca=r.ca;
 s->r_cc=r.cc;
 s->r_pend_ca=r.pend_ca;
 s->r_pend_cc=r.pend_cc;
 s->r_pending_debt=r.pending_debt;
 s->r_prot_actual=r.prot_actual;
 s->r_prot_correct=r.prot_correct;
 s->r_pa=r.pa;
 s->r_pc=r.pc;
 s->r_attempts=r.attempts;
 s->r_hold_actual=r.hold.actual;
 s->r_hold_correct=r.hold.correct;
 s->r_hold_pa=r.hold.pa;
 s->r_hold_pc=r.hold.pc;
 s->r_trail_actual=r.trail.actual;
 s->r_trail_correct=r.trail.correct;
 s->r_trail_regret=r.trail.regret;
 s->r_trail_reliability=r.trail.reliability;
 s->r_trail_waiting=r.trail.waiting;
 s->r_trail_shadow_order=r.trail.shadow_order;
 s->r_trail_cursor=r.trail.cursor;
 s->r_trail_initialized=r.trail.initialized;
 s->r_trail_online=r.trail.online;
 s->r_trail_incoming=r.trail.incoming;
 s->r_trail_observed=r.trail.observed;
 s->r_trail_expiry=r.trail.expiry;
 s->r_trail_ingested=r.trail.ingested;
 s->r_trail_published=r.trail.published;
 s->r_trail_policy_actual=r.trail.policy.actual;
 s->r_trail_policy_corrective=r.trail.policy.corrective;
 s->r_trail_policy_order=r.trail.policy.order;
 s->r_trail_policy_episode_weight=r.trail.policy.episode_weight;
 s->r_trail_policy_cursor=r.trail.policy.cursor;
 s->r_trail_policy_init=r.trail.policy.init;
 s->r_trail_policy_pending=r.trail.policy.pending;
 return s;
}
inline std::vector<uint8_t> pack(Slice&s){wu27::Archive<false>a(size_t(s.native_rows));a(s);return std::move(a.bytes);}
inline std::unique_ptr<Slice> unpack(const uint8_t*d,size_t len,size_t slots){if(!d||!len||len>wu27::MAX_BYTES||slots>100000000ULL)throw std::runtime_error("state bound");auto s=std::make_unique<Slice>();wu27::Archive<true>a(slots,d,len);a(*s);if(a.cursor!=len)throw std::runtime_error("suffix");return s;}
template<class T,size_t N> int64_t rows(const std::array<std::deque<T>,N>&b){int64_t n=0;for(auto&x:b)n+=x.size();return n;}
inline int64_t trail_rows(const hgtrail::Book&b){return rows(b.cells[0])+rows(b.cells[1]);}
inline void stats(Slice&s,int64_t*out,size_t size){if(!out)return;const int64_t vals[]={s.next,s.native_rows,s.open_id,s.open_fill,rows(s.r_hold_actual),rows(s.r_hold_correct),int64_t(s.r_hold_pa.size()),int64_t(s.r_hold_pc.size()),trail_rows(s.r_trail_actual),trail_rows(s.r_trail_correct),trail_rows(s.r_trail_regret),int64_t(s.r_trail_waiting.size()),int64_t(s.r_trail_observed.size()),int64_t(s.r_trail_incoming.size()),int64_t(s.shadow.rows.size()),int64_t(s.cliff.rows.size()),int64_t(s.protect.rows.size()),rows(s.r_actual)+rows(s.r_correct),rows(s.r_ca)+rows(s.r_cc),rows(s.r_prot_actual)+rows(s.r_prot_correct),int64_t(s.r_attempts.size()),int64_t(size),int64_t(s.r_trail_ingested),int64_t(s.r_trail_published)};std::copy_n(vals,24,out);}
inline bool restore(ReplayState&r,Slice&s){
 if(r.failed||r.finalized||r.next<1||r.next>r.n||r.open.size()>1)return false;auto&q=r.q[r.next-1];
 if(s.next!=r.next||s.utc!=q.t||s.bid!=q.b||s.ask!=q.a||s.native_rows!=r.N||s.hold_mode!=r.hold.mode||s.hold_bound!=r.hold.enabled()||s.trail_bound!=(r.trail.quotes!=nullptr)||s.trail_variant!=hgtrail::variant||s.trail_mode!=hgtrail::mode||s.policy_ready!=policy_lifecycle::ready||s.policy_n!=policy_lifecycle::pair_n||s.shadow_n!=hgtrail::shadow_n||s.r_trail_online!=r.trail.online)return false;
 int sh=-1,cs=-1,ps=-1,id=-1,fill=-1;if(!r.open.empty()){auto&p=r.open.front();id=p.i;fill=p.f;sh=p.sh;cs=p.cliff_shadow;ps=p.protect_shadow;}
 if(s.open_id!=id||s.open_fill!=fill||!s.shadow.matches(r.shadows,r.active_shadows,sh)||!s.cliff.matches(r.cs,r.active_cs,cs)||!s.protect.matches(r.ps,r.active_ps,ps))return false;
 // All validation and allocations precede application; only owned runtime
 // values and active slots are replaced. Research journals and asset bindings stay intact.
 s.shadow.apply(r.shadows,r.active_shadows);s.cliff.apply(r.cs,r.active_cs);s.protect.apply(r.ps,r.active_ps);
 r.actual=std::move(s.r_actual);
 r.correct=std::move(s.r_correct);
 r.pend_actual=std::move(s.r_pend_actual);
 r.pend_correct=std::move(s.r_pend_correct);
 r.protection_floor=std::move(s.r_protection_floor);
 r.episode_debt=std::move(s.r_episode_debt);
 r.episode_started=std::move(s.r_episode_started);
 r.ca=std::move(s.r_ca);
 r.cc=std::move(s.r_cc);
 r.pend_ca=std::move(s.r_pend_ca);
 r.pend_cc=std::move(s.r_pend_cc);
 r.pending_debt=std::move(s.r_pending_debt);
 r.prot_actual=std::move(s.r_prot_actual);
 r.prot_correct=std::move(s.r_prot_correct);
 r.pa=std::move(s.r_pa);
 r.pc=std::move(s.r_pc);
 r.attempts=std::move(s.r_attempts);
 r.hold.actual=std::move(s.r_hold_actual);
 r.hold.correct=std::move(s.r_hold_correct);
 r.hold.pa=std::move(s.r_hold_pa);
 r.hold.pc=std::move(s.r_hold_pc);
 r.trail.actual=std::move(s.r_trail_actual);
 r.trail.correct=std::move(s.r_trail_correct);
 r.trail.regret=std::move(s.r_trail_regret);
 r.trail.reliability=std::move(s.r_trail_reliability);
 r.trail.waiting=std::move(s.r_trail_waiting);
 r.trail.shadow_order=std::move(s.r_trail_shadow_order);
 r.trail.cursor=std::move(s.r_trail_cursor);
 r.trail.initialized=std::move(s.r_trail_initialized);
 r.trail.online=std::move(s.r_trail_online);
 r.trail.incoming=std::move(s.r_trail_incoming);
 r.trail.observed=std::move(s.r_trail_observed);
 r.trail.expiry=std::move(s.r_trail_expiry);
 r.trail.ingested=std::move(s.r_trail_ingested);
 r.trail.published=std::move(s.r_trail_published);
 r.trail.policy.actual=std::move(s.r_trail_policy_actual);
 r.trail.policy.corrective=std::move(s.r_trail_policy_corrective);
 r.trail.policy.order=std::move(s.r_trail_policy_order);
 r.trail.policy.episode_weight=std::move(s.r_trail_policy_episode_weight);
 r.trail.policy.cursor=std::move(s.r_trail_policy_cursor);
 r.trail.policy.init=std::move(s.r_trail_policy_init);
 r.trail.policy.pending=std::move(s.r_trail_policy_pending);
 std::copy(s.hold_stats.begin(),s.hold_stats.end(),r.hold.stats);std::copy(s.trail_stats.begin(),s.trail_stats.end(),hgtrail::stats);std::copy(s.policy_stats.begin(),s.policy_stats.end(),policy_lifecycle::counters);return true;
}
}
extern "C" int64_t hg_wu28_lifecycle_export(void*p,uint8_t*out,uint64_t cap,int64_t*stats){try{if(!p)return -1;std::lock_guard<std::mutex> lock(event_mutex);auto s=wu28::capture(*static_cast<ReplayState*>(p));auto b=wu28::pack(*s);wu28::stats(*s,stats,b.size());if(out){if(cap!=b.size())return -2;std::copy(b.begin(),b.end(),out);}return b.size();}catch(...){return -3;}}
extern "C" int hg_wu28_lifecycle_verify(const uint8_t*d,uint64_t len,uint64_t slots,int64_t*stats){try{auto s=wu28::unpack(d,len,slots);auto b=wu28::pack(*s);if(b.size()!=len||!std::equal(b.begin(),b.end(),d))return 0;wu28::stats(*s,stats,len);return 1;}catch(...){return 0;}}
extern "C" int hg_wu28_lifecycle_restore(void*p,const uint8_t*d,uint64_t len){try{if(!p)return 0;std::lock_guard<std::mutex> lock(event_mutex);auto&r=*static_cast<ReplayState*>(p);auto s=wu28::unpack(d,len,r.N);auto b=wu28::pack(*s);if(b.size()!=len||!std::equal(b.begin(),b.end(),d))return 0;return wu28::restore(r,*s)?1:0;}catch(...){return 0;}}
// Matching-frontier recovery for AOVL V12-V21 active inference state.
// No archived quotes are saved or advanced, and no callback addresses are persisted.
namespace wu29 {
struct Slice {
 uint64_t magic=0x313953564f41544cULL;uint32_t version=1;
 int64_t next=-1,utc=-1,bid=0,ask=0,native_rows=0;
 hgaovl::Connection::WU29State state;
 explicit Slice(hgaovl::Connection&c):state(c.wu29_capture()){}
 template<class A>void wu27_state(A&a){a(magic,version,next,utc,bid,ask,native_rows,state);if(magic!=0x313953564f41544cULL||version!=1||next<1||ask<bid||native_rows<0||uint64_t(native_rows)!=a.max_slots)throw std::runtime_error("inference frontier");}
};
inline std::vector<uint8_t> pack(Slice&s){wu27::Archive<false>a(s.native_rows);a(s);return std::move(a.bytes);}
inline std::unique_ptr<Slice> decode(const uint8_t*d,size_t n,size_t cap){if(!d||!n||n>wu27::MAX_BYTES||cap>100000000ULL)throw std::runtime_error("wire bounds");auto c=std::make_unique<hgaovl::Connection>();auto s=std::make_unique<Slice>(*c);wu27::Archive<true>a(cap,d,n);a(*s);if(a.cursor!=n)throw std::runtime_error("unexpected suffix");return s;}
inline std::unique_ptr<Slice> capture(ReplayState&r){if(r.failed||r.finalized||r.next<1||r.next>r.n)throw std::runtime_error("invalid boundary");auto s=std::make_unique<Slice>(r.reciprocal.aovl());auto&q=r.q[r.next-1];s->next=r.next;s->utc=q.t;s->bid=q.b;s->ask=q.a;s->native_rows=r.N;return s;}
inline void stats(Slice&s,int64_t*out,size_t n){if(!out)return;auto&v=s.state;const int64_t x[]={s.next,s.native_rows,int64_t(n),v.received_frontier,int64_t(v.frames_count),int64_t(v.probes_count),int64_t(v.events_count),int64_t(v.v12.active.size()),int64_t(v.v13.active.size()),int64_t(v.v14.active.size()),int64_t(v.v15.active.size()),int64_t(v.v16.active.size()),int64_t(v.v17.active.size()),int64_t(v.v18.active.size()),int64_t(v.v19.active.size()),int64_t(v.v20.active.size()),int64_t(v.v21.active.size()),int64_t(v.v19.wait.size()),int64_t(v.v20.processed),int64_t(v.v21.processed)};std::copy_n(x,20,out);}
}
extern "C" int64_t hg_wu29_inference_export(void*p,uint8_t*out,uint64_t cap,int64_t*stats){try{if(!p)return -1;std::lock_guard<std::mutex> lock(event_mutex);auto s=wu29::capture(*static_cast<ReplayState*>(p));auto b=wu29::pack(*s);wu29::stats(*s,stats,b.size());if(out){if(b.size()!=cap)return -2;std::copy(b.begin(),b.end(),out);}return b.size();}catch(...){return -3;}}
extern "C" int hg_wu29_inference_verify(const uint8_t*d,uint64_t n,uint64_t cap,int64_t*out){try{auto s=wu29::decode(d,n,cap);auto b=wu29::pack(*s);if(b.size()!=n||!std::equal(b.begin(),b.end(),d))return 0;wu29::stats(*s,out,n);return 1;}catch(...){return 0;}}
extern "C" int hg_wu29_inference_restore(void*p,const uint8_t*d,uint64_t n){try{if(!p)return 0;std::lock_guard<std::mutex> lock(event_mutex);auto&r=*static_cast<ReplayState*>(p);if(r.failed||r.finalized||r.next<1||r.next>r.n)return 0;auto s=wu29::decode(d,n,r.N);auto&q=r.q[r.next-1];auto&c=r.reciprocal.aovl();if(s->next!=r.next||s->utc!=q.t||s->bid!=q.b||s->ask!=q.a||!c.wu29_matches(s->state))return 0;auto b=wu29::pack(*s);if(b.size()!=n||!std::equal(b.begin(),b.end(),d))return 0;c.wu29_restore(std::move(s->state));return 1;}catch(...){return 0;}}
// Canonical compressed file streaming: no giant memory blob and no raw quotes.
#include <zlib.h>
namespace wu27 {
template<class T>struct numeric_array:std::false_type{};
template<class T,size_t N>struct numeric_array<std::array<T,N>>:std::bool_constant<std::is_arithmetic_v<T>&&!std::is_same_v<T,bool>>{};
template<class T,size_t N>struct numeric_array<T[N]>:std::bool_constant<std::is_arithmetic_v<T>&&!std::is_same_v<T,bool>>{};
template<class T>struct numeric_vector:std::false_type{};
template<class T,class A>struct numeric_vector<std::vector<T,A>>:std::bool_constant<std::is_arithmetic_v<T>&&!std::is_same_v<T,bool>>{};
template<bool Read>struct DiskArchive{
 static constexpr bool reading=Read;
 static constexpr uint64_t LIMIT=8ULL*1024*1024*1024;
 size_t max_slots,frontier;uint64_t bytes=0;gzFile file=nullptr;
 std::vector<uint8_t> buffer=std::vector<uint8_t>(1<<20);size_t pos=0,used=0;
 DiskArchive(const char*path,size_t slots,size_t end):max_slots(slots),frontier(end){uint16_t one=1;if(*reinterpret_cast<uint8_t*>(&one)!=1||!path)throw std::runtime_error("wire ABI");file=gzopen(path,Read?"rb":"wb1");if(!file)throw std::runtime_error("open storage");gzbuffer(file,1<<20);}
 DiskArchive(const DiskArchive&)=delete;DiskArchive&operator=(const DiskArchive&)=delete;
 ~DiskArchive(){if(file)gzclose(file);}
 void flush(){if constexpr(!Read){if(pos&&gzwrite(file,buffer.data(),unsigned(pos))!=int(pos))throw std::runtime_error("storage write");pos=0;}}
 void block(uint8_t*p,size_t n){if(n>LIMIT-bytes)throw std::runtime_error("storage byte bound");bytes+=n;
  while(n){if constexpr(Read){if(pos==used){int k=gzread(file,buffer.data(),unsigned(buffer.size()));if(k<=0)throw std::runtime_error("storage truncated");used=size_t(k);pos=0;}size_t k=std::min(n,used-pos);std::memcpy(p,buffer.data()+pos,k);p+=k;pos+=k;n-=k;}
   else{auto k=std::min(n,buffer.size()-pos);std::memcpy(buffer.data()+pos,p,k);pos+=k;p+=k;n-=k;if(pos==buffer.size())flush();}}
 }
 size_t count(size_t n){uint64_t x=n;item(x);if(x>100000000ULL)throw std::runtime_error("storage collection bound");return size_t(x);}
 template<class T>void item(T&t){
  if constexpr(std::is_same_v<T,bool>){uint8_t b=t?1:0;block(&b,1);if(b>1)throw std::runtime_error("boolean value");if constexpr(Read)t=b!=0;}
  else if constexpr(std::is_arithmetic_v<T>){block(reinterpret_cast<uint8_t*>(&t),sizeof(t));}
  else if constexpr(numeric_array<T>::value){block(reinterpret_cast<uint8_t*>(&t),sizeof(t));}
  else if constexpr(numeric_vector<T>::value){using V=typename T::value_type;auto n=count(t.size());if(n>(LIMIT-bytes)/sizeof(V))throw std::runtime_error("vector bytes");if constexpr(Read)t.resize(n);if(n)block(reinterpret_cast<uint8_t*>(t.data()),n*sizeof(V));}
  else fields(*this,t);
 }
 template<class...T>void operator()(T&...t){(item(t),...);}
 void finish(){if constexpr(Read){if(pos!=used||gzgetc(file)!=-1||!gzeof(file))throw std::runtime_error("storage suffix");}else flush();if(gzclose(file)!=Z_OK){file=nullptr;throw std::runtime_error("storage close");}file=nullptr;}
};
}
namespace wu30 {
struct Head{
 uint64_t magic=0x3033564f41544cULL;uint32_t version=1;int64_t next=-1,utc=-1,bid=0,ask=0,slots=0;
 template<class A>void wu27_state(A&a){a(magic,version,next,utc,bid,ask,slots);if(magic!=0x3033564f41544cULL||version!=1||next<1||next!=int64_t(a.frontier)||ask<bid||slots!=int64_t(a.max_slots))throw std::runtime_error("storage header");}
};
struct Owned {Head head;hgaovl::Connection source;hg3::Framework::WU30Lanes lanes;};
inline std::unique_ptr<Owned> read(const char*path,size_t cap,size_t end,uint64_t*out_bytes){
 if(cap>100000000ULL||end<1||end>100000000ULL)throw std::runtime_error("storage scope");
 auto s=std::make_unique<Owned>();wu27::DiskArchive<true>a(path,cap,end);a(s->head);s->source.wu30_storage(a);for(auto&x:s->lanes)a(x);a.finish();if(out_bytes)*out_bytes=a.bytes;return s;
}
inline void stats(const Head&h,const hgaovl::Connection&c,uint64_t bytes,int64_t*out){if(!out)return;auto counts=c.wu30_counts();out[0]=h.next;out[1]=h.slots;out[2]=bytes;std::copy(counts.begin(),counts.end(),out+3);}
}
extern "C" int hg_wu30_storage_export(void*p,const char*path,int64_t*out){try{if(!p)return 0;std::lock_guard<std::mutex>lock(event_mutex);auto&r=*static_cast<ReplayState*>(p);if(r.failed||r.finalized||r.next<1||r.next>r.n)return 0;auto&q=r.q[r.next-1];wu30::Head h;h.next=r.next;h.utc=q.t;h.bid=q.b;h.ask=q.a;h.slots=r.N;wu27::DiskArchive<false>a(path,h.slots,h.next);a(h);auto&c=r.reciprocal.aovl();c.wu30_storage(a);r.reciprocal.wu30_write_lanes(a);a.finish();wu30::stats(h,c,a.bytes,out);return 1;}catch(...){return 0;}}
extern "C" int hg_wu30_storage_verify(const char*path,const char*copy,uint64_t cap,uint64_t end,int64_t*out){try{uint64_t bytes=0;auto s=wu30::read(path,cap,end,&bytes);wu27::DiskArchive<false>a(copy,cap,end);a(s->head);s->source.wu30_storage(a);for(auto&x:s->lanes)a(x);a.finish();if(a.bytes!=bytes)return 0;wu30::stats(s->head,s->source,bytes,out);return 1;}catch(...){return 0;}}
extern "C" int hg_wu30_storage_restore(void*p,const char*path){try{if(!p)return 0;std::lock_guard<std::mutex>lock(event_mutex);auto&r=*static_cast<ReplayState*>(p);if(r.failed||r.finalized||r.next<1||r.next>r.n)return 0;auto s=wu30::read(path,r.N,r.next,nullptr);auto&q=r.q[r.next-1];auto&c=r.reciprocal.aovl();if(s->head.utc!=q.t||s->head.bid!=q.b||s->head.ask!=q.a||!c.wu30_matches(s->source))return 0;c.wu30_apply(std::move(s->source),r.q,r.next);r.reciprocal.wu30_apply_lanes(std::move(s->lanes));return 1;}catch(...){return 0;}}

extern "C" int hg_wu35_report_range(void*p,int kind,uint64_t first,uint64_t count,void*out){
 try{if(!p||!out||count>65536)return 0;auto&r=*static_cast<ReplayState*>(p);
  switch(kind){case 0:r.h06r4d_rows.read(first,count,(H06R4DRow*)out);break;
  case 1:r.h06r4e_rows.read(first,count,(H06R4ERow*)out);break;
  case 2:r.h06r4f_rows.read(first,count,(H06R4FRow*)out);break;
  case 3:r.h06r4f_paths.read(first,count,(H06R4FPath*)out);break;default:return 0;}return 1;
 }catch(...){return 0;}
}
// WU34 exact H06 clock-owner wire. No code pointers or raw quote prefix.
#define FIELDS(T,...) template<class A>void fields(A&a,T&x){a(__VA_ARGS__);}
FIELDS(H06R4RActive,x.id,x.fill,x.side,x.next_age)
FIELDS(H06R4NActive,x.id,x.fill,x.side,x.next_age)
FIELDS(H06R4UActive,x.id,x.fill,x.actual_side,x.side,x.observed,x.bar,x.req,x.done)
FIELDS(H06R4BContract,x.event,x.action,x.up,x.down,x.trigger,x.type,x.until)
FIELDS(H06R4BClock,x.lastj,x.lastband,x.laststate,x.count)
FIELDS(H06R4DContract,x.event,x.base,x.minimum,x.maximum,x.horizon,x.trigger,x.target,x.nominal)
FIELDS(H06R4EPair,x.event,x.age,x.horizon,x.latency,x.immediate,x.trigger,x.later,x.target)
FIELDS(H06R4FPending,x.row,x.mask)
FIELDS(H06R4BActive,x.id,x.fill,x.actual,x.side,x.hi,x.lo,x.lastj,x.lastband,x.laststate,x.count,x.ever,x.strict_hi,x.strict_lo,x.contracts,x.branches,x.surface,x.atlas_age,x.atlas,x.seq_slot,x.seq_peak,x.seq_path,x.seq_pending)
FIELDS(H06R4DRow,x.id,x.side,x.event,x.horizon,x.latency,x.trigger,x.settle,x.delta,x.minimum,x.maximum)
FIELDS(H06R4ERow,x.id,x.side,x.event,x.age,x.horizon,x.latency,x.immediate,x.trigger,x.later,x.now_cash,x.later_cash)
FIELDS(H06R4FRow,x.id,x.fill,x.side,x.actual,x.event,x.slot,x.group,x.actual_open,x.actual_request,x.cash,x.settle,x.x)
FIELDS(H06R4FPath,x.id,x.fill,x.side,x.last,x.best,x.worst,x.terminal,x.terminal_fill)
#undef FIELDS
namespace wu34 {
struct Owner {
 uint64_t magic=0x34334f4c43484c54ULL;int next=0,N=0;int64_t utc=0;int bid=0,ask=0;
 std::vector<H06R4RActive> r;std::vector<H06R4NActive> n;std::vector<H06R4BActive> b;std::vector<H06R4UActive> u;
 std::vector<H06R4DRow>drows;std::vector<H06R4ERow>erows;std::vector<H06R4FRow>frows;std::vector<H06R4FPath>paths;
 std::deque<size_t> pending;size_t seen=0;std::array<int64_t,9>counts{};
 std::vector<std::pair<int,int64_t>>requests;
 template<class A>void wu27_state(A&a){
  a(magic,next,N,utc,bid,ask,r,n,b,u,drows,erows,frows,paths,pending,seen,counts,requests);
  if(magic!=0x34334f4c43484c54ULL||next<1||N<1||size_t(N)!=a.max_slots||ask<bid)throw std::runtime_error("WU34 owner header");
  auto valid=[&](int id,int f,int s){return id>=0&&id<N&&f>=0&&f<next&&s>=0&&s<=1;};
  for(auto&x:r)if(!valid(x.id,x.fill,x.side)||x.next_age<0||x.next_age>7)throw std::runtime_error("4R owner");
  for(auto&x:n)if(!valid(x.id,x.fill,x.side)||x.next_age<0||x.next_age>10)throw std::runtime_error("4N owner");
  for(auto&x:u)if(!valid(x.id,x.fill,x.side)||x.observed>=next)throw std::runtime_error("4U owner");
  for(auto&x:b){if(!valid(x.id,x.fill,x.side)||x.lastj>=next||x.seq_path>=int(paths.size()))throw std::runtime_error("4B owner");for(auto&p:x.seq_pending)if(p.row>=frows.size()||p.mask>7)throw std::runtime_error("4F pending");}
  for(auto i:pending)if(i>=seen)throw std::runtime_error("4W pending");
  std::set<int>ids;for(auto&p:requests)if(p.first<0||p.first>=N||!ids.insert(p.first).second||p.second>=next)throw std::runtime_error("WU34 requests");
 }
};
inline Owner capture(ReplayState&r){
 if(r.next<1||r.next>r.n||r.failed||r.finalized)throw std::runtime_error("WU34 frontier");
 Owner s;s.next=r.next;s.N=r.N;auto&q=r.q[r.next-1];s.utc=q.t;s.bid=q.b;s.ask=q.a;
 s.r=r.h06r4r_active;s.n=r.h06r4n_active;s.b=r.h06r4b_active;s.u=r.h06r4u_active;
 s.drows=r.h06r4d_rows.full();s.erows=r.h06r4e_rows.full();s.frows=r.h06r4f_rows.full();s.paths=r.h06r4f_paths.full();
 s.pending=r.h06r4w_pending;s.seen=r.h06r4r_seen;
 s.counts={r.h06r4r_deliveries,r.h06r4n_deliveries,r.h06r4b_events,r.h06r4b_resolutions,r.h06r4e_events,r.h06r4t_deliveries,r.h06r4u_observations,r.h06r4u_resolutions,r.h06r4w_deliveries};
 for(size_t i=r.dl41.actual.first();i<r.dl41.actual.size();i++){int id=int(r.dl41.actual.at(i).id);s.requests.push_back({id,r.receipt[size_t(id)*COLS+2]});}
 return s;
}
inline std::vector<uint8_t>pack(Owner&s){wu27::Archive<false>a(s.N);a(s);return std::move(a.bytes);}
inline Owner decode(const uint8_t*p,size_t n,int N){if(!p||!n||n>wu27::MAX_BYTES||N<1)throw std::runtime_error("WU34 bytes");Owner s;wu27::Archive<true>a(N,p,n);a(s);if(a.cursor!=n||pack(s)!=std::vector<uint8_t>(p,p+n))throw std::runtime_error("WU34 canonical");return s;}

}
namespace wu35 {
struct Owner {
 uint64_t magic=0x35334f4c43484c54ULL;int next=0,N=0;int64_t utc=0;int bid=0,ask=0;
 std::vector<H06R4RActive> r;std::vector<H06R4NActive> n;std::vector<H06R4BActive> b;std::vector<H06R4UActive> u;
 wu35j::Snapshot<H06R4DRow>drows;wu35j::Snapshot<H06R4ERow>erows;wu35j::Snapshot<H06R4FRow>frows;wu35j::Snapshot<H06R4FPath>paths;
 std::deque<size_t> pending;size_t seen=0;std::array<int64_t,9>counts{};
 std::vector<std::pair<int,int64_t>>requests;
 template<class A>void wu27_state(A&a){
  a(magic,next,N,utc,bid,ask,r,n,b,u,drows,erows,frows,paths,pending,seen,counts,requests);
  if(magic!=0x35334f4c43484c54ULL||next<1||N<1||size_t(N)!=a.max_slots||ask<bid)throw std::runtime_error("WU34 owner header");
  auto valid=[&](int id,int f,int s){return id>=0&&id<N&&f>=0&&f<next&&s>=0&&s<=1;};
  for(auto&x:r)if(!valid(x.id,x.fill,x.side)||x.next_age<0||x.next_age>7)throw std::runtime_error("4R owner");
  for(auto&x:n)if(!valid(x.id,x.fill,x.side)||x.next_age<0||x.next_age>10)throw std::runtime_error("4N owner");
  for(auto&x:u)if(!valid(x.id,x.fill,x.side)||x.observed>=next)throw std::runtime_error("4U owner");
  for(auto&x:b){if(!valid(x.id,x.fill,x.side)||x.lastj>=next||x.seq_path>=int(paths.size())||(x.seq_path>=0&&size_t(x.seq_path)<paths.sealed))throw std::runtime_error("4B owner");for(auto&p:x.seq_pending)if(p.row>=frows.size()||p.row<frows.sealed||p.mask>7)throw std::runtime_error("4F pending");}
  for(auto i:pending)if(i>=seen)throw std::runtime_error("4W pending");
  std::set<int>ids;for(auto&p:requests)if(p.first<0||p.first>=N||!ids.insert(p.first).second||p.second>=next)throw std::runtime_error("WU34 requests");
 }
};
inline Owner capture(ReplayState&r){
 if(r.next<1||r.next>r.n||r.failed||r.finalized)throw std::runtime_error("WU34 frontier");
 Owner s;s.next=r.next;s.N=r.N;auto&q=r.q[r.next-1];s.utc=q.t;s.bid=q.b;s.ask=q.a;
 s.r=r.h06r4r_active;s.n=r.h06r4n_active;s.b=r.h06r4b_active;s.u=r.h06r4u_active;
 s.drows=r.h06r4d_rows.state();s.erows=r.h06r4e_rows.state();s.frows=r.h06r4f_rows.state();s.paths=r.h06r4f_paths.state();
 s.pending=r.h06r4w_pending;s.seen=r.h06r4r_seen;
 s.counts={r.h06r4r_deliveries,r.h06r4n_deliveries,r.h06r4b_events,r.h06r4b_resolutions,r.h06r4e_events,r.h06r4t_deliveries,r.h06r4u_observations,r.h06r4u_resolutions,r.h06r4w_deliveries};
 for(size_t i=r.dl41.actual.first();i<r.dl41.actual.size();i++){int id=int(r.dl41.actual.at(i).id);s.requests.push_back({id,r.receipt[size_t(id)*COLS+2]});}
 return s;
}
inline std::vector<uint8_t>pack(Owner&s){wu27::Archive<false>a(s.N);a(s);return std::move(a.bytes);}
inline Owner decode(const uint8_t*p,size_t n,int N){if(!p||!n||n>wu27::MAX_BYTES||N<1)throw std::runtime_error("WU34 bytes");Owner s;wu27::Archive<true>a(N,p,n);a(s);if(a.cursor!=n||pack(s)!=std::vector<uint8_t>(p,p+n))throw std::runtime_error("WU34 canonical");return s;}
inline void apply(ReplayState&r,Owner&&s){
 if(s.next!=r.next||s.N!=r.N||s.utc!=r.q[r.next-1].t||s.bid!=r.q[r.next-1].b||s.ask!=r.q[r.next-1].a||s.seen!=r.dl41.actual.size())throw std::runtime_error("WU34 owner frontier");
 r.h06r4r_active=std::move(s.r);r.h06r4n_active=std::move(s.n);r.h06r4b_active=std::move(s.b);r.h06r4u_active=std::move(s.u);
 r.h06r4d_rows.restore(std::move(s.drows));r.h06r4e_rows.restore(std::move(s.erows));r.h06r4f_rows.restore(std::move(s.frows));r.h06r4f_paths.restore(std::move(s.paths));
 r.h06r4w_pending=std::move(s.pending);r.h06r4r_seen=s.seen;
 auto&c=s.counts;r.h06r4r_deliveries=c[0];r.h06r4n_deliveries=c[1];r.h06r4b_events=c[2];r.h06r4b_resolutions=c[3];r.h06r4e_events=c[4];r.h06r4t_deliveries=c[5];r.h06r4u_observations=c[6];r.h06r4u_resolutions=c[7];r.h06r4w_deliveries=c[8];
 for(auto&p:s.requests)r.receipt[size_t(p.first)*COLS+2]=p.second;
}
static int fill(int,int,int){return 1;}
static int land(int,int,int,int,unsigned,int){return 1;}
static int hazard(int,int,int,int,int,int,int,int,int){return 1;}
static int atlas(int,int,int,int,int,int,int,int,int,int,int,int,int,int,int){return 1;}
static int mature(int,int,int,int,int,int,const int64_t*){return 1;}
struct BaseScope{int old;BaseScope(int b):old(wu34_quote_base){wu34_quote_base=b;}~BaseScope(){wu34_quote_base=old;}};
}
extern "C" int64_t hg_wu35_owner_export(void*p,uint8_t*out,uint64_t n){
 try{if(!p)return -1;std::lock_guard<std::mutex>l(event_mutex);auto&r=*static_cast<ReplayState*>(p);r.h06r4d_rows.sync();r.h06r4e_rows.sync();r.h06r4f_rows.sync();r.h06r4f_paths.sync();auto s=wu35::capture(r);auto bytes=wu35::pack(s);if(out){if(n!=bytes.size())return -2;std::copy(bytes.begin(),bytes.end(),out);}return bytes.size();}catch(...){return -3;}
}
extern "C" int hg_wu35_owner_restore(void*p,const uint8_t*d,uint64_t n){
 try{if(!p)return 0;std::lock_guard<std::mutex>l(event_mutex);auto&r=*static_cast<ReplayState*>(p);auto s=wu35::decode(d,n,r.N);
 auto live=wu35::capture(r);if(wu35::pack(s)!=wu35::pack(live))return 0;wu35::apply(r,std::move(s));return 1;}catch(...){return 0;}
}
extern "C" int hg_wu35_trace_begin(void*p,const char*frames,const char*calls){
 try{if(!p||!frames||!calls)return 0;std::lock_guard<std::mutex>l(event_mutex);auto&r=*static_cast<ReplayState*>(p);if(r.wu34_trace)return 0;auto t=std::make_shared<WU34Trace>();t->frames=fopen(frames,"wb");t->calls=fopen(calls,"wb");if(!t->frames||!t->calls)return 0;r.wu34_trace=t;return 1;}catch(...){return 0;}
}
extern "C" int hg_wu35_trace_end(void*p){
 try{if(!p)return 0;std::lock_guard<std::mutex>l(event_mutex);auto&r=*static_cast<ReplayState*>(p);if(!r.wu34_trace)return 0;bool ok=fflush(r.wu34_trace->frames)==0&&fflush(r.wu34_trace->calls)==0;r.wu34_trace.reset();return ok;}catch(...){return 0;}
}
// Independent engineering continuation: new genuine ReplayState constructor;
// only the H06 dispatch and ledger owners are restored. No trading decision
// engine is invoked; observed execution facts and 4U bar replies are inputs.
extern "C" int hg_wu37_continue(const uint8_t*comp,uint64_t clen,const uint8_t*own,uint64_t olen,
 const Q*q,int base,int end,int N,const int64_t*frames,int nf,const int64_t*calls,int nc,
 const uint8_t*target_comp,uint64_t tclen,const uint8_t*target_owner,uint64_t tolen,
 const char*outcalls,int64_t*stats,H06R4UObserve realobs,H06R4UResolved realres,H06R4WMature realmature,H06R4NObserve realn,H06R4EObserve reale,H06R4BObserve realb,H06R4BResolved realbres,int(*realr)(int,int,int,int,unsigned,int),int(*realt)(int,int,int),int(*offer)(int)){
 try{
  if(!realobs||!realres||!realmature||!realn||!reale||!realb||!realbres||!realr||!realt||!offer||!q||!frames||!calls||!stats||!outcalls||N<1||N>1000000||nf<1||nc<0||base<0||end<=base)return 0;
  std::lock_guard<std::mutex>lock(event_mutex);wu35::BaseScope guard(base);
  auto c=wu27::unpack(comp,clen,N);auto o=wu35::decode(own,olen,N);int start=c->next;
  if(start!=o.next||start<=base||nf!=end-start||q[start-1].t!=c->utc||q[start-1].b!=c->bid||q[start-1].a!=c->ask)return 0;
  // New non-trading handle. Only constructor-required storage is initialized.
  std::vector<int> dummy(N+1);std::vector<int8_t> sides(N);std::vector<int64_t> receipts(size_t(N)*COLS);std::array<int64_t,36>diag{};
  auto r=std::make_unique<ReplayState>(q,end,end,dummy.data(),sides.data(),N,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,0,0,0,&c->account,receipts.data(),diag.data(),nullptr,nullptr,nullptr,nullptr,0.,0.,0.,0,0,start);
  r->open=std::move(c->open);r->dl41=std::move(c->dual);r->loss_book=std::move(c->loss);
  // Fresh process-local callbacks: no saved pointer. 4U bar responses are
  // externally observed callback replies, not newly generated predictions.
  r->h06r4t_fill=realt;r->h06r4r_observe=realr;r->h06r4n_observe=realn;
  r->h06r4b_observe=realb;r->h06r4b_resolved=realbres;r->h06r4e_observe=reale;r->h06r4w_mature=realmature;
  r->h06r4u_observe=realobs;r->h06r4u_resolved=realres;r->h06r4d_enabled=true;r->h06r4f_enabled=true;
  wu35::apply(*r,std::move(o));
  r->wu34_trace=std::make_shared<WU34Trace>();r->wu34_trace->calls=fopen(outcalls,"wb");if(!r->wu34_trace->calls)return 0;
  int fills=0,settles=0;
  for(int k=0;k<nf;k++){
   const int64_t*v=frames+15*k;int j=start+k;if(v[0]!=j||v[1]<0||v[1]>1||q[j].t<q[j-1].t)return 0;
   r->dl41.quote(j,q[j].t,q[j].b,q[j].a);r->loss_book.quote(j,q[j].t,q[j].b,q[j].a);if(!offer(j))return 0;
   if(v[5]>=0){if(v[5]>=N)return 0;r->dl41.settle(v[5],j,q[j].t,v[6]);r->loss_book.settle(v[5],j,q[j].t,v[6]);r->receipt[size_t(v[5])*COLS+2]=v[7];++settles;}
   if(v[2]>=0){if(v[2]>=N||v[3]<0||v[3]>1||v[4]<1)return 0;r->dl41.fill(v[2],j,q[j].t,q[j].b,q[j].a,v[3],v[4]);r->loss_book.fill(v[2],j,q[j].t,q[j].b,q[j].a,v[3],v[4]);++fills;}
   r->open.clear();if(v[8]>=0){if(v[8]>=N||v[9]<base||v[9]>j)return 0;Position p{};p.i=v[8];p.f=v[9];p.s=v[10];p.units=v[11];p.phase=v[12];p.order.ord=v[13];r->open.push_back(p);r->receipt[size_t(v[8])*COLS+2]=v[14];}
   r->dispatch_h06(j,v[1]);r->wu35_seal();r->next=j+1;
  }
  if(fflush(r->wu34_trace->calls))return 0;r->wu34_trace.reset();
  auto tc=wu27::unpack(target_comp,tclen,N);auto to=wu35::decode(target_owner,tolen,N);auto got=wu35::capture(*r);
  wu27::Archive<false>a(N),b(N);a(r->dl41,r->loss_book);b(tc->dual,tc->loss);
  bool ledger=a.bytes==b.bytes,owner=wu35::pack(got)==wu35::pack(to);
  int64_t out[]={start,end,base,nf,fills,settles,ledger,owner,int64_t(got.frows.size()),int64_t(got.drows.size()),int64_t(got.erows.size())};std::copy(out,out+11,stats);return ledger&&owner;
 }catch(const std::exception&e){fprintf(stderr,"WU34 continuation: %s\n",e.what());return 0;}catch(...){return 0;}
}

extern "C" int hg_wu35_compare_parent(void*p,const uint8_t*data,uint64_t n){
 try{if(!p||!data)return 0;auto&r=*static_cast<ReplayState*>(p);auto legacy=wu34::capture(r);
  return wu34::pack(legacy)==std::vector<uint8_t>(data,data+n);
 }catch(...){return 0;}
}
extern "C" int hg_wu35_journal_stats(void*p,uint64_t*out){
 try{if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);
  auto put=[&](auto&j,int k){out[k]=j.size();out[k+1]=j.sealed();out[k+2]=j.resident();};
  put(r.h06r4d_rows,0);put(r.h06r4e_rows,3);put(r.h06r4f_rows,6);put(r.h06r4f_paths,9);return 1;
 }catch(...){return 0;}
}

// The producer owns the only account/order graph. The research observer is
// initialized from the same frozen constructors, BEFORE its first quote.
// It cannot issue a trade or influence producer decisions through this API.
extern "C" int tl_separate_producer(void*p){
 if(!p)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||r.failed||r.finalized||r.separated_producer||!r.h06r4r_observe)return 0;
 r.separated_producer=true;return 1;
}
extern "C" int tl_take_execution_facts(void*p,int n,int64_t*out){
 if(!p||n<0||(!out&&n))return 0;auto&r=*static_cast<ReplayState*>(p);
 if(!r.separated_producer||size_t(n)!=r.execution_facts.size())return 0;
 if(n)std::memcpy(out,r.execution_facts.data(),size_t(n)*15*sizeof(int64_t));
 r.execution_facts.clear();return 1;
}
using TLOffer = int(*)(int);
extern "C" int tl_observer_receive(void*p,const int64_t*frames,int n,const int*offers,int ofn,TLOffer offer){
 if(!p||!frames||n<1||ofn<0||(!offers&&ofn)||!offer)return 0;
 auto&r=*static_cast<ReplayState*>(p);
 if(r.separated_producer||r.failed||r.finalized||r.next+n>r.n)return 0;
 try{
  int oi=0;const int start=r.next;
  for(int k=0;k<n;k++){
   const auto*v=frames+15*k;int j=start+k;
   if(v[0]!=j||v[1]<0||v[1]>1||r.q[j].t<r.q[j-1].t)throw std::logic_error("observer causal frontier");
   r.dl41.quote(j,r.q[j].t,r.q[j].b,r.q[j].a);r.loss_book.quote(j,r.q[j].t,r.q[j].b,r.q[j].a);
   if(oi<ofn&&offers[oi]==j){if(!offer(j))throw std::runtime_error("observer offer packet");++oi;}
   if(oi<ofn&&offers[oi]<j)throw std::logic_error("late offer packet");
   auto ensure=[&](int64_t id){if(id<0||id>INT_MAX)throw std::logic_error("observer identity");size_t sz=(size_t(id)+1)*COLS;if(sz>r.receipt.size()){const size_t cap=std::max(size_t(id)+1,r.receipt.size()/COLS*2);r.receipt.resize(cap*COLS);r.dl41.by_id.resize(cap,-1);r.loss_book.grow_forward(cap);}};
   if(v[5]>=0){ensure(v[5]);r.dl41.settle(v[5],j,r.q[j].t,v[6]);r.loss_book.settle(v[5],j,r.q[j].t,v[6]);r.receipt[size_t(v[5])*COLS+2]=v[7];}
   if(v[2]>=0){ensure(v[2]);if(v[3]<0||v[3]>1||v[4]<1)throw std::logic_error("observer fill packet");r.dl41.fill(v[2],j,r.q[j].t,r.q[j].b,r.q[j].a,v[3],v[4]);r.loss_book.fill(v[2],j,r.q[j].t,r.q[j].b,r.q[j].a,v[3],v[4]);}
   r.open.clear();
   if(v[8]>=0){ensure(v[8]);if(v[9]>j)throw std::logic_error("observer open frontier");Position pos{};pos.i=v[8];pos.f=v[9];pos.s=v[10];pos.units=v[11];pos.phase=v[12];pos.order.ord=v[13];r.open.push_back(pos);r.receipt[size_t(v[8])*COLS+2]=v[14];}
   r.dispatch_h06(j,v[1]);r.wu35_seal();r.next=j+1;
  }
  if(oi!=ofn)throw std::logic_error("unconsumed offer");
  return 1;
 }catch(const std::exception&e){r.failed=true;fprintf(stderr,"Independent observer: %s\n",e.what());return 0;}
}
