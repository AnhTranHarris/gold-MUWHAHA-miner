// Native opportunity-admission scheduler. Source frozen heads, matured teachers,
// chronological parent ownership and independent route states remain unchanged.
#include <cstdint>
#include <cmath>
#include <algorithm>
#include <limits>
struct Capacity {int first=-1,n=0,regime=0;};
static Capacity capacity(const int64_t* s,int64_t dt){Capacity c;int64_t rem=INT64_MAX;for(int j=0;j<3;j++){if(s[j]<dt){if(c.first<0)c.first=j;++c.n;}else rem=std::min(rem,s[j]-dt);}c.regime=rem==INT64_MAX?0:rem<5000?1:rem<15000?2:3;return c;}
extern "C" int tl_wu51_v14(int m,int pop,int mask,int64_t dt,int64_t t,int f,int parent,const float*z,const double*th,int64_t*slots,int64_t*last,int32_t*out){
 constexpr int cfg[8][4]={{0,1,0,0},{0,2,0,0},{1,3,0,0},{2,3,1,0},{2,3,1,1},{2,3,1,1},{3,3,1,1},{3,3,2,0}};
 if(parent<-1||parent>1)return 0;
 const int e=int(bool(mask&63))+2*int(bool(mask>>6));const double cost=z[32];
 for(int i=0;i<8;i++){
  if(m<=2){out[i]=parent;continue;}
  const auto *c=cfg[i];auto*s=slots+3*i;auto cap=capacity(s,dt);int side=parent;const auto*h=th+2*i;
  if(!cap.n||last[i]==f){out[i]=-1;continue;}
  int elig=pop==3?e:c[3]?3:0;double pen=c[2]?cost*(cap.n==1?1.:cap.n==2?.35:0.):0.;
  if(side<0){double best=-1e30;for(int k=0;k<2;k++)if((c[1]&(1<<k))&&(elig&(1<<k))){double v=double(z[k*5+c[0]])-pen-h[k];if(v>=0&&v>best){best=v;side=k;}}}
  else if(c[2]==2&&cap.n==1&&double(z[side*5+c[0]])-pen<h[side]-.08)side=-1;
  if(side<0){out[i]=-1;continue;}if(t-dt>2000){s[cap.first]=dt+2000;out[i]=-1;continue;}
  s[cap.first]=t+30000;last[i]=f;out[i]=side;
 }return 1;
}
extern "C" int tl_wu51_v15(int64_t dt,int64_t t,int f,int parent,int press,const int32_t*e,const float*z,const double*th,const uint8_t*fb,int64_t*slots,int64_t*last,int32_t*out){
 constexpr int cfg[8][4]={{0,1,0,0},{0,2,0,0},{1,3,0,1},{2,3,1,1},{3,3,1,1},{2,3,2,2},{2,3,2,2},{3,3,2,2}};
 constexpr int cfg2[4]={0,1,2,2};if(parent<-1||parent>1||press<0||press>2)return 0;
 for(int i=0;i<12;i++){
  if(fb[i]){out[i]=parent;continue;}
  auto*s=slots+3*i;auto cap=capacity(s,dt);int side=parent;const auto*h=th+2*i;
  if(!cap.n||last[i]==f){out[i]=-1;continue;}
  if(i<8){const auto*c=cfg[i];double pen=c[2]?double(z[8+cap.n-1]):0.;const float*sc=z+2*c[0];int elig=e[c[3]];
   if(side<0||c[2]==2){int cand=-1;double best=0.;for(int k=0;k<2;k++)if((c[1]&(1<<k))&&(elig&(1<<k))){double v=double(sc[k])-h[k]-pen;if(v>=best){best=v;cand=k;}}
    if(side<0)side=cand;else if(c[2]==2){double v=double(sc[side])-h[side]-pen+.035;if(v<0)side=cand;else if(cand>=0&&best>v)side=cand;}}
  }else{int k=cfg2[i-8];const float*sc=k==0?z+4:k==1?z+6:z+39;int state=((cap.n-1)*4+cap.regime)*3+press;double pen=z[(k==1?77:41)+state];int elig=e[1];if(side<0){double best=0.;for(int a=0;a<2;a++)if(elig&(1<<a)){double v=double(sc[a])-h[a]-pen;if(v>=best){best=v;side=a;}}}}
  if(side<0){out[i]=-1;continue;}if(t-dt>2000){s[cap.first]=dt+2000;out[i]=-1;continue;}
  s[cap.first]=t+30000;last[i]=f;out[i]=side;
 }return 1;
}
