// Stateful received-prefix adaptation of original_v13/router.cpp. Original Cell,
// score correction, threshold ordering, capacity, delayed fill and maturity rules unchanged.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
#include <stdexcept>
#include <map>
using namespace std;
#include "original_v13/router.cpp"
struct Row13{int64_t dt,t;int f,mask,valid=0;int y[2]{};float win[2],cash[2];int selected=-1;};
struct Stream13{array<int64_t,3> slot{-1,-1,-1};array<array<Cell,12>,2> book{};vector<Row13> rows;map<int,size_t> byfill;size_t j=0;int lastfill=-1;bool adapt;explicit Stream13(bool a):adapt(a){}
 Cell& cell(const Row13&r,int s){int z=(r.mask>>(3*s))&7;int form=(z&1)?0:(z&2)?1:(z&4)?2:3;return book[s][form+4*((r.dt/21600000)%3)];}
 int step(int64_t dt,int64_t t,int f,int parent,int mask,const float*score,const float*win,const float*cash,const double*th,int allowed){
  if(!rows.empty()&&f<=rows.back().f)throw logic_error("V13 route order");
  while(j<rows.size()&&rows[j].t+32000<=dt){auto&r=rows[j];int s=r.selected;if(adapt&&s>=0&&r.valid){auto&a=cell(r,s);a.decay(dt);a.n++;a.w+=(r.y[s]>0)-r.win[s];a.u+=asinh(r.y[s]/100.)-r.cash[s];int b=r.y[1]>r.y[0];if(r.y[b]>0&&r.y[0]!=r.y[1])for(int side=0;side<2;side++){auto&v=cell(r,side);v.decay(dt);v.vn++;v.v+=(b==side)-.5;}}j++;}
  Row13 r{};r.dt=dt;r.t=t;r.f=f;r.mask=mask;copy_n(win,2,r.win);copy_n(cash,2,r.cash);int s=parent;
  if(s<0){double best=-1e30;for(int k=0;k<2;k++){if(!(allowed&(1<<k))||!((mask>>(3*k))&7))continue;double u=score[k];if(adapt){auto&a=cell(r,k);a.decay(dt);u+=.15*a.w/(a.n+30)+.05*a.u/(a.n+30)+.07*a.v/(a.vn+30);}double d=u-th[k];if(d>=0&&d>best){s=k;best=d;}}}
  if(s>=0&&f!=lastfill){int k=0;while(k<3&&slot[k]>=dt)k++;if(k<3){if(t-dt>2000)slot[k]=dt+2000;else{r.selected=s;lastfill=f;slot[k]=t+30000;}}}
  byfill.emplace(f,rows.size());rows.push_back(r);return r.selected;
 }
 void mature(int f,int valid,int y0,int y1){auto it=byfill.find(f);if(it==byfill.end())throw logic_error("V13 route maturity");auto&r=rows[it->second];r.valid=valid;r.y[0]=y0;r.y[1]=y1;}
};
extern "C" void* v13_router_new(int a){try{return new Stream13(a!=0);}catch(...){return nullptr;}}
extern "C" void v13_router_free(void*p){delete static_cast<Stream13*>(p);}
extern "C" int v13_router_step(void*p,int64_t d,int64_t t,int f,int par,int mask,const float*sc,const float*w,const float*c,const double*th,int allow){try{return static_cast<Stream13*>(p)->step(d,t,f,par,mask,sc,w,c,th,allow);}catch(...){return -3;}}
extern "C" int v13_router_mature(void*p,int f,int valid,int y0,int y1){try{static_cast<Stream13*>(p)->mature(f,valid,y0,y1);return 1;}catch(...){return 0;}}
