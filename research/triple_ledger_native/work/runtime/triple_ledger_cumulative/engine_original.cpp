// Single chronological quote stream. Frozen event scores are causal features only.
// No supplied exit ordinal, realized future value, coverage mask, or future exit timestamp.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <vector>
#include <limits>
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
struct Rec {int64_t t; int act,mark,age; double value;};
struct Order {int ord=-1;int64_t t=-1;};

#include "cooperative_trail.hpp"
#include "opportunity.hpp"
struct Position {hgtrail::Track trailing;int coop_bin=-1,coop_phase=-1,coop_h7=-1,coop_h9=-1,coop_pe=-1,coop_h7ord=-1; float coop_h7score=0,coop_h7prob=0,coop_h7adj=0,coop_h7bonus=0,coop_h9score=0,coop_e_gain=0,coop_e_benefit=0,coop_e_util=0,coop_e_adv=0,coop_e_rho=0,coop_e_seq=0,coop_cu=0,coop_cb=0,coop_cg=0; int coop_eord=-1,coop_cord=-1,coop_kind=-1;int i,f,s,units=1,phase=0,act7=0,act9=0,row7=0,rowE=0,anchor=-1,mark9=0,age9=0,sh=-1;int target=0,floor=std::numeric_limits<int>::min();int64_t due=0, session_flatten=INT64_MAX;Order order;bool gap=false,forced=false;double pred=0,margin=0,tail95=0;int tailmark=0;bool tailvalid=false; int protect=-1,protect_kind=-1,protect_mark=0,protect_age=0,protect_shadow=-1; double protect_close=0,protect_hold=0; int hi=INT32_MIN,lo=INT32_MAX,peak_j=-1,cliff_shadow=-1; unsigned seen=0; int prev_mark=0; int hold_anchor=-1,hold_act=0,hold_trend=0,hold_mark=0;bool hold_reached=false;bool prev_valid=false, override_seen=false; int64_t block_until=-1;};
// Observer is downstream of inherited decisions. It can never veto a pending exit.
constexpr int CF=56;
struct CoopRow{int32_t i,j;float x[CF];};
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
struct ReplayState {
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
 int next=0,skip_i=-1,lane_mode=0,rebound_i=-1; bool finalized=false,failed=false; size_t source_cursor=0;
 bool seqRoute=false;
 int chaincode=0;std::array<int,3> lastclose{};int chainpos=0;
 std::vector<Position> open;std::vector<Shadow> shadows;
 std::vector<int> active_shadows;std::array<std::deque<Rec>,2> actual,correct;std::vector<std::pair<int,Rec>> pend_actual,pend_correct;
 hgtrail::Learner trail;HoldBook hold;int cursor=0;double protection_floor=-1.,episode_debt=0.;bool episode_started=false;
 std::array<std::deque<CliffRecord>,2> ca,cc;std::vector<CliffRecord> pend_ca,pend_cc;double pending_debt=0.;std::vector<CliffShadow> cs;std::vector<int> active_cs;
 std::array<std::deque<Rec>,2> prot_actual,prot_correct;std::vector<std::pair<int,Rec>> pa,pc;
 std::vector<ProtectShadow> ps;std::vector<int> active_ps;std::deque<int64_t> attempts;
 RuntimeReplay rt;
 hg42::Sensing sense42;std::vector<float> sense42_features;std::vector<int64_t> sense42_clocks;
 hg43::Specialist sp43; std::vector<float> top43;
 hg41::Ledger dl41; std::vector<int64_t> dl41_views, dl41_authority; int dl41_mode=0;
 maxloss::Ledger loss_book; hg43::Specialist loss_specialist; std::vector<int64_t> loss_views;
 hg3::Framework reciprocal;
 hgadvanced::Source advanced;
 hgstage19::Observer stage19;
 hgpass::Observer passage;
 hgstruct::Observer structural;
 hgearly::Observer early;
 hgreceived::Observer received_lifecycle;
 hgroute3::Connection routes; const hgroute3::Frame* route_frames=nullptr; hgroute3::SourceCallback route_source=nullptr;
 int cap31_mode=0,cap31_cond=0,cap31_override_i=-1,cap31_override_action=-2;
 const float*cap31_scores=nullptr;const int8_t*cap31_old=nullptr;const int8_t*cap31_oracle=nullptr;double cap31_th[2]={0,0};
 std::vector<int8_t> cap31_chosen;std::vector<int64_t> cap31_trace;


