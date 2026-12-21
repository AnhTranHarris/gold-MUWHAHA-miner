#pragma once
// R4: chronological, source-owned directional finite exponential moments.
// No feature rows, replay, fitting, or historical state reconstruction.
#include <array>
#include <vector>
#include <deque>
#include <cstdint>
#include <cstddef>
#include <cmath>
#include <algorithm>
#include <stdexcept>
namespace tl_r4 {
constexpr int64_t ttl=3600000, maturity=30000;
constexpr std::array<double,3> tau{120000.,900000.,7200000.};
// Exact inherited nested-cell domain sizes: 1 + 9 + 81 + 243.
constexpr int cells_per_clock=334, total_cells=2*3*cells_per_clock;
constexpr std::array<int,4> offset{0,1,10,91};
using Keys=std::array<uint8_t,4>;
inline int digit(double x,double l,double h){return x<l?0:x>h?2:1;}
inline Keys keys(const float*x,int s){
 int z=s?-1:1,d=s?1:0,v=s?5:2,vopp=s?4:3;
 int sh=digit(z*x[2*16+6+d],-.25,.25),loc=digit((x[4*16+8+d]-.5)*z,-.2,.2),
 vol=digit(x[4*16+v]-x[4*16+vopp],-.6,.6),htf=digit(z*x[9*16+6+d],-.12,.12),
 pressure=digit(x[2*16+12]*z,-.03,.03),dc=digit(z*x[192+5],-.5,.5),
 spread=digit(x[1*16+11],15,35),clock=digit(x[223],-.5,.5);
 return {0,uint8_t(sh+3*loc),uint8_t(sh+3*loc+9*vol+27*spread),
 uint8_t(loc+3*htf+9*dc+27*pressure+81*clock)};
}
inline int slot(int s,int j,int l,int k){return (s*3+j)*cells_per_clock+offset[l]+k;}
struct Impulse {
 int64_t fill_ms=0; std::array<Keys,2> key{};
 std::array<std::array<double,3>,2> target{}; // win, peak utility, net economic outcome
 uint8_t side_mask=0;
};
struct Cell {std::array<double,4> v{};int64_t last=0;uint32_t count=0;};
struct Before {Cell cell;}; // at most one immediate quote, never a past-state archive
class Book {
 std::array<Cell,total_cells> cells{};
 std::array<int,total_cells> stamp{};
 std::array<uint16_t,total_cells> index{};
 std::vector<Before> previous;
 std::deque<Impulse> active;
 int frontier_=-1,last_fill=-1;
 int64_t now_=0,prev_=0,last_ms=0;
 mutable uint64_t prior_reads_=0,reads_=0;
 void save(int i){
  if(stamp[i]==frontier_)return;
  stamp[i]=frontier_;index[i]=uint16_t(previous.size());previous.push_back({cells[i]});
  peak_touched=std::max(peak_touched,previous.size());
 }
 void apply(const Impulse&p,int sign,int64_t at){
  double w[3];
  for(int j=0;j<3;j++)w[j]=std::exp(-double(at-(p.fill_ms+maturity))/tau[j])*sign;
  for(int s=0;s<2;s++)if(p.side_mask&(1<<s))for(int j=0;j<3;j++)for(int l=0;l<4;l++){
   int i=slot(s,j,l,p.key[s][l]);save(i);auto&c=cells[i];
   if(sign<0&&c.count==0)throw std::logic_error("R4 impulse count underflow");
   if(sign<0&&c.count==1){c=Cell{};continue;}
   if(c.count){double a=std::exp(-double(at-c.last)/tau[j]);for(auto&v:c.v)v*=a;}
   else c.v.fill(0);
   c.v[0]+=w[j];for(int k=0;k<3;k++)c.v[k+1]+=w[j]*p.target[s][k];
   c.last=at;if(sign>0)++c.count;else --c.count;
   if(!(c.v[0]>0)||!std::isfinite(c.v[0]))throw std::logic_error("R4 nonpositive live evidence");
  }
 }
public:
 uint64_t delivered=0,accepted=0,expired=0,stale=0,invalid=0,duplicates=0;
 size_t peak=0,peak_touched=0;
 Book(){stamp.fill(-1);previous.reserve(48);}
 size_t resident()const{return active.size();}
 size_t touched()const{return previous.size();}
 uint64_t reads()const{return reads_;}
 uint64_t prior_reads()const{return prior_reads_;}
 int frontier()const{return frontier_;}
 void begin(int j,int64_t t,int64_t prev){
  if(j<0||prev>t||(frontier_>=0&&(j!=frontier_+1||prev!=now_||t<now_)))throw std::logic_error("R4 quote frontier");
  frontier_=j;prev_=prev;now_=t;previous.clear();
  while(!active.empty()&&now_-active.front().fill_ms>=ttl){
   // Advance removals at their exact expiration times, not a potentially days-later quote.
   apply(active.front(),-1,active.front().fill_ms+ttl);active.pop_front();++expired;
  }
 }
 // Fully qualified source label is delivered once at its strict received maturity.
 template<class Q>void receive(const Q*q,int ready,int fill,const float*x,const float*y,const int32_t*meta,const float*exec,const int32_t*exits){
  if(ready!=frontier_||fill<0||fill>=ready||q[ready].t!=now_||now_-q[fill].t<=maturity||fill<last_fill)throw std::logic_error("R4 invalid received witness");
  ++delivered;
  if(fill==last_fill){++duplicates;return;}
  if(last_fill>=0&&q[fill].t<last_ms)throw std::logic_error("R4 nonchronological fill");
  last_fill=fill;last_ms=q[fill].t;
  if(now_-last_ms>=ttl){++stale;return;}
  if(!meta[0]||meta[1]>2000){++invalid;return;}
  Impulse p;p.fill_ms=last_ms;
  for(int s=0;s<2;s++){
   const int e=exits[2*s+1];const float net=exec[2*s+1];
   if(!std::isfinite(net)||e<0)continue;
   if(e<fill||e>ready)throw std::logic_error("R4 exit outside received witness");
   const int64_t dur=q[e].t-q[fill].t;
   if(dur<0||dur>maturity)continue;
   const float greatest=y[12*s];
   if(!std::isfinite(greatest))throw std::logic_error("R4 nonfinite qualified target");
   p.key[s]=keys(x,s);
   p.target[s]={greatest>0?1.:0.,std::asinh(greatest/100.),net/100.};
   p.side_mask|=uint8_t(1<<s);
  }
  if(!p.side_mask){++invalid;return;}
  apply(p,1,now_);active.push_back(p);++accepted;peak=std::max(peak,active.size());
 }
 // Read exactly the current or immediately preceding received quote without
 // rewinding state. Touched cells alone retain their prior-quote value.
 void read(int d,int64_t t,const float*x,float*out)const{
  bool prior=d==frontier_-1&&d>=0;
  if(d<0||(!prior&&d!=frontier_)||t!=(prior?prev_:now_))throw std::logic_error("R4 unsupported historical/future query");
  ++reads_;if(prior)++prior_reads_;
  for(int s=0;s<2;s++){
   const auto b=keys(x,s);double num[3]{},den=0.;
   for(int j=0;j<3;j++)for(int l=0;l<4;l++){
    int i=slot(s,j,l,b[l]);auto&c=(prior&&stamp[i]==frontier_)?previous[index[i]].cell:cells[i];
    if(!c.count)continue;
    double ct=c.v[0]*std::exp(-double(t-c.last)/tau[j]);double w=(l+1)*ct/(ct+8.)/(j+1);
    for(int a=0;a<3;a++)num[a]+=w*c.v[a+1]/c.v[0];den+=w;
   }
   for(int a=0;a<3;a++)out[3*s+a]=den>0?float(num[a]/den):(a==0?.5f:0.f);
  }
 }
};
static_assert(sizeof(Impulse)<=80,"compact R4 impulse");
static_assert(total_cells<65536,"small snapshot index");
}
