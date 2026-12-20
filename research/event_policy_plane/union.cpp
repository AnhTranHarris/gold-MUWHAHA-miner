#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
using namespace std;
struct Row{int64_t dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];};
struct Event{int64_t dt,t;int32_t f,valid,reason,native,y[2];};
static_assert(sizeof(Row)==112&&sizeof(Event)==40);
struct State{int64_t slot[3]{-1,-1,-1};double pressure=0;int64_t last=0;};
static State states[2][7];static double th[10][2][12],nth[10][2];static int month=-1;static uint64_t commits=0,previews=0;
extern "C" int union_config(int m,int md,double n,const double*x){if(m<1||m>9||md<0||md>1)return 0;nth[m][md]=n;copy_n(x,12,th[m][md]);return 1;}
static int step(State&s,int m,int md,int k,bool native,int64_t dt,int64_t t,int reason,const float*x){
 int side;double score,threshold;auto c=th[m][md];if(native){side=int(x[0]);score=x[2+side];threshold=k==0?INFINITY:nth[m][md];}
 else{if(reason<1||reason>3)return -1;int ix=k<5?k==3?2:0:4;side=int(x[ix]);score=x[ix+1];threshold=k<5?c[k]:c[5+3*(k-5)+reason-1];}
 if(k<5){int slot=0;while(slot<3&&s.slot[slot]>=dt)slot++;if(slot==3||score<threshold)return -1;if(t-dt>2000){s.slot[slot]=dt+2000;return -1;}s.slot[slot]=t+30000;return side;}
 if(s.last)s.pressure*=exp(-max(0.,double(dt-s.last))/30000.);s.last=dt;if(native&&score>=threshold)s.pressure+=1.;int slot=-1,free=0;for(int u=0;u<3;u++)if(s.slot[u]<dt){if(slot<0)slot=u;free++;}
 if(!native)score-=(k==5?0.:c[11])*(3-free)/2.*min(1.,s.pressure/3.);
 if(slot<0||score<threshold)return -1;if(t-dt>2000){s.slot[slot]=dt+2000;return -1;}s.slot[slot]=t+30000;return side;
}
extern "C" int union_packet(int m,int nn,int ne,int kind,const Row*r,const float*p,const Event*e,const float*x,int32_t*out){
 if(m<1||m>9||nn<0||ne<0||(!kind&&!nn)||(kind&&!ne))return 0;
 if(m!=month){for(auto&arr:states)for(auto&s:arr)s=State{};month=m;}
 int rn=nn-(kind==0),en=ne-(kind==1);
 if(m==1){for(int md=0;md<2;md++)fill_n(out+7*md,7,kind?-1:int(p[8*(nn-1)+4*md+1]));return 1;}
 int i=0,j=0;
 while(i<rn||j<en){bool nat=j==en||(i<rn&&r[i].f<=e[j].f);for(int md=0;md<2;md++)for(int k=0;k<7;k++)step(states[md][k],m,md,k,nat,nat?r[i].dt:e[j].dt,nat?r[i].t:e[j].t,nat?0:e[j].reason,nat?p+8*i+4*md:x+12*j+6*md);if(nat)i++;else j++;commits++;}
 for(int md=0;md<2;md++)for(int k=0;k<7;k++){State s=states[md][k];out[7*md+k]=kind?step(s,m,md,k,false,e[ne-1].dt,e[ne-1].t,e[ne-1].reason,x+12*(ne-1)+6*md):step(s,m,md,k,true,r[nn-1].dt,r[nn-1].t,0,p+8*(nn-1)+4*md);}
 previews++;return 1;
}
extern "C" uint64_t union_work(int k){return k==0?commits:previews;}