 ReplayState(const Q*q_in, int n_in, int real_n_in, const int*f_in, const int8_t*side_in, int N_in, const int*off7_in, const int*j7_in, const int8_t*ch7_in, const int*off9_in, const int*j9_in, const float*score9_in, const float*pred9_in, const uint8_t*mask9_in, int mode_in, int lat_in, int risk_in, State*state_in, int64_t*out_in, int64_t*diag_in, const int*offE_in, const int*jE_in, const int8_t*eventE_in, const float*forecastE_in, double prior_mean_in, double loss_weight_in, double buffer_in, int earlyMode_in, int guard_in, int start_j_in):receipt(size_t(N_in)*COLS),evidence_out(size_t(rt_room)*12){
 q=q_in;n=n_in;real_n=real_n_in;f=f_in;side=side_in;N=N_in;off7=off7_in;j7=j7_in;ch7=ch7_in;off9=off9_in;j9=j9_in;score9=score9_in;pred9=pred9_in;mask9=mask9_in;mode=mode_in;lat=lat_in;risk=risk_in;offE=offE_in;jE=jE_in;eventE=eventE_in;forecastE=forecastE_in;prior_mean=prior_mean_in;loss_weight=loss_weight_in;buffer=buffer_in;earlyMode=earlyMode_in;guard=guard_in;start_j=start_j_in;
 if(!q||!f||!side||!state_in||!out_in||!diag_in||N<0||start_j<1||start_j>n||real_n>n||real_n<0)throw std::invalid_argument("bad inputs");
 if(coop_file||hgtrail::out||hgtrail::commits||collecting||rcollect||hggeo::mode||hgbranch::mode||hgchain::model_mode||hgtrail::variant>=11)throw std::invalid_argument("unsupported active configuration");
 st=*state_in;std::copy(out_in,out_in+size_t(N)*COLS,receipt.begin());std::copy(diag_in,diag_in+36,diagnostics.begin());
 lane_mode=hgtrail::mode;next=start_j;seqRoute=earlyMode==13;if(seqRoute)earlyMode=12;
 open.reserve(6);shadows.reserve(128);active_shadows.reserve(100);trail.quotes=q;hold.off=hold_off;hold.act=hold_actions;hold.trend=hold_trends;hold.pred=hold_pred;hold.mode=hold_mode;
 }
 struct Activation{ReplayState& a;int64_t* oldrt;Activation(ReplayState& x):a(x),oldrt(rt_results){a.bank.exchange();hgtrail::incremental_sink=hgtrail::mode?&a.episodes:nullptr;rt_results=a.evidence_out.data();}~Activation(){hgtrail::incremental_sink=nullptr;rt_results=oldrt;a.bank.exchange();}};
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
 auto close=[&](Position&p,int j){auto*r=row(p.i);int net=cash(q,p.f,j,p.s);dl41.settle(p.i,j,q[j].t,net);loss_book.settle(p.i,j,q[j].t,net);hold.close(p,net,q,j);trail.settle(p.trailing,p.i,p.f,p.s,j,q[j].t,p.units,net,p.gap||q[j].t-q[p.f].t>=MAXAGE,p.order.ord,p.order.t);
  if(cliff_mode>=6){
   if(p.cliff_shadow>=0){episode_started=true;if(net<0)protection_floor=std::max(protection_floor,st.bal);}
   if(episode_started)episode_debt=std::max(0.,episode_debt-p.units*net);
  }
  st.bal+=p.units*net;
  if(cliff_mode>=6&&protection_floor>=0&&st.bal>=protection_floor)protection_floor=-1.; if(seqRoute){chaincode=(chaincode*3+(net>0?2:net<0?1:0))%27;lastclose[chainpos++%3]=net;}r[1]=j;r[2]=p.order.ord;r[3]=p.order.t;r[4]=q[j].t;r[5]=p.units*net;r[6]=p.gap;r[7]=q[j].t-q[p.f].t>=MAXAGE;r[9]=p.act9;r[10]=p.forced;r[14]=1;diag[1]++;diag[2]+=r[7];diag[3]+=p.gap;diag[4]+=p.forced;
  if((earlyMode==4||earlyMode==8||earlyMode==11)&&p.protect_kind>=0){bool chosen=row(p.i)[15]==1;pa.push_back({p.s,{q[j].t,2*p.protect_kind+chosen,p.protect_mark,p.protect_age,std::clamp(net/100.-(chosen?p.protect_close:p.protect_hold),-5.,5.)}});diag[23]++;if(p.protect_shadow>=0){auto&z=ps[p.protect_shadow];z.actual_done=true;z.actual=net;}}
  if(p.cliff_shadow>=0){auto&v=cs[p.cliff_shadow];v.actual_done=true;v.actual=net;double error=util_cliff(v.reserve+net/100.)-util_cliff(v.reserve+v.mark);pend_ca.push_back({q[j].t,v.s,v.role,v.reserve,v.mark,v.age,std::clamp(error,-5.,5.)});cliff_actual_count++;}
  if(p.act9){pend_actual.push_back({p.s,{q[j].t,p.act9,p.mark9,p.age9,std::clamp(net/100.-p.pred,-5.,5.)}});diag[5]++;if(p.sh>=0){shadows[p.sh].actual_done=true;shadows[p.sh].actual=net;}}
 };
 auto choose9=[&](Position&p,int j,int mark){int i=p.i;auto lo=j9+off9[i],hi=j9+off9[i+1];auto it=std::lower_bound(lo,hi,j);if(it==hi||*it!=j){diag[8]++;return 0;}int h=it-j9;diag[9]++;double best=-1e30;int ac=0;int age=int(q[j].t-q[p.f].t);int64_t now=q[j].t;auto &ba=actual[p.s];auto &bc=correct[p.s];for(auto*b:{&ba,&bc})while(!b->empty()&&now-b->front().t>180000)b->pop_front();
  for(int a=1;a<13;a++){if(!mask9[h*13+a])continue;double score=score9[h*13+a];for(int w=0;w<4;w++){double sw=0,sv=0,cw=0,cv=0;for(auto it=ba.rbegin();it!=ba.rend();++it){if(now-it->t>W[w])break;if(it->act!=a)continue;double wt=std::exp(-std::abs(it->mark-mark)/150.-std::abs(it->age-age)/8000.);sw+=wt;sv+=wt*it->value;}for(auto it=bc.rbegin();it!=bc.rend();++it){if(now-it->t>W[w])break;if(it->act!=a)continue;double wt=std::exp(-std::abs(it->mark-mark)/150.-std::abs(it->age-age)/8000.);cw+=wt;cv+=wt*it->value;}score+=WT[w]*sv/(sw+6)+.25*WT[w]*cv/(cw+6);}
   if(score>=.15&&score>best){best=score;ac=a;}}
  if(ac){p.coop_h9score=best;p.pred=pred9[h*13+ac];p.mark9=mark;p.age9=age;p.anchor=j;Shadow sh;sh.i=i;sh.f=p.f;sh.s=p.s;sh.anchor=j;sh.mark=mark;sh.age=age;sh.due=q[p.f].t+CUT;int cushion=std::clamp((q[j].a-q[j].b)/2,5,30);for(int k=0;k<6;k++){int a=k+7;sh.alt[k].act=a;sh.alt[k].target=T9[a]+cushion;if((a-5)%2)sh.alt[k].floor=mark-std::max(45,mark/4);}p.sh=shadows.size();shadows.push_back(sh);active_shadows.push_back(p.sh);diag[10]++;}
  return ac;
 };
 for(int j=next;j<limit;j++){
  int route31_pick=-1; if(advanced.enabled())advanced.advance(q[j].t);
  if(cursor<N&&f[cursor]==j){
   const int k=cursor/2; if(cursor%2||N!=2*(N/2)||f[cursor+1]!=j||side[cursor]!=0||side[cursor+1]!=1||j<1)std::abort();
   const int64_t dt=q[j-1].t;
   if(sense42.enabled){if(sense42.ordinal!=j-1)throw std::logic_error("sensing frontier");sense42.fast.features(sense42_features.data()+180LL*k);auto sw=sense42.clocks.view();std::copy(sw.begin(),sw.end(),sense42_clocks.begin()+80LL*k);}
   if(dl41.enabled&&dl41.last>=0){auto v=dl41.view(j-1,dt);std::copy(v.begin(),v.end(),dl41_views.begin()+k*v.size());}
   if(loss_book.enabled&&loss_book.last>=0){auto v=loss_book.view(j-1,dt);std::copy(v.begin(),v.end(),loss_views.begin()+k*v.size());}
   const auto tier=hg::governor::tier(int64_t(std::llround(st.bal)));
   const int free=std::max(0,tier.slots-int(open.size()));int state=-1;
   int64_t remain=INT64_MAX;int pending=0;double eq=st.bal,margin=0;
   for(const auto&p:open){eq+=p.units*cash(q,p.f,j-1,p.s);margin+=p.margin;pending+=p.phase==3;
     const int64_t due=p.phase==3?p.order.t:std::min(p.due,p.session_flatten);remain=std::min(remain,std::max<int64_t>(0,due-dt));}
   if(free>0){int eqfree=cap31_mode==2?std::max(1,std::min(3,(3*free+tier.slots-1)/tier.slots)):std::min(3,free);
     state=eqfree==3?6:(eqfree-1)*3+(remain<5000?0:remain<15000?1:2);}
   int chosen=cap31_old[k];if(cap31_mode){chosen=-1;double best=0;if(state>=0)for(int s=0;s<2;s++){double v=cap31_scores[(7*k+state)*2+s]-cap31_th[s];if(v>best){best=v;chosen=s;}}}
   // Experimental plumbing probe: same admission, only direction changes on unanimous two-book contrast.
   if(dl41.enabled){int original=chosen,advice=-1;auto*v=dl41_views.data()+k*hg41::View{}.size()+10*20;
    // Compare per-unit actual signed cash, requiring observations for both sides. Virtual uses unique positive winners.
    if(v[0]>0&&v[1]>0){long double a=(long double)v[2]/v[0]-(long double)v[3]/v[1];int64_t b=v[11]-v[12];if(a>0&&b>0)advice=0;else if(a<0&&b<0)advice=1;}
    if(dl41_mode&&chosen>=0&&advice>=0&&!cap31_cond)chosen=advice;
    auto*d=dl41_authority.data()+3LL*k;d[0]=original;d[1]=advice;d[2]=chosen;
   }
   if(reciprocal.enabled()){
     std::array<float,84> peer_top{}; hg43::feature(sense42.clocks.q,int(sense42.clocks.q.size())-1,peer_top.data());
     reciprocal.learn(k,j-1,dt,sense42_features.data()+180LL*k,peer_top.data(),sense42.clocks.view(),dl41,loss_book);
     if(advanced.enabled())advanced.publish(k,j-1,dt,dl41,loss_book);
     if(routes.enabled()){hgroute3::Frame frame;if(route_source){if(route_source(k,j,j-1,dt,state,&frame)!=1)throw std::logic_error("original route source unavailable");}else frame=route_frames[k];routes.learn(k,j-1,dt,sense42_features.data()+180LL*k,peer_top.data(),frame,dl41,loss_book);if(advanced.enabled())advanced.bind_learning(k,reciprocal,routes);}
   }
   if(sp43.advice){auto*top=top43.data()+84LL*k;hg43::feature(sense42.clocks.q,int(sense42.clocks.q.size())-1,top);int s0=cap31_mode?state:sp43.original_state[k];chosen=sp43.decide(k,s0,chosen,j-1,dt,sense42_features.data()+180LL*k,top,dl41);}
   // Independent loss intelligence, uses exact original source learner and independent
   // destructive-target adviser bank. This is not cooperative decision authority.
   if(loss_specialist.advice){std::array<float,84> top{};hg43::feature(sense42.clocks.q,int(sense42.clocks.q.size())-1,top.data());int s0=cap31_mode?state:loss_specialist.original_state[k];(void)loss_specialist.decide(k,s0,chosen,j-1,dt,sense42_features.data()+180LL*k,top.data(),loss_book.learning_book());}
   if(k==cap31_override_i)chosen=cap31_override_action;
   cap31_chosen[k]=chosen;
   // Oracle allowed only in explicitly retrospective conditional benchmark.
   int actual=chosen;if(chosen>=0&&cap31_cond&&cap31_oracle[k]>=0)actual=cap31_oracle[k];
   auto*tr=cap31_trace.data()+12LL*k;tr[0]=j-1;tr[1]=tier.slots;tr[2]=open.size();tr[3]=pending;tr[4]=state;tr[5]=chosen;tr[6]=actual;tr[7]=std::llround(st.bal);tr[8]=std::llround(eq);tr[9]=std::llround(margin);tr[10]=remain;tr[11]=0;
   // Expiry only at received fill quote. Original legacy offers were already expiry-filtered.
   if(actual>=0){if(q[j].t-dt<=2000){route31_pick=cursor+actual;tr[11]=1;}else tr[11]=-1;}
  }
  int64_t now=q[j].t;if(advanced.enabled())advanced.receive(j,now,q[j].b,q[j].a);if(sense42.enabled)sense42.receive(j,q[j]);dl41.quote(j,now,q[j].b,q[j].a);loss_book.quote(j,now,q[j].b,q[j].a);rt.clock(j,now);if(hgtrail::mode)trail.mature(j);bool gap=j>0&&now-q[j-1].t>GAP;hold.observe(q,j); if(j<real_n){diag[0]++;st.quote_count++;}
  // Separate protective ledger: only matured prior-quote records are consumed.
  if(cliff_mode>=7){episode_debt+=pending_debt;pending_debt=0.;}for(auto&r:pend_ca)ca[r.side].push_back(r);pend_ca.clear();for(auto&r:pend_cc)cc[r.side].push_back(r);pend_cc.clear();
  for(size_t k=0;k<active_cs.size();){auto&v=cs[active_cs[k]];v.gap|=gap;
    if(!v.alt_done&&!v.gap&&now>v.due&&now>=v.due+delay_for(v.f,v.s)&&now<v.deadline&&j>v.anchor){v.alt=cash(q,v.f,j,v.s);v.alt_done=true;}
    if(v.gap||now>=v.deadline||(v.alt_done&&v.actual_done)){
      if(!v.gap&&v.alt_done&&v.actual_done&&v.alt>std::max(0,v.actual)){double regret=util_cliff(v.reserve+v.alt/100.)-util_cliff(v.reserve+v.actual/100.);pend_cc.push_back({now,v.s,v.role,v.reserve,v.mark,v.age,std::clamp(regret,0.,5.)});cliff_correct_count++;if(cliff_mode>=7)pending_debt+=v.alt-v.actual;}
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
   if(sh.gap||age>=MAXAGE){if(!sh.gap&&sh.actual_done){int best=std::max(0,sh.actual),a=0;for(auto&alt:sh.alt)if(alt.done&&alt.val>best){best=alt.val;a=alt.act;}if(a){pend_correct.push_back({sh.s,{now,a,sh.mark,sh.age,std::min(5.,(best-sh.actual)/100.)}});diag[6]++;}}active_shadows[k]=active_shadows.back();active_shadows.pop_back();}else ++k;
  }
  // Timed orders may become due between ticks. On an observed tick, execute pending orders first.
  for(size_t k=0;k<open.size();){auto&p=open[k];p.gap|=gap;int64_t cap=q[p.f].t+CUT;
   // E06 stale-quote watchdog. Simulated independent timer at last observed quote + 2s.
   // Use only the previous observed mark. A resumed quote may witness a fill, never a fabricated quote.
   if(watchdog_enabled&&gap&&p.phase!=3&&j>p.f){const int64_t stale=q[j-1].t+GAP;
     if(stale<p.due&&stale<p.session_flatten&&stale<cap){timer(p,stale);++watchdog_requests;}}
   if(earlyMode==12&&risk&&gap&&p.phase!=3&&j>p.f){int64_t stale=q[j-1].t+GAP;double need=(q[j-1].a/leverage+q[j-1].a-q[j-1].b+2)/100.;double reserve=st.bal/(100.*p.units)-need;if(stale<p.due&&reserve<buffer&&cash(q,p.f,j-1,p.s)<0){timer(p,stale);row(p.i)[15]=2;diag[22]++;}}
   if(p.phase!=3&&now>=p.session_flatten&&p.session_flatten<p.due){timer(p,p.session_flatten);++session_requests;}if(p.phase!=3&&now>=p.due)timer(p,p.due);if(guard&&p.phase==3&&now-q[p.f].t>=MAXAGE&&!ready(p.order,j,now,delay_for(p.f,p.s)))diag[21]++;if(ready(p.order,j,now,delay_for(p.f,p.s))){close(p,j);open.erase(open.begin()+k);continue;}++k;}
  // Account metrics and existing archived 1:50 / 50% stress rules (separate risk scenarios).
  auto eqm=mark_equity(j);
  if(risk&&eqm.second>0&&eqm.first<=.5*eqm.second){auto it=std::min_element(open.begin(),open.end(),[&](auto&a,auto&b){return a.units*cash(q,a.f,j,a.s)<b.units*cash(q,b.f,j,b.s);});if(it!=open.end()&&it->phase!=3){it->forced=true;request(*it,j,now);diag[11]++;}}
  // Protective proposal at a causal structural event. Never change inherited model coefficients.
  for(auto&p:open){if(p.phase==3)continue;int i=p.i,mark=cash(q,p.f,j,p.s);int64_t cap=q[p.f].t+CUT;if(j<=p.f)continue;
   
   // Observe the entire position prefix; candidate authority is restricted to one fragile position.
   if(p.peak_j<0){p.hi=p.lo=cash(q,p.f,p.f,p.s);p.peak_j=p.f;}
   if(mark>p.hi){p.hi=mark;p.peak_j=j;}p.lo=std::min(p.lo,mark);
   auto capture=[&](){if(!coop_file||p.phase==3)return;int age=int(now-q[p.f].t),bin=age/1500;if(age<250||age>=CUT)return;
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
    coop_buf.push_back(rr);++coop_rows;if(coop_buf.size()>=8192)flush_coop();};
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
        int act=-1;if(rchanged<rmax){if(i==ri&&j==rj)act=ra;else if(release_cb)act=release_cb(v,RF,rchanged);}
        // 0 = baseline, 1 = release close, 2 = veto this discretionary exit for this position.
        if(act==1&&!inherited){take=true;p.override_seen=true;++rchanged;}
        if(act==2&&inherited){take=false;p.override_seen=true;p.block_until=std::numeric_limits<int64_t>::max();++rchanged;}
       }
      }
      p.coop_cord=j;p.coop_cu=u;p.coop_cb=b;p.coop_cg=g;
      if(take&&cliff_mode>=5){CliffShadow v{p.f,p.s,role,j,reserve,x[2],x[1],std::min(p.due,q[p.f].t+CUT),q[p.f].t+MAXAGE};p.cliff_shadow=cs.size();cs.push_back(v);active_cs.push_back(p.cliff_shadow);}
      if(take){request(p,j,now);++new_count;continue;}
    }
   }
   while(p.rowE<offE[i+1]&&jE[p.rowE]<j)++p.rowE;
   if(earlyMode&&!p.gap&&p.rowE<offE[i+1]&&jE[p.rowE]==j){
    int h=p.rowE,kind=eventE[h],age=int(now-q[p.f].t);const float*z=forecastE+(seqRoute?65:60)*int64_t(h);float local[60];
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
    if(exit){request(p,j,now);row(i)[15]=1;diag[19]++;diag[27+kind]++;if((earlyMode==4||earlyMode==8||earlyMode==11)){ProtectShadow sh{p.s,p.f,kind,mark,age,cap,q[p.f].t+MAXAGE};p.protect_shadow=ps.size();ps.push_back(sh);active_ps.push_back(p.protect_shadow);}continue;}
   }
   if(p.phase==2){if(mark>=p.target||mark<=p.floor)request(p,j,now);continue;}
   while(p.row7<off7[i+1]&&j7[p.row7]<j)++p.row7;bool anchor=p.row7<off7[i+1]&&j7[p.row7]==j;
   if(p.phase==1){if(mark<p.target)continue;p.hold_reached=true;int old=t7(p.act7),idx=old==200?1:old==300?2:3;int a=anchor&&!p.gap?(hold.enabled()?hold.choose(p,p.row7,j,q,old,ch7[p.row7*4+idx]):ch7[p.row7*4+idx]):0;if(a){commit7(p,a,now,cap);row(i)[8]++;continue;}
    int ac=(mode==2&&!p.gap&&mark>=100&&mark<500)?choose9(p,j,mark):0;if(ac)contract9(p,ac,mark,q[j].a-q[j].b,now,cap);else request(p,j,now);continue;}
   if(mode>0&&anchor&&!p.gap){int a=hold.enabled()?hold.choose(p,p.row7,j,q,0,ch7[p.row7*4]):ch7[p.row7*4];if(a){commit7(p,a,now,cap);row(i)[8]++;}}
  }
  // Frozen approved entry requests were issued on previous quote. Execute only here, never prefilter by coverage.
  while(cursor<N&&f[cursor]==j){int i=cursor++;if(i!=route31_pick){row(i)[0]=6;continue;}if(rt.start_needed(i))rt.begin(i,side[i],now,rt_eq(j));if(earlyMode>=3)attempts.push_back(now);auto*r=row(i);r[12]=j-1;r[11]=side[i]?q[j].b:q[j].a;diag[12]++;if(i==skip_i){r[0]=6;continue;}const SessionWindow* sw=nullptr;if(window_count){sw=session_at(now);const auto* dw=session_at(q[j-1].t);if(!sw||sw!=dw||now>=sw->entry_end){r[0]=5;++session_denied;continue;}}if(guard&&std::any_of(open.begin(),open.end(),[&](const Position&p){return now-q[p.f].t>=MAXAGE;})){r[0]=2;diag[20]++;diag[13]++;continue;}const auto tier=cap_mode==2?hg::governor::tier(int64_t(std::llround(st.bal))):hg::governor::Tier{1,cap_mode==1&&st.bal<10000000.?1:3};if(tier.slots<=0||open.size()>=size_t(tier.slots)){r[0]=2;diag[13]++;continue;}double margin=r[11]*tier.units/leverage;eqm=mark_equity(j);int mark0=tier.units*cash(q,j,j,side[i]);if(risk&&(st.bal<=0||eqm.first+mark0<eqm.second+margin)){r[0]=3;diag[14]++;continue;}// Separate account admission authority, no change to the scheduled signal or side.
    if((policy&1)&&risk&&seqRoute&&open.empty()){double reserve=(eqm.first+mark0-margin)/(100.*tier.units);if(reserve<buffer&&reserve<=40.&&utility_at(entry_util+5LL*i,reserve)<0){r[0]=4;diag[25]++;continue;}}
    Position p;p.i=i;p.f=j;p.s=side[i];p.row7=off7[i];p.rowE=offE[i];p.due=now+CUT;if(sw)p.session_flatten=sw->flatten;p.margin=margin;p.units=tier.units;r[16]=tier.units;r[0]=1;r[13]=open.size()+1;open.push_back(p);dl41.fill(i,j,now,q[j].b,q[j].a,p.s,p.units);loss_book.fill(i,j,now,q[j].b,q[j].a,p.s,p.units);diag[15]++;mark_equity(j);}
  if(rt.finish_needed(now))rt.finish(j,now,rt_eq(j),row);
  if(received_lifecycle.enabled())received_lifecycle.receive(q,j,dl41);
  if(early.enabled())early.receive(j,now,q[j].b,q[j].a);
  if(structural.enabled())structural.receive(j,now,q[j].b,q[j].a);
  if(passage.enabled())passage.receive(j,now,q[j].b,q[j].a);
  if(stage19.enabled())stage19.receive(j,now,q[j].b,q[j].a);
 }
 next=limit;
 }
 void finish(){if(finalized||failed||next!=n)throw std::invalid_argument("premature finish");Activation active(*this);auto*out=receipt.data();auto*diag=diagnostics.data();auto row=[&](int i){return out+int64_t(i)*COLS;};
  for(auto&p:open){row(p.i)[6]=p.gap;row(p.i)[2]=p.order.ord;row(p.i)[3]=p.order.t;diag[16]++;}std::copy(hold.stats,hold.stats+8,hold_stats);diag[17]=cursor;diag[18]=open.size();

 rt.finish_state();finalized=true;
 }
 void expose(State* s,int64_t* o,int64_t* d)const{*s=st;std::copy(receipt.begin(),receipt.end(),o);std::copy(diagnostics.begin(),diagnostics.end(),d);}
};
extern "C" void* hg_event_begin(const Q*q,int n,int real_n,const int*f,const int8_t*side,int N,const int*off7,const int*j7,const int8_t*ch7,const int*off9,const int*j9,const float*score9,const float*pred9,const uint8_t*mask9,int mode,int lat,int risk,State*state,int64_t*out,int64_t*diag,const int*offE,const int*jE,const int8_t*eventE,const float*forecastE,double prior_mean,double loss_weight,double buffer,int earlyMode,int guard,int start_j){std::lock_guard<std::mutex> lk(event_mutex);try{return new ReplayState(q,n,real_n,f,side,N,off7,j7,ch7,off9,j9,score9,pred9,mask9,mode,lat,risk,state,out,diag,offE,jE,eventE,forecastE,prior_mean,loss_weight,buffer,earlyMode,guard,start_j);}catch(const std::exception& e){fprintf(stderr,"begin: %s\n",e.what());return nullptr;}}
extern "C" void* hg_event_clone(void* p){std::lock_guard<std::mutex> lk(event_mutex);try{if(!p||static_cast<ReplayState*>(p)->finalized||static_cast<ReplayState*>(p)->failed)return nullptr;return new ReplayState(*static_cast<ReplayState*>(p));}catch(...){return nullptr;}}
extern "C" int hg_event_advance(void* p,int limit){std::lock_guard<std::mutex> lk(event_mutex);if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.trail.online||a.failed||a.finalized||limit<a.next||limit>a.n)return 0;try{a.advance(limit);return 1;}catch(const std::exception&e){a.failed=true;fprintf(stderr,"advance: %s\n",e.what());return 0;}}
extern "C" int hg_event_skip(void* p,int i){std::lock_guard<std::mutex> lk(event_mutex);if(!p)return 0;auto& a=*static_cast<ReplayState*>(p);if(a.finalized||a.skip_i>=0||i<a.cursor||i>=a.N||a.f[i]<a.next)return 0;a.skip_i=i;return 1;}
extern "C" int hg_event_finish(void* p){std::lock_guard<std::mutex> lk(event_mutex);try{if(!p)return 0;static_cast<ReplayState*>(p)->finish();return 1;}catch(const std::exception& e){fprintf(stderr,"finish: %s\n",e.what());return 0;}}
extern "C" int hg_event_read(void* p,State* s,int64_t* o,int64_t* d){std::lock_guard<std::mutex> lk(event_mutex);if(!p||!s||!o||!d)return 0;static_cast<ReplayState*>(p)->expose(s,o,d);return 1;}
extern "C" int hg_event_frontier(void* p){return p?static_cast<ReplayState*>(p)->next:-1;}
extern "C" int hg_event_episode_count(void* p){return p?static_cast<ReplayState*>(p)->episodes.size():-1;}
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
extern "C" int dl41_read(void*ptr,int64_t*out,int n){if(!ptr||!out)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(size_t(n)!=a.dl41.size())return 0;for(size_t i=0;i<a.dl41.size();++i){auto r=a.dl41.row_at(i);std::copy(r.begin(),r.end(),out);out+=r.size();}return 1;}
extern "C" int dl41_views(void*ptr,int64_t*out,int n){if(!ptr||!out)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(size_t(n)!=a.dl41_views.size())return 0;std::copy(a.dl41_views.begin(),a.dl41_views.end(),out);return 1;}
extern "C" int64_t dl41_stat(void*ptr,int k){if(!ptr)return -1;auto&a=static_cast<ReplayState*>(ptr)->dl41;return k==0?a.quote_count:k==1?a.max_pending:a.pending.size();}

