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
struct Q {int64_t t; int32_t b,a;};
static_assert(sizeof(Q)==16);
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
extern "C" void stream(const Q*q,int n,int real_n,const int*f,const int8_t*side,int N,const int*off7,const int*j7,const int8_t*ch7,const int*off9,const int*j9,const float*score9,const float*pred9,const uint8_t*mask9,int mode,int lat,int risk,State*state,int64_t*out,int64_t*diag,const int*offE,const int*jE,const int8_t*eventE,const float*forecastE,double prior_mean,double loss_weight,double buffer,int earlyMode,int guard,int start_j){
 // Stress schedule only; the decision models never receive the realized assigned delay.
 auto delay_for=[&](int f0,int s0){if(lat>=0)return lat;uint64_t x=uint64_t(q[f0].t)+uint64_t(f0)*0x9e3779b97f4a7c15ULL+uint64_t(s0);x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;x=(x^(x>>27))*0x94d049bb133111ebULL;x^=x>>31;constexpr int ds[]={0,250,1000,2000};return ds[x&3];};
 bool seqRoute=earlyMode==13; if(seqRoute)earlyMode=12;
 int chaincode=0;std::array<int,3> lastclose{};int chainpos=0;
 std::vector<Position> open;open.reserve(6);std::vector<Shadow> shadows;shadows.reserve(128); // stable indices until end of month
 std::vector<int> active_shadows;active_shadows.reserve(100);std::array<std::deque<Rec>,2> actual,correct;std::vector<std::pair<int,Rec>> pend_actual,pend_correct;
 hgtrail::Learner trail; trail.quotes=q; HoldBook hold;hold.off=hold_off;hold.act=hold_actions;hold.trend=hold_trends;hold.pred=hold_pred;hold.mode=hold_mode;int cursor=0; State &st=*state; double protection_floor=-1., episode_debt=0.; bool episode_started=false;
 std::array<std::deque<CliffRecord>,2> ca,cc;std::vector<CliffRecord> pend_ca,pend_cc; double pending_debt=0.;std::vector<CliffShadow> cs;std::vector<int> active_cs;
 auto adapt_cliff=[&](std::deque<CliffRecord>&book,int role,double reserve,double mark,double age,int64_t now){while(!book.empty()&&now-book.front().t>180000)book.pop_front();double result=0;for(int w=0;w<4;w++){double sw=0,sv=0;for(auto it=book.rbegin();it!=book.rend();++it){if(now-it->t>W[w])break;if(it->role!=role)continue;double weight=std::exp(-std::abs(it->reserve-reserve)/2.-std::abs(it->mark-mark)-std::abs(it->age-age)/5.);sw+=weight;sv+=weight*it->value;}result+=WT[w]*sv/(sw+12.);}return result;};
 std::array<std::deque<Rec>,2> prot_actual,prot_correct;
 std::vector<std::pair<int,Rec>> pa,pc;
 std::vector<ProtectShadow> ps;std::vector<int> active_ps;std::deque<int64_t> attempts;
 const double thresholds[]={-50,-20,-10,-5,-3,-2,-1,-.5,0,.5,1,2,3,5,10,20,50};
 auto cdf=[&](const float*arr,double x){if(x<thresholds[0])return 0.;if(x>thresholds[16])return 1.;auto hi=std::lower_bound(thresholds,thresholds+17,x)-thresholds;if(hi==0)return double(arr[0]);double w=(x-thresholds[hi-1])/(thresholds[hi]-thresholds[hi-1]);return (1-w)*arr[hi-1]+w*arr[hi];};
 auto adjust=[&](int side,int kind,int mark,int age,int64_t now,bool isclose){auto &book=prot_actual[side];while(!book.empty()&&now-book.front().t>180000)book.pop_front();double out=0;for(int w=0;w<4;w++){double sw=0,sv=0;for(auto it=book.rbegin();it!=book.rend();++it){if(now-it->t>W[w])break;if(it->act!=2*kind+isclose)continue;double a=std::exp(-std::abs(it->mark-mark)/100.-std::abs(it->age-age)/5000.);sw+=a;sv+=a*it->value;}out+=WT[w]*sv/(sw+12);}return out;};
 auto regret=[&](int side,int kind,int mark,int age,int64_t now){auto &book=prot_correct[side];while(!book.empty()&&now-book.front().t>180000)book.pop_front();double out=0;for(int w=0;w<4;w++){double sw=0,sv=0;for(auto it=book.rbegin();it!=book.rend();++it){if(now-it->t>W[w])break;if(it->act!=kind)continue;double a=std::exp(-std::abs(it->mark-mark)/100.-std::abs(it->age-age)/5000.);sw+=a;sv+=a*it->value;}out+=WT[w]*sv/(sw+12);}return out;};
 auto row=[&](int i){return out+int64_t(i)*COLS;};
 auto mark_equity=[&](int j){double eq=st.bal,margin=0;for(auto &p:open){eq+=p.units*cash(q,p.f,j,p.s);margin+=p.margin;} st.peak=std::max(st.peak,eq);st.min_eq=std::min(st.min_eq,eq);st.max_dd=std::max(st.max_dd,st.peak-eq);if(st.peak>0)st.max_dd_pct=std::max(st.max_dd_pct,100*(st.peak-eq)/st.peak);st.min_bal=std::min(st.min_bal,st.bal);st.max_margin=std::max(st.max_margin,margin);st.max_open=std::max(st.max_open,double(open.size()));st.min_free=std::min(st.min_free,eq-margin);if(margin>0)st.min_level=std::min(st.min_level,100*eq/margin);return std::pair<double,double>(eq,margin);};
 auto close=[&](Position&p,int j){auto*r=row(p.i);int net=cash(q,p.f,j,p.s);hold.close(p,net,q,j);trail.settle(p.trailing,p.i,p.f,p.s,j,q[j].t,p.units,net,p.gap||q[j].t-q[p.f].t>=MAXAGE,p.order.ord,p.order.t);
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
 for(int j=start_j;j<n;j++){
  int64_t now=q[j].t;if(hgtrail::mode)trail.mature(j);bool gap=j>0&&now-q[j-1].t>GAP;hold.observe(q,j); if(j<real_n){diag[0]++;st.quote_count++;}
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
  while(cursor<N&&f[cursor]==j){int i=cursor++;if(earlyMode>=3)attempts.push_back(now);auto*r=row(i);r[12]=j-1;r[11]=side[i]?q[j].b:q[j].a;diag[12]++;const SessionWindow* sw=nullptr;if(window_count){sw=session_at(now);const auto* dw=session_at(q[j-1].t);if(!sw||sw!=dw||now>=sw->entry_end){r[0]=5;++session_denied;continue;}}if(guard&&std::any_of(open.begin(),open.end(),[&](const Position&p){return now-q[p.f].t>=MAXAGE;})){r[0]=2;diag[20]++;diag[13]++;continue;}const auto tier=cap_mode==2?hg::governor::tier(int64_t(std::llround(st.bal))):hg::governor::Tier{1,cap_mode==1&&st.bal<10000000.?1:3};if(tier.slots<=0||open.size()>=size_t(tier.slots)){r[0]=2;diag[13]++;continue;}double margin=r[11]*tier.units/leverage;eqm=mark_equity(j);int mark0=tier.units*cash(q,j,j,side[i]);if(risk&&(st.bal<=0||eqm.first+mark0<eqm.second+margin)){r[0]=3;diag[14]++;continue;}// Separate account admission authority, no change to the scheduled signal or side.
    if((policy&1)&&risk&&seqRoute&&open.empty()){double reserve=(eqm.first+mark0-margin)/(100.*tier.units);if(reserve<buffer&&reserve<=40.&&utility_at(entry_util+5LL*i,reserve)<0){r[0]=4;diag[25]++;continue;}}
    Position p;p.i=i;p.f=j;p.s=side[i];p.row7=off7[i];p.rowE=offE[i];p.due=now+CUT;if(sw)p.session_flatten=sw->flatten;p.margin=margin;p.units=tier.units;r[16]=tier.units;r[0]=1;r[13]=open.size()+1;open.push_back(p);diag[15]++;mark_equity(j);}
 }
 for(auto&p:open){row(p.i)[6]=p.gap;row(p.i)[2]=p.order.ord;row(p.i)[3]=p.order.t;diag[16]++;}std::copy(hold.stats,hold.stats+8,hold_stats);diag[17]=cursor;diag[18]=open.size();
}
