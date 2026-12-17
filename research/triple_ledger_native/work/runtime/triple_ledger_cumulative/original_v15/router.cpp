#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
using Slots=array<int64_t,3>;
int freeidx(const Slots &a,int64_t t){for(int j=0;j<3;j++)if(a[j]<t)return j;return -1;}
int freecount(const Slots &a,int64_t t){int n=0;for(auto k:a)n+=k<t;return n;}
// Reconstruct exact local counterfactual under fixed parent-offer policy: accept or skip one row,
// replay subsequent eligible parent offers for 90 seconds. No realized outcome controls replay.
extern "C" void counter(int n,const int64_t*dt,const int64_t*t,const int32_t*f,const int8_t*p,const int32_t*v,const int32_t*y,float*out){vector<int>offers;for(int i=0;i<n;i++)if(p[i]>=0)offers.push_back(i);Slots slots{-1,-1,-1};int last=-1;size_t k=0;for(int i=0;i<n;i++){int j=freeidx(slots,dt[i]);int nf=freecount(slots,dt[i]);out[3*i]=nf;out[3*i+1]=0;out[3*i+2]=0;if(p[i]<0&&j>=0&&t[i]-dt[i]<=2000&&f[i]!=last){Slots yes=slots,no=slots;yes[j]=t[i]+30000;int ly=f[i],ln=last;double dy=0,dw=0;for(size_t u=k;u<offers.size();u++){int z=offers[u];if(dt[z]>dt[i]+90000)break;int a=freeidx(yes,dt[z]),b=freeidx(no,dt[z]);bool ay=a>=0&&f[z]!=ly,an=b>=0&&f[z]!=ln;if(ay){yes[a]=t[z]+30000;ly=f[z];}if(an){no[b]=t[z]+30000;ln=f[z];}if(v[z]){int q=y[2*z+p[z]];dy+=(int(an)-int(ay))*q;dw+=(int(an)-int(ay))*(q>0);}}out[3*i+1]=dy;out[3*i+2]=dw;}if(p[i]>=0){if(j>=0&&f[i]!=last){slots[j]=t[i]+30000;last=f[i];}k++;}}}
// Both parent and new offers use a single capacity state. Parent offers protected unless unified mode.
extern "C" int route(int n,const int64_t*dt,const int64_t*t,const int32_t*f,const int8_t*p,const int32_t*elig,const float*sc,const float*cost,const double*th,int allowed,int mode,int8_t*out){Slots slots{-1,-1,-1};int last=-1,num=0;for(int i=0;i<n;i++){out[i]=-1;int k=freeidx(slots,dt[i]);if(k<0||f[i]==last)continue;int nf=freecount(slots,dt[i]);int s=p[i];double penalty=mode?cost[3*i+nf-1]:0; if(s<0||mode==2){int cand=-1;double best=0;for(int a=0;a<2;a++)if((allowed&(1<<a))&&(elig[i]&(1<<a))){double z=sc[2*i+a]-th[a]-penalty;if(z>=best){best=z;cand=a;}}if(s<0)s=cand;else if(mode==2){ // unified decision: regrade the parent's side using the same threshold, with fixed fallback advantage
 double z=sc[2*i+s]-th[s]-penalty+.035;if(z<0)s=cand;else if(cand>=0&&best>z)s=cand;}}
 if(s<0)continue;if(t[i]-dt[i]>2000){slots[k]=dt[i]+2000;continue;}out[i]=s;slots[k]=t[i]+30000;last=f[i];num++;}return num;}
// State-conditioned price: uses remaining occupancy and arrivals observed strictly before this row.
extern "C" int state_route(int n,const int64_t*dt,const int64_t*t,const int32_t*f,const int8_t*p,const int32_t*elig,const float*sc,const float*cost,const int32_t*pressure,const double*th,int mode,int8_t*out){Slots slots{-1,-1,-1};int last=-1,num=0;for(int i=0;i<n;i++){out[i]=-1;int k=freeidx(slots,dt[i]);if(k<0||f[i]==last)continue;int nf=freecount(slots,dt[i]);int64_t rem=INT64_MAX;for(auto z:slots)if(z>=dt[i])rem=min(rem,z-dt[i]);int r=rem==INT64_MAX?0:rem<5000?1:rem<15000?2:3;int state=((nf-1)*4+r)*3+pressure[i];int s=p[i];if(s<0){double best=0;for(int a=0;a<2;a++)if(elig[i]&(1<<a)){double z=sc[2*i+a]-th[a]-cost[state];if(z>=best){best=z;s=a;}}}else if(mode==2){double z=sc[2*i+s]-th[s]-cost[state]+.035;if(z<0){s=-1;double best=0;for(int a=0;a<2;a++)if(elig[i]&(1<<a)){double b=sc[2*i+a]-th[a]-cost[state];if(b>=best){best=b;s=a;}}}}if(s<0)continue;if(t[i]-dt[i]>2000){slots[k]=dt[i]+2000;continue;}out[i]=s;slots[k]=t[i]+30000;last=f[i];num++;}return num;}