extern "C" int hg42_enable(void*ptr){if(!ptr)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(a.next!=a.start_j||!a.dl41.enabled||a.sense42.enabled||a.N%2)return 0;a.sense42.warm(a.q,a.start_j);a.sense42_features.assign(180LL*(a.N/2),0);a.sense42_clocks.assign(80LL*(a.N/2),0);return 1;}
extern "C" int hg42_read(void*ptr,float*f,int64_t*c,int n){if(!ptr||!f||!c)return 0;auto&a=*static_cast<ReplayState*>(ptr);if(!a.sense42.enabled||n!=a.N/2)return 0;std::copy(a.sense42_features.begin(),a.sense42_features.end(),f);std::copy(a.sense42_clocks.begin(),a.sense42_clocks.end(),c);return 1;}

extern "C" int sp43_init(void*p,int m,const float*a,const int8_t*st,const int8_t*g,const int8_t*l){if(!p||m<0||m>16||!a||!st||!g||!l)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.sense42.enabled||r.sp43.advice)return 0;r.sp43.init(r.N/2,m,a,st,g,l);r.top43.assign(84LL*(r.N/2),0);return 1;}
extern "C" int sp43_read(void*p,double*t,float*g,int n){if(!p||!t||!g)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=r.N/2||!r.sp43.advice)return 0;std::copy(r.sp43.trace.begin(),r.sp43.trace.end(),t);std::copy(r.top43.begin(),r.top43.end(),g);return 1;}

