#pragma once
// E07: original E01 negative-state features + original E07 swing geometry.
// No decision authority. No retrospective virtual extrema in model inputs.
extern "C" int e07_extract(const Q*,int,const int*,const int8_t*,int,int*,int*,float*);
extern "C" void e07_geom(const Q*,int,const int*,const int8_t*,int,const int*,const int*,float*);
extern "C" void e07_tail(const Q*,int,const int*,const int8_t*,const int*,int,const int*,const int*,float*);
namespace hge07 {
using Predict=int(*)(int,int,const float*,float*); // month, side, exact 58-vector, base+geometry heads
struct Frame {
 int64_t ordinal=-1, fill=-1, id=-1; int side=0,month=0,available=0,actual=0;
 std::array<float,58> x{}; std::array<float,8> pred{};
};
struct Clock {int bucket=0;unsigned seen=0;};
struct Anchor {int id,fill,side;std::array<Clock,2> clock;};
class Observer {
 Predict pred=nullptr; int64_t last=-1; size_t cursor=0;
 std::vector<Anchor> live;
 std::vector<Frame> frames;
 // Every fill ID has two independent causal source streams. Actual eligibility
 // is explicitly observed before the inherited position's next decision.
 std::vector<std::array<std::vector<size_t>,2>> byid;
 static int month(int64_t ms){std::time_t s=ms/1000;std::tm v{};if(!gmtime_r(&s,&v))throw std::runtime_error("E07 clock");return v.tm_year==126?v.tm_mon+1:0;}
public:
 bool enabled()const{return pred!=nullptr;}
 void grow_forward(size_t n){if(!enabled()||n<byid.size())throw std::logic_error("E07 storage growth");byid.resize(n);}
 void bind(size_t n,Predict cb,int first){if(enabled()||!cb||!n||first<1)throw std::invalid_argument("E07 bind");pred=cb;byid.resize(n);last=first-1;}
 int64_t received()const{return last;}
 template<class Positions>void receive(const Q*q,int j,const hg41::Ledger&book,const Positions&open){
  if(!enabled())return;if(j!=last+1)throw std::logic_error("E07 chronological frontier");
  while(cursor<book.actual.size()){const auto&a=book.actual[cursor++];if(a.id<0||size_t(a.id)>=byid.size()||a.fill>=j)throw std::logic_error("E07 fill order");live.push_back({int(a.id),int(a.fill),int(a.side),{}});}
  for(size_t k=0;k<live.size();){auto&a=live[k];const int f=a.fill,age=int(q[j].t-q[f].t);
   if(age<0||age>=26500||q[j].t-q[j-1].t>2000){live[k]=std::move(live.back());live.pop_back();continue;}
   for(int8_t s=0;s<2;s++){auto&c=a.clock[s];int mark=cash(q,f,j,s),bucket=age/1000+1;bool hit=bucket>c.bucket;c.bucket=bucket;constexpr int levels[]={30,50,100,200};for(int v=0;v<4;v++)if(mark<=-levels[v]&&!(c.seen&(1u<<v))){c.seen|=1u<<v;hit=true;}
    if(!hit||mark>=0)continue;
    int off[2]{},ord[32]{};float x[32*34]{};int count=e07_extract(q,j+1,&f,&s,1,off,ord,x);if(count<=0||count>32||ord[count-1]!=j)throw std::logic_error("E07 original anchor mismatch");
    Frame r;r.ordinal=j;r.fill=f;r.id=a.id;r.side=s;r.month=month(q[f].t);r.actual=(s==a.side&&std::any_of(open.begin(),open.end(),[&](const auto&p){return p.i==a.id&&p.phase!=3&&!p.gap;}));std::copy_n(x+34*(count-1),34,r.x.data());int single[2]={0,1};e07_geom(q,j+1,&f,&s,1,single,&j,r.x.data()+34);
    if(r.month==1||r.month==2){r.pred[2]=r.pred[6]=1;r.available=1;}else if(r.month==3||r.month==4){if(pred(r.month,s,r.x.data(),r.pred.data())!=1)throw std::runtime_error("E07 original frozen head failed");r.available=1;}else {r.pred.fill(std::numeric_limits<float>::quiet_NaN());r.available=0;}
    byid[a.id][s].push_back(frames.size());frames.push_back(r);
   }++k;
  }last=j;
 }
 size_t size()const{return frames.size();}
 const Frame* frame(int i,int64_t cutoff)const{if(!enabled()||i<0||size_t(i)>=frames.size()||cutoff>last||frames[i].ordinal>cutoff)return nullptr;return &frames[i];}
 const std::vector<size_t>& indices(int id,int s)const{return byid.at(id).at(s);}
};
// Frozen original E07 policy gates (stream_ledger.cpp, exact arithmetic).
// Feedback is an explicit input from that policy's own matured protective book;
// protected Actual fills are NOT silently relabelled as E07 policy interventions.
inline void gate(const float*z,const double*r,double eq,double margin,int risk,double*out){double gain=z[0]+r[0],benefit=z[1],prob=std::clamp(double(z[2])+r[1]+r[2],0.,1.),tail=std::max(0.f,z[3]);double score=gain+benefit+(1.-prob)*std::max(0.,tail-.507);bool cashgate=prob<.5&&score>0&&(benefit>0||tail>.507);double reserve=std::max(0.,(eq-margin)/100.);bool reservegate=risk&&prob<.65&&tail>std::max(.507,reserve)&&score>0;out[0]=gain;out[1]=prob;out[2]=score;out[3]=cashgate;out[4]=reservegate;out[5]=cashgate||reservegate;}
}
namespace hge07 {
// Original E07 own-policy memory, streamed from quote receipt and settlement.
// Isolated research authority is separately compile-gated. No frozen head is fitted.
struct ERec {int64_t t;int action;double cashres,winres,regret;};
struct EShadow {int f,s,b;int64_t due;bool actual_done=false,gap=false,alt_done=false;int actual=0,alt=0;};
struct Latch {int b=-1,shadow=-1;double prob=0,cont=0,mark=0;};
struct PolicyRow {int64_t ordinal,id,side;int mode,b;std::array<double,3> correction{};std::array<double,6> gate{};};
class Policy {
 int selected=0;std::array<std::deque<ERec>,18> books;std::vector<std::pair<int,ERec>> pending;
 std::vector<EShadow> shadows;std::vector<int> active;std::vector<Latch> latches;std::vector<PolicyRow> rows;
 int64_t actual_count=0,correct_count=0,queries=0;
 static int bucket(int s,int age,int mark){return s*9+(age<5000?0:age<14000?1:2)*3+(mark>=-50?0:mark>=-100?1:2);}
 std::array<double,3> correction(int b,int64_t now){constexpr int W[]={7000,14000,45000,180000};constexpr double WT[]={.4,.3,.2,.1};std::array<double,3> r{};auto&book=books[b];while(!book.empty()&&now-book.front().t>180000)book.pop_front();double n[4][3]={},sum[4][3]={},win[4]={};for(auto&v:book)for(int w=0;w<4;w++)if(now-v.t<=W[w]){n[w][v.action]++;sum[w][v.action]+=v.action==2?v.regret:v.cashres;if(v.action==0)win[w]+=v.winres;}for(int w=0;w<4;w++){r[0]+=WT[w]*(sum[w][1]/(n[w][1]+6)-sum[w][0]/(n[w][0]+6)-.25*sum[w][2]/(n[w][2]+6));r[1]+=WT[w]*win[w]/(n[w][0]+6);r[2]+=WT[w]*.25*n[w][2]/(n[w][2]+6);}return r;}
 public:
 bool enabled()const{return selected!=0;}
#ifdef HGAOVL_RESEARCH_SOURCE_REPLAY
 void enable(int mode,int n){if(enabled()||mode<8||mode>10||n<1)throw std::invalid_argument("E07 research policy");selected=mode;latches.resize(n);}
#endif
 template<class Delay> void tick(const Q*q,int j,bool gap,Delay delay){if(selected!=10)return;for(auto&e:pending)books[e.first].push_back(e.second);pending.clear();auto now=q[j].t;for(size_t k=0;k<active.size();){auto&h=shadows[active[k]];h.gap|=gap;int64_t age=now-q[h.f].t;if(!h.alt_done&&!h.gap&&age<30000&&now>h.due&&now>=h.due+delay(h.f,h.s)){h.alt=cash(q,h.f,j,h.s);h.alt_done=true;}if(h.alt_done&&h.actual_done){if(h.alt>0&&h.alt>h.actual){pending.push_back({h.b,{now,2,0.,0.,std::min(5.,(h.alt-h.actual)/100.)}});correct_count++;}active[k]=active.back();active.pop_back();}else if(h.gap||age>=30000){active[k]=active.back();active.pop_back();}else ++k;}}
 void settle(int id,int64_t now,int net){if(selected!=10)return;auto&p=latches.at(id);if(p.b<0)return;bool early=p.shadow>=0;double v=net/100.;pending.push_back({p.b,{now,early?1:0,std::clamp(v-(early?p.mark:p.cont),-5.,5.),early?0.:double(net>0)-p.prob,0.}});actual_count++;if(early){shadows[p.shadow].actual_done=true;shadows[p.shadow].actual=net;}}
 bool propose(const Frame&f,const Q*q,double eq,double margin,int risk){if(!enabled()||!f.available||!f.actual)return false;int age=int(q[f.ordinal].t-q[f.fill].t),mark=cash(q,f.fill,f.ordinal,f.side),b=bucket(f.side,age,mark);if(mark>=0)return false;auto*z=f.pred.data()+(selected==8?0:4);PolicyRow row{f.ordinal,f.id,f.side,selected,b};auto&p=latches.at(f.id);if(selected==10){row.correction=correction(b,q[f.ordinal].t);queries++;if(p.b<0&&z[2]<.65){p.b=b;p.prob=z[2];p.cont=mark/100.-z[0];p.mark=mark/100.;}}gate(z,row.correction.data(),eq,margin,risk,row.gate.data());bool exit=row.gate[5]!=0;if(exit&&selected==10){p.b=b;p.prob=z[2];p.cont=mark/100.-z[0];p.mark=mark/100.;p.shadow=shadows.size();shadows.push_back({int(f.fill),f.side,b,q[f.fill].t+26500});active.push_back(p.shadow);}rows.push_back(row);return exit;}
 const PolicyRow*read(int i,int64_t c)const{return i>=0&&size_t(i)<rows.size()&&rows[i].ordinal<=c?&rows[i]:nullptr;}
 size_t size()const{return rows.size();} std::array<int64_t,3> counts()const{return {actual_count,correct_count,queries};}
};
}
