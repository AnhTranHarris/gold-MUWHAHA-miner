#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include <array>
struct Quote{int64_t t;int32_t b,a;};
struct Active{int idx;int units;};
// Independent settlement/account replay from immutable receipt ordinals. Does not infer or modify any trading decisions.
extern "C" int verify(const Quote*q,int n,int start,const int32_t*f,const int8_t*s,int N,const int64_t*r,int64_t initial,int ladder,double leverage,double*state,int64_t*stats){
 int64_t balance=initial;double peak=initial,minimum=initial,dd=0,ddpct=0,margin=0,maxmargin=0,minfree=1e20,minlevel=1e20;int maxopen=0;std::vector<Active> active;int i=0;int bad=0;auto mark=[&](int k,int j){return int64_t(s[k]?q[f[k]].b-q[j].a-2:q[j].b-q[f[k]].a-2);};
 auto check=[&](int j){double eq=balance,used=0;for(auto a:active){eq+=mark(a.idx,j)*a.units;used+=double(s[a.idx]?q[f[a.idx]].b:q[f[a.idx]].a)*a.units/leverage;}peak=std::max(peak,eq);minimum=std::min(minimum,eq);dd=std::max(dd,peak-eq);if(peak>0)ddpct=std::max(ddpct,100*(peak-eq)/peak);maxmargin=std::max(maxmargin,used);minfree=std::min(minfree,eq-used);if(used>0)minlevel=std::min(minlevel,100*eq/used);maxopen=std::max(maxopen,int(active.size()));};
 for(int j=start;j<n;j++){
  for(size_t k=0;k<active.size();){auto a=active[k];auto row=r+17LL*a.idx;if(row[1]==j){auto v=mark(a.idx,j)*a.units;if(v!=row[5])++bad;balance+=v;stats[0]++;stats[1]+=a.units;active.erase(active.begin()+k);}else ++k;}
  check(j);
  while(i<N&&f[i]==j){auto row=r+17LL*i;if(row[0]==1){int expected=ladder?int(std::min<int64_t>(10,1+balance/1000000)):1;int slots=ladder?(balance<100100?1:int(std::min<int64_t>(6,3+balance/10000000))):3;if(balance<=0||row[16]!=expected||int(active.size())>=slots||row[13]!=int(active.size())+1||row[1]<=j||row[1]>=n)++bad;active.push_back({i,int(row[16])});check(j);stats[2]++;}i++;}
 }
 if(!active.empty()||i!=N)++bad;state[0]=balance;state[1]=peak;state[2]=minimum;state[3]=dd;state[4]=ddpct;state[5]=maxmargin;state[6]=maxopen;state[7]=minfree;state[8]=minlevel;return bad;
}