extern "C" int sp46_read_early(void*p,int64_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.dl41.perfect.size()))return 0;for(int i=0;i<n;i++){const auto&v=r.dl41.perfect[i];auto*z=out+8LL*i;z[0]=v.early_mature;z[1]=v.early_covered;z[2]=v.early_peak[0];z[3]=v.early_peak[1];z[4]=v.early_exit[0];z[5]=v.early_exit[1];z[6]=v.first_positive[0];z[7]=v.first_positive[1];}return 1;}

extern "C" int sp49_read_persistence(void*p,int32_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.dl41.perfect.size()))return 0;for(int i=0;i<n;i++){const auto&v=r.dl41.perfect[i];for(int h=0;h<2;h++)for(int sd=0;sd<2;sd++){auto z=v.persistence[h][sd].receipt();std::copy(z.begin(),z.end(),out+32LL*i+16*h+8*sd);}}return 1;}

extern "C" int sp49_read_executable(void*p,int64_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.dl41.perfect.size()))return 0;for(int i=0;i<n;i++)for(int h=0;h<2;h++)for(int sd=0;sd<2;sd++){const auto&e=r.dl41.perfect[i].executable[h][sd];auto*z=out+40LL*i+20*h+10*sd;z[0]=e.request;z[1]=e.request_ms;for(int l=0;l<4;l++){z[2+l]=e.settle[l];z[6+l]=e.cash[l];}}return 1;}

