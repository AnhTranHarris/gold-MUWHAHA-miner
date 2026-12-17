// Single chronological quote stream. Frozen event scores are causal features only.
// No supplied exit ordinal, realized future value, coverage mask, or future exit timestamp.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <vector>
#include <limits>
struct Q {int64_t t; int32_t b,a;};
static_assert(sizeof(Q)==16);
constexpr int CUT=26500, MAXAGE=30000, GAP=2000;
constexpr int H7[]={250,500,1000,2000,5000,10000,30000};
constexpr int T7[]={0,100,200,300,500};
constexpr int H9[]={500,2000,5000,10000}; // verified against original peak.cpp below
constexpr int T9[]={0,0,0,0,0,300,300,500,500,700,700,1000,1000};
constexpr int W[]={7000,14000,45000,180000}; constexpr double WT[]={.4,.3,.2,.1};
int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
struct Rec {int64_t t; int act,mark,age; double value;};
struct Order {int ord=-1;int64_t t=-1;};
struct Position {int i,f,s,phase=0,act7=0,act9=0,row7=0,rowE=0,anchor=-1,mark9=0,age9=0,sh=-1;int target=0,floor=std::numeric_limits<int>::min();int64_t due=0;Order order;bool gap=false,forced=false;double pred=0,margin=0,tail95=0;int tailmark=0;bool tailvalid=false;int ea=-1,eb=-1,es=-1;double ep=0,ev=0,em=0;};
struct Alt {int act=0,target=0,floor=std::numeric_limits<int>::min();Order order;bool done=false;int val=0;};
struct Shadow {int i,f,s,anchor,mark,age;int64_t due;bool gap=false,actual_done=false;int actual=0;std::array<Alt,6> alt;};
struct ERec {int64_t t; int action; double cashres,winres,regret;};
struct EShadow {int f,s,b;int64_t due;bool actual_done=false,gap=false,alt_done=false;int actual=0,alt=0;};
struct State { // cents unless percent
 double bal,peak,min_eq,max_dd,max_dd_pct,min_bal,min_free,min_level,max_margin,max_open,quote_count;
};
constexpr int COLS=16; // accepted status, exit ord, request ord/ms, exit ms, net, gap, late, commits7, act9, forced, fill price, decision ord, max open at entry, known
void request(Position&p,int j,int64_t now){p.phase=3;p.order={j,now};}
void timer(Position&p,int64_t due){p.phase=3;p.order={-1,due};}
bool ready(const Order&o,int j,int64_t now,int latency){return o.t>=0 && (o.ord>=0?j>o.ord:now>o.t) && now>=o.t+latency;}
int t7(int a){return T7[(a-1)/14];}
void commit7(Position&p,int act,int64_t now,int64_t cap){p.phase=1;p.act7=act;p.target=t7(act)+(((act-1)/7)%2)*15;p.due=std::min(cap,now+H7[(act-1)%7]);}
void contract9(Position&p,int act,int mark,int spread,int64_t now,int64_t cap){p.phase=2;p.act9=act;p.target=act>=5?T9[act]+std::clamp(spread/2,5,30):std::numeric_limits<int>::max();p.floor=(act>=5&&(act-5)%2)?mark-std::max(45,mark/4):std::numeric_limits<int>::min();p.due=act<=4?std::min(cap,now+H9[act-1]):cap;}
extern "C" void stream(const Q*q,int n,int real_n,const int*f,const int8_t*side,int N,const int*off7,const int*j7,const int8_t*ch7,const int*off9,const int*j9,const float*score9,const float*pred9,const uint8_t*mask9,int mode,int lat,int risk,State*state,int64_t*out,int64_t*diag,const int*offE,const int*jE,const uint8_t*gateE,const float*forecastE,const float*tailE,int earlyMode,int guard,int start_j){
 std::vector<Position> open;open.reserve(3);std::vector<Shadow> shadows;shadows.reserve(128); // stable indices until end of month
 std::vector<int> active_shadows;active_shadows.reserve(100);std::array<std::deque<Rec>,2> actual,correct;std::vector<std::pair<int,Rec>> pend_actual,pend_correct;
 int cursor=0; State &st=*state;
 std::array<std::deque<ERec>,18> ebk;std::vector<std::pair<int,ERec>> epend;
 std::vector<EShadow> esh;std::vector<int> esactive;
 auto bucket=[](int s,int age,int mark){return s*9+(age<5000?0:age<14000?1:2)*3+(mark>=-50?0:mark>=-100?1:2);};
 auto correction=[&](int b,int64_t now){std::array<double,3> r{};auto&book=ebk[b];while(!book.empty()&&now-book.front().t>180000)book.pop_front();
  double n[4][3]={},sum[4][3]={},win[4]={};for(auto &v:book){for(int w=0;w<4;w++)if(now-v.t<=W[w]){n[w][v.action]++;sum[w][v.action]+=v.action==2?v.regret:v.cashres;if(v.action==0)win[w]+=v.winres;}}
  for(int w=0;w<4;w++){r[0]+=WT[w]*(sum[w][1]/(n[w][1]+6)-sum[w][0]/(n[w][0]+6)-.25*sum[w][2]/(n[w][2]+6));r[1]+=WT[w]*win[w]/(n[w][0]+6);r[2]+=WT[w]*.25*n[w][2]/(n[w][2]+6);}return r;};
 auto row=[&](int i){return out+int64_t(i)*COLS;};
 auto mark_equity=[&](int j){double eq=st.bal,margin=0;for(auto &p:open){eq+=cash(q,p.f,j,p.s);margin+=p.margin;} st.peak=std::max(st.peak,eq);st.min_eq=std::min(st.min_eq,eq);st.max_dd=std::max(st.max_dd,st.peak-eq);if(st.peak>0)st.max_dd_pct=std::max(st.max_dd_pct,100*(st.peak-eq)/st.peak);st.min_bal=std::min(st.min_bal,st.bal);st.max_margin=std::max(st.max_margin,margin);st.max_open=std::max(st.max_open,double(open.size()));st.min_free=std::min(st.min_free,eq-margin);if(margin>0)st.min_level=std::min(st.min_level,100*eq/margin);return std::pair<double,double>(eq,margin);};
 auto close=[&](Position&p,int j){auto*r=row(p.i);int net=cash(q,p.f,j,p.s);st.bal+=net;r[1]=j;r[2]=p.order.ord;r[3]=p.order.t;r[4]=q[j].t;r[5]=net;r[6]=p.gap;r[7]=q[j].t-q[p.f].t>=MAXAGE;r[9]=p.act9;r[10]=p.forced;r[14]=1;diag[1]++;diag[2]+=r[7];diag[3]+=p.gap;diag[4]+=p.forced;
  if(earlyMode==10&&p.ea>=0){bool early=p.es>=0;double v=net/100.;epend.push_back({p.eb,{q[j].t,early?1:0,std::clamp(v-(early?p.em:p.ev),-5.,5.),early?0.:double(net>0)-p.ep,0.}});diag[23]++;if(early){esh[p.es].actual_done=true;esh[p.es].actual=net;}}
  if(p.act9){pend_actual.push_back({p.s,{q[j].t,p.act9,p.mark9,p.age9,std::clamp(net/100.-p.pred,-5.,5.)}});diag[5]++;if(p.sh>=0){shadows[p.sh].actual_done=true;shadows[p.sh].actual=net;}}
 };
 auto choose9=[&](Position&p,int j,int mark){int i=p.i;auto lo=j9+off9[i],hi=j9+off9[i+1];auto it=std::lower_bound(lo,hi,j);if(it==hi||*it!=j){diag[8]++;return 0;}int h=it-j9;diag[9]++;double best=-1e30;int ac=0;int age=int(q[j].t-q[p.f].t);int64_t now=q[j].t;auto &ba=actual[p.s];auto &bc=correct[p.s];for(auto*b:{&ba,&bc})while(!b->empty()&&now-b->front().t>180000)b->pop_front();
  for(int a=1;a<13;a++){if(!mask9[h*13+a])continue;double score=score9[h*13+a];for(int w=0;w<4;w++){double sw=0,sv=0,cw=0,cv=0;for(auto it=ba.rbegin();it!=ba.rend();++it){if(now-it->t>W[w])break;if(it->act!=a)continue;double wt=std::exp(-std::abs(it->mark-mark)/150.-std::abs(it->age-age)/8000.);sw+=wt;sv+=wt*it->value;}for(auto it=bc.rbegin();it!=bc.rend();++it){if(now-it->t>W[w])break;if(it->act!=a)continue;double wt=std::exp(-std::abs(it->mark-mark)/150.-std::abs(it->age-age)/8000.);cw+=wt;cv+=wt*it->value;}score+=WT[w]*sv/(sw+6)+.25*WT[w]*cv/(cw+6);}
   if(score>=.15&&score>best){best=score;ac=a;}}
  if(ac){p.pred=pred9[h*13+ac];p.mark9=mark;p.age9=age;p.anchor=j;Shadow sh;sh.i=i;sh.f=p.f;sh.s=p.s;sh.anchor=j;sh.mark=mark;sh.age=age;sh.due=q[p.f].t+CUT;int cushion=std::clamp((q[j].a-q[j].b)/2,5,30);for(int k=0;k<6;k++){int a=k+7;sh.alt[k].act=a;sh.alt[k].target=T9[a]+cushion;if((a-5)%2)sh.alt[k].floor=mark-std::max(45,mark/4);}p.sh=shadows.size();shadows.push_back(sh);active_shadows.push_back(p.sh);diag[10]++;}
  return ac;
 };
 for(int j=start_j;j<n;j++){
  int64_t now=q[j].t;bool gap=j>0&&now-q[j-1].t>GAP; if(j<real_n){diag[0]++;st.quote_count++;}
  // Only information from earlier quote ordinals is eligible for adaptation.
  for(auto &r:pend_actual)actual[r.first].push_back(r.second);pend_actual.clear();for(auto&r:pend_correct)correct[r.first].push_back(r.second);pend_correct.clear();
  // Own-policy protective memory: outcomes enter only on a subsequent quote ordinal.
  for(auto &e:epend)ebk[e.first].push_back(e.second);epend.clear();
  if(earlyMode==10)for(size_t k=0;k<esactive.size();){auto&h=esh[esactive[k]];h.gap|=gap;int64_t age=now-q[h.f].t;
   // Latch the first eligible counterfactual fill regardless of actual-fill processing order.
   if(!h.alt_done&&!h.gap&&age<MAXAGE&&now>h.due&&now>=h.due+lat){h.alt=cash(q,h.f,j,h.s);h.alt_done=true;}
   if(h.alt_done&&h.actual_done){if(h.alt>0&&h.alt>h.actual){epend.push_back({h.b,{now,2,0.,0.,std::min(5.,(h.alt-h.actual)/100.)}});diag[24]++;}esactive[k]=esactive.back();esactive.pop_back();}
   else if(h.gap||age>=MAXAGE){esactive[k]=esactive.back();esactive.pop_back();}else ++k;
  }
  // Advance independent counterfactual contracts using this quote, even after actual exit.
  for(size_t k=0;k<active_shadows.size();){auto&sh=shadows[active_shadows[k]];sh.gap|=gap;int val=cash(q,sh.f,j,sh.s);int64_t age=now-q[sh.f].t;
   if(!sh.gap)for(auto &a:sh.alt){if(a.done)continue;if(a.order.t<0&&now>=sh.due)a.order={-1,sh.due};if(ready(a.order,j,now,lat)){a.done=age<MAXAGE;a.val=val;continue;}if(a.order.t<0&&j>sh.anchor&&now<sh.due&&(val>=a.target||val<=a.floor))a.order={j,now};}
   if(sh.gap||age>=MAXAGE){if(!sh.gap&&sh.actual_done){int best=std::max(0,sh.actual),a=0;for(auto&alt:sh.alt)if(alt.done&&alt.val>best){best=alt.val;a=alt.act;}if(a){pend_correct.push_back({sh.s,{now,a,sh.mark,sh.age,std::min(5.,(best-sh.actual)/100.)}});diag[6]++;}}active_shadows[k]=active_shadows.back();active_shadows.pop_back();}else ++k;
  }
  // Timed orders may become due between ticks. On an observed tick, execute pending orders first.
  for(size_t k=0;k<open.size();){auto&p=open[k];p.gap|=gap;int64_t cap=q[p.f].t+CUT;
   // E06 stale-quote watchdog. Simulated independent timer at last observed quote + 2s.
   // Use only the previous observed mark. A resumed quote may witness a fill, never a fabricated quote.
   if((earlyMode==6||earlyMode==7)&&gap&&p.phase!=3&&j>p.f){int64_t stale=q[j-1].t+GAP;if(stale<p.due&&cash(q,p.f,j-1,p.s)<0){timer(p,stale);row(p.i)[15]=2;diag[22]++;}}
   if(p.phase!=3&&now>=p.due)timer(p,p.due);if(guard&&p.phase==3&&now-q[p.f].t>=MAXAGE&&!ready(p.order,j,now,lat))diag[21]++;if(ready(p.order,j,now,lat)){close(p,j);open.erase(open.begin()+k);continue;}++k;}
  // Account metrics and existing archived 1:50 / 50% stress rules (separate risk scenarios).
  auto eqm=mark_equity(j);
  if(risk&&eqm.second>0&&eqm.first<=.5*eqm.second){auto it=std::min_element(open.begin(),open.end(),[&](auto&a,auto&b){return cash(q,a.f,j,a.s)<cash(q,b.f,j,b.s);});if(it!=open.end()&&it->phase!=3){it->forced=true;request(*it,j,now);diag[11]++;}}
  // Refresh only observed risk anchors; all concurrent positions are marked before decisions.
  if(earlyMode==5||earlyMode==7){for(auto&p:open){if(p.phase==3||p.gap)continue;int i=p.i;while(p.rowE<offE[i+1]&&jE[p.rowE]<j)++p.rowE;if(p.rowE<offE[i+1]&&jE[p.rowE]==j){p.tail95=std::max(0.f,tailE[3*p.rowE])*100.;p.tailmark=cash(q,p.f,j,p.s);p.tailvalid=true;}}}
  // Causal decisions. No prediction or action read after a position has requested closure.
  for(auto&p:open){if(p.phase==3)continue;int i=p.i,mark=cash(q,p.f,j,p.s);int64_t cap=q[p.f].t+CUT;if(j<=p.f)continue;
   // Early protective specialist; no inference after a request. Hard timer remains highest authority.
   while(p.rowE<offE[i+1]&&jE[p.rowE]<j)++p.rowE;
   if(earlyMode&&mark<0&&!p.gap&&p.rowE<offE[i+1]&&jE[p.rowE]==j){
    int h=p.rowE;bool exit=earlyMode==6?false:gateE[h];
    if(earlyMode>=8){const float*z=forecastE+3*h;double gain=z[0],benefit=z[1],prob=z[2],tail=std::max(0.f,tailE[3*h]);int age=now-q[p.f].t,b=bucket(p.s,age,mark);double raw=prob;
      if(earlyMode==10){auto r=correction(b,now);gain+=r[0];prob=std::clamp(prob+r[1]+r[2],0.,1.);diag[25]++;
        if(p.ea<0&&raw<.65){p.ea=h;p.eb=b;p.ep=raw;p.ev=mark/100.-z[0];p.em=mark/100.;}}
      // Frozen competing-barrier utility. forecastE: exit gain, gross-loss improvement, terminal win probability.
      // tailE: seven-second additional $0.50, $1, $2 barrier probabilities. gateE: low recovery probability and short-horizon confirmation.
      const float *bpr=tailE+3*h;double p50=bpr[0],p100=bpr[1],p200=bpr[2];
      double adverse=.5*p50+.5*p100+1.*p200; // conservative discrete lower bound; not a realized loss forecast
      double reserve=std::max(0.,(eqm.first-p.margin)/100.); // remaining one-position capital capacity
      double utility=gain+.5*adverse;
      bool cashgate=gateE[h]&&prob<.65&&p50>=.50&&p100>=.25&&utility>0&&(benefit>0||p200>=.25);
      double crossing=reserve<.5?p50:reserve<1?p100:reserve<2?p200:0.;
      bool reservegate=risk&&gateE[h]&&prob<.8&&crossing>=.50&&utility+std::min(1.,adverse)>0;
      exit=cashgate||reservegate;
      if(exit&&earlyMode==10){p.ea=h;p.eb=b;p.ep=raw;p.ev=mark/100.-z[0];p.em=mark/100.;p.es=esh.size();esh.push_back({p.f,p.s,b,cap});esactive.push_back(p.es);}
    }
    if((earlyMode==4||earlyMode==5||earlyMode==7)&&risk&&eqm.first>0){ // account-dependent economic reserve penalty, not fixed stop
      const float *z=forecastE+3*h;double pressure=std::clamp(eqm.second/eqm.first,0.,2.);
      exit|=z[1]>0&&z[2]<.5&&z[0]+pressure*z[1]>0;
      if(earlyMode==5||earlyMode==7){const float *t=tailE+3*h;double sumtail=0,largest=0;for(const auto &a:open){int amark=cash(q,a.f,j,a.s);double v=a.tailvalid&&amark<0?std::max(0.,a.tail95+amark-a.tailmark):0;sumtail+=v;largest=std::max(largest,v);}double mytail=std::max(0.,p.tail95+mark-p.tailmark);
       exit|=t[2]>.5&&z[2]<.5&&z[0]+pressure*(std::max(0.f,z[1])+std::max(0.f,t[1])*t[2])>0;
       exit|=t[0]>0&&mytail>=largest&&sumtail>=std::max(0.,eqm.first-.5*eqm.second);
      }
    }
    if(exit){request(p,j,now);row(i)[15]=1;diag[19]++;continue;}
   }
   if(p.phase==2){if(mark>=p.target||mark<=p.floor)request(p,j,now);continue;}
   while(p.row7<off7[i+1]&&j7[p.row7]<j)++p.row7;bool anchor=p.row7<off7[i+1]&&j7[p.row7]==j;
   if(p.phase==1){if(mark<p.target)continue;int old=t7(p.act7),idx=old==200?1:old==300?2:3;int a=anchor&&!p.gap?ch7[p.row7*4+idx]:0;if(a){commit7(p,a,now,cap);row(i)[8]++;continue;}
    int ac=(mode==2&&!p.gap&&mark>=100&&mark<500)?choose9(p,j,mark):0;if(ac)contract9(p,ac,mark,q[j].a-q[j].b,now,cap);else request(p,j,now);continue;}
   if(mode>0&&anchor&&!p.gap){int a=ch7[p.row7*4];if(a){commit7(p,a,now,cap);row(i)[8]++;}}
  }
  // Frozen approved entry requests were issued on previous quote. Execute only here, never prefilter by coverage.
  while(cursor<N&&f[cursor]==j){int i=cursor++;auto*r=row(i);r[12]=j-1;r[11]=side[i]?q[j].b:q[j].a;diag[12]++;if(guard&&std::any_of(open.begin(),open.end(),[&](const Position&p){return now-q[p.f].t>=MAXAGE;})){r[0]=2;diag[20]++;diag[13]++;continue;}if(open.size()>=3){r[0]=2;diag[13]++;continue;}double margin=r[11]/50.;eqm=mark_equity(j);int mark0=cash(q,j,j,side[i]);if(risk&&(st.bal<=0||eqm.first+mark0<eqm.second+margin)){r[0]=3;diag[14]++;continue;}Position p;p.i=i;p.f=j;p.s=side[i];p.row7=off7[i];p.rowE=offE[i];p.due=now+CUT;p.margin=margin;r[0]=1;r[13]=open.size()+1;open.push_back(p);diag[15]++;mark_equity(j);}
 }
 for(auto&p:open){row(p.i)[6]=p.gap;row(p.i)[2]=p.order.ord;row(p.i)[3]=p.order.t;diag[16]++;}diag[17]=cursor;diag[18]=open.size();
}
