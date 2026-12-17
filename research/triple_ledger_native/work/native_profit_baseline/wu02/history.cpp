#include <cstdint>
#include <deque>
#include <array>
#include <algorithm>
#include <cmath>
#include <limits>
// Original V1 history descriptors; exact integer rolling aggregates.
// Quote array is received-only; ordinals survive Python capacity growth.
struct Q {int64_t t;int32_t b,a;};
struct Edge {int i,sign;};
struct Window {
 int l=0,r=-1;
 std::deque<int> lb,hb,la,ha;
 std::deque<Edge> sb,sa;
 int64_t bp=0,bn=0,ap=0,an=0,bv=0,av=0,sp=0,bu=0,bd=0,au=0,ad=0,area=0,br=0,ar=0;
 static void addsign(std::deque<Edge>& z,int i,int64_t x,int64_t& rev){
  if(!x)return;int s=x>0?1:-1;if(!z.empty()&&z.back().sign!=s)++rev;z.push_back({i,s});
 }
 static void remsign(std::deque<Edge>& z,int i,int64_t& rev){
  if(z.empty()||z.front().i!=i)return;
  int s=z.front().sign;z.pop_front();if(!z.empty()&&z.front().sign!=s)--rev;
 }
 void edge(const Q* q,int j,int dir){
  int64_t x=int64_t(q[j].b)-q[j-1].b,y=int64_t(q[j].a)-q[j-1].a;
  bv+=dir*std::abs(x);av+=dir*std::abs(y);
  if(x>0){bp+=dir*x*x;bu+=dir;}if(x<0){bn+=dir*x*x;bd+=dir;}
  if(y>0){ap+=dir*y*y;au+=dir;}if(y<0){an+=dir*y*y;ad+=dir;}
  area+=dir*((int64_t(q[j-1].b)-q[0].b)*y-(int64_t(q[j-1].a)-q[0].a)*x);
  if(dir>0){addsign(sb,j,x,br);addsign(sa,j,y,ar);}else{remsign(sb,j,br);remsign(sa,j,ar);}
 }
 void append(const Q*q,int j){
  while(!lb.empty()&&q[lb.back()].b>=q[j].b)lb.pop_back();lb.push_back(j);
  while(!hb.empty()&&q[hb.back()].b<=q[j].b)hb.pop_back();hb.push_back(j);
  while(!la.empty()&&q[la.back()].a>=q[j].a)la.pop_back();la.push_back(j);
  while(!ha.empty()&&q[ha.back()].a<=q[j].a)ha.pop_back();ha.push_back(j);
  sp+=int64_t(q[j].a)-q[j].b;if(j>l)edge(q,j,1);r=j;
 }
 void trim(const Q*q,int64_t lo){
  while(l<r&&q[l].t<lo){sp-=int64_t(q[l].a)-q[l].b;edge(q,l+1,-1);++l;}
  auto drop=[&](std::deque<int>&z){while(!z.empty()&&z.front()<l)z.pop_front();};
  drop(lb);drop(hb);drop(la);drop(ha);
 }
 bool emit(const Q*q,double*o)const{
  int64_t db=int64_t(q[r].b)-q[l].b, da=int64_t(q[r].a)-q[l].a;
  int64_t ar0=area-(int64_t(q[l].b)-q[0].b)*da+(int64_t(q[l].a)-q[0].a)*db;
  // Input domain bound protects exact representability of integer sums and products.
  constexpr int64_t lim=4503599627370496LL;
  if(bp>=lim||bn>=lim||ap>=lim||an>=lim||std::abs(area)>=lim||std::abs(ar0)>=lim||std::abs(sp)>=lim)return false;
  int n=r-l+1;
  o[0]=n;o[1]=q[r].t-q[l].t;o[2]=db;o[3]=da;o[4]=bp;o[5]=bn;o[6]=ap;o[7]=an;
  o[8]=double(int64_t(q[r].b)-q[lb.front()].b)/std::max<int64_t>(1,int64_t(q[hb.front()].b)-q[lb.front()].b);
  o[9]=double(int64_t(q[r].a)-q[la.front()].a)/std::max<int64_t>(1,int64_t(q[ha.front()].a)-q[la.front()].a);
  o[10]=double(db)/std::max<int64_t>(1,bv);o[11]=double(da)/std::max<int64_t>(1,av);
  o[12]=double(sp)/n;o[13]=(int64_t(q[r].a)-q[r].b)-(int64_t(q[l].a)-q[l].b);
  o[14]=bu;o[15]=bd;o[16]=au;o[17]=ad;o[18]=double(ar0)/2;o[19]=br;o[20]=ar;
  o[21]=q[r].t-q[hb.front()].t;o[22]=q[r].t-q[lb.front()].t;o[23]=q[r].t-q[ha.front()].t;o[24]=q[r].t-q[la.front()].t;
  return true;
 }
};
struct History {std::array<Window,12>w;int d=-1;};
extern "C" void* history_create(){return new History;}
extern "C" void history_free(void*p){delete static_cast<History*>(p);}
extern "C" int history_next(void*p,const Q*q,int d,const int64_t* clocks,double*out){
 auto&h=*static_cast<History*>(p);if(d<0||d<h.d)return 0;
 // Exact bound per quote in the original XAUUSD cent domain.
 for(int i=h.d+1;i<=d;++i)if(q[i].b<0||q[i].a<0||q[i].b>100000000||q[i].a>100000000||(i&&q[i].t<q[i-1].t))return 0;
 for(int k=0;k<12;++k){auto& w=h.w[k];int l=int(std::lower_bound(q,q+d+1,q[d].t-clocks[k],[](const Q& q,int64_t t){return q.t<t;})-q);int start=h.d+1;
  if(l>h.d){w=Window{};w.l=l;w.r=l-1;start=l;}else w.trim(q,q[d].t-clocks[k]);
  for(int i=start;i<=d;++i)w.append(q,i);
  if(!w.emit(q,out+25*k))return -1;
 }
 h.d=d;return 1;
}