// Third ledger native readouts. No write or switch of original selected direction.
extern "C" int ml_count(void*p){return p?static_cast<ReplayState*>(p)->loss_book.size():-1;}
extern "C" int ml_read(void*p,int64_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.loss_book.size()))return 0;for(int i=0;i<n;i++){auto v=r.loss_book.signed_row(i);std::copy(v.begin(),v.end(),out+23LL*i);}return 1;}
extern "C" int ml_views(void*p,int64_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.loss_views.size()))return 0;std::copy(r.loss_views.begin(),r.loss_views.end(),out);return 1;}
extern "C" int ml_early(void*p,int64_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.loss_book.size()))return 0;for(int i=0;i<n;i++){const auto&v=r.loss_book.virtual_at(i);auto*z=out+8LL*i;z[0]=v.early_mature;z[1]=v.early_covered;z[2]=v.early_exit[0]>=0?-v.early_peak[0]:hg41::none;z[3]=v.early_exit[1]>=0?-v.early_peak[1]:hg41::none;z[4]=v.early_exit[0];z[5]=v.early_exit[1];z[6]=v.first_positive[0];z[7]=v.first_positive[1];}return 1;}
extern "C" int ml_persistence(void*p,int32_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.loss_book.size()))return 0;for(int i=0;i<n;i++){const auto&v=r.loss_book.virtual_at(i);for(int h=0;h<2;h++)for(int sd=0;sd<2;sd++){auto z=v.persistence[h][sd].receipt();std::copy(z.begin(),z.end(),out+32LL*i+16*h+8*sd);}}return 1;}
extern "C" int ml_executable(void*p,int64_t*out,int n){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=int(r.loss_book.size()))return 0;for(int i=0;i<n;i++)for(int h=0;h<2;h++)for(int sd=0;sd<2;sd++){const auto&e=r.loss_book.virtual_at(i).executable[h][sd];auto*z=out+40LL*i+20*h+10*sd;z[0]=e.request;z[1]=e.request_ms;for(int l=0;l<4;l++){z[2+l]=e.settle[l];z[6+l]=-e.cash[l];}}return 1;}
extern "C" int ml_specialist_init(void*p,int m,const float*a,const int8_t*st,const int8_t*g,const int8_t*l){if(!p||m<0||m>16||!a||!st||!g||!l)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.sense42.enabled||!r.loss_book.enabled||r.loss_specialist.advice)return 0;r.loss_specialist.init(r.N/2,m,a,st,g,l);return 1;}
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
