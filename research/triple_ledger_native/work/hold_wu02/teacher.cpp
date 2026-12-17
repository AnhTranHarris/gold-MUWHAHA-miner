// Isolated offline teachers. No decision callback imports this library.
// Cash units and contract clocks match the inherited engine. All labels censored
// unless the complete 30s path and later maturity quote have been received.
#include <algorithm>
#include <cstdint>
#include <limits>
#include <cmath>
struct Q{int64_t t;int32_t b,a;};
static_assert(sizeof(Q)==16);
constexpr int CUT=26500, MAXAGE=30000, GAP=2000;
constexpr int T7[]={0,100,200,300,500},H7[]={250,500,1000,2000,5000,10000,30000};
constexpr int T9[]={0,0,0,0,0,300,300,500,500,700,700,1000,1000},H9[]={500,2000,5000,10000};
constexpr int DL[]={0,250,1000};
constexpr int NA=INT32_MIN;
int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
int front(const Q*q,int n,int f){if(f<0||f>=n)return -1;int j=f+1;for(;j<n&&q[j].t<=q[f].t+MAXAGE;++j)if(q[j].t-q[j-1].t>GAP)return -1;if(j>=n||q[j].t-q[j-1].t>GAP)return -1;return j;}
int request_fill(const Q*q,int end,int r,int64_t t,int delay){
 // For timestamp-only timers, r=-1, strict now>due. For actual quote request, later ordinal.
 int j=r>=0?r+1:0; if(r<0){return -1;} // timed handled by separate helper
 while(j<end&&q[j].t<t+delay)++j;return j<end?j:-1;
}
int timer_fill(const Q*q,int start,int end,int64_t due,int delay){
 int j=start;while(j<end&&(q[j].t<=due||q[j].t<due+delay))++j;return j<end?j:-1;
}
bool eval(const Q*q,int f,int s,int j,int end,int fam,int act,int*v,int*e){
 const int64_t cap=q[f].t+CUT,now=q[j].t;int64_t due=cap;
 int r=-1,target=INT32_MAX,floor=INT32_MIN;
 if(fam==9&&act==0)r=j;
 if(fam==7&&act>0){if(act>70)return false;target=T7[(act-1)/14]+(((act-1)/7)%2)*15;due=std::min(cap,now+H7[(act-1)%7]);}
 if(fam==9&&act>0){if(act>12)return false;if(act<=4)due=std::min(cap,now+H9[act-1]);else{target=T9[act]+std::clamp((q[j].a-q[j].b)/2,5,30);if((act-5)%2)floor=cash(q,f,j,s)-std::max(45,cash(q,f,j,s)/4);}}
 // Only isolated one-contract policy. A full native run may renew or protect;
 // the teacher never misrepresents this counterfactual as actual settlement.
 if(r<0&&act>0)for(int k=j+1;k<end&&q[k].t<due;++k){int c=cash(q,f,k,s);if(c>=target||c<=floor){r=k;break;}}
 for(int l=0;l<3;++l){
  int k=r>=0?request_fill(q,end,r,q[r].t,DL[l]):timer_fill(q,j+1,end,due,DL[l]);
  if(k<0||q[k].t-q[f].t>=MAXAGE)return false;
  v[l]=cash(q,f,k,s);e[l]=k;
 }return true;
}
// entry: [n,2,7] robust maximum, request ordinal, worst observed path,
// best single zero-latency return at same window, 150/300/500 first robust quote.
// ready is actual next ordinal after deadline, not a synthetic time.
extern "C" void entry_teacher(const Q*q,int n,const int32_t*f,int k,int32_t*out,int32_t*ready){
 for(int i=0;i<k;++i){int end=front(q,n,f[i]);ready[i]=end;for(int s=0;s<2;++s){
  int*o=out+(i*2+s)*7;std::fill(o,o+7,NA);if(end<0)continue;
  int best=NA,req=-1,low=INT32_MAX,zbest=NA,hit[3]{-1,-1,-1};int lv[]={150,300,500};int a=f[i];
  for(int j=a;j<end;++j){low=std::min(low,cash(q,a,j,s));if(q[j].t-q[a].t<15000)continue;
   int e0=request_fill(q,end,j,q[j].t,0);if(e0>=0&&q[e0].t-q[a].t<MAXAGE)zbest=std::max(zbest,cash(q,a,e0,s));
   int v=INT32_MAX;bool ok=true;for(int l=0;l<3;++l){int e=request_fill(q,end,j,q[j].t,DL[l]);if(e<0||q[e].t-q[a].t>=MAXAGE){ok=false;break;}int c=cash(q,a,e,s);v=std::min(v,c);}
   if(!ok)continue;
   if(v>best){best=v;req=j;}
   for(int l=0;l<3;++l)if(hit[l]<0&&v>=lv[l])hit[l]=j;
  }if(req>=0){o[0]=best;o[1]=req;o[2]=low;o[3]=zbest;for(int l=0;l<3;++l)o[4+l]=hit[l];}
 }}
}
// [N,5] fill,side,anchor,family,action. Outputs [N,12] cash and reference cash
// per latency, robust relative delta, max downside after anchor, mature,
 // robust advantage, zone damage, sign rescue. No labels from incomplete paths.
extern "C" void contract_teacher(const Q*q,int n,const int32_t*in,int k,int32_t*out){
 int lastf=-1,lastend=-1;
 for(int i=0;i<k;++i){const int*x=in+i*5;int*o=out+i*12;std::fill(o,o+12,NA);
  int f=x[0],s=x[1],j=x[2],fam=x[3],a=x[4];if(f!=lastf){lastf=f;lastend=front(q,n,f);}int end=lastend;
  if(end<0||j<=f||j>=end||q[j].t-q[f].t>=CUT)continue;
  int v[3],b[3],e[3],re[3];if(!eval(q,f,s,j,end,fam,a,v,e)||!eval(q,f,s,j,end,fam,0,b,re))continue;
  int d=INT32_MAX,lo=INT32_MAX;bool damage=false,rescue=true;for(int l=0;l<3;++l){o[l]=v[l];o[3+l]=b[l];d=std::min(d,v[l]-b[l]);damage|=b[l]>=150&&v[l]<150;rescue&=b[l]<=0&&v[l]>0;}
  for(int k=j;k<=*std::max_element(e,e+3);++k)lo=std::min(lo,cash(q,f,k,s));
  o[6]=d;o[7]=lo;o[8]=end;o[9]=d>0;o[10]=damage;o[11]=rescue;
 }
}
// causal compact shape summary for each [fill, side, anchor], no reads > j.
extern "C" void shape(const Q*q,int n,const int32_t*in,int k,float*out){
 for(int i=0;i<k;++i){const int*x=in+3*i;int f=x[0],s=x[1],j=x[2];float*o=out+20*i;
  int mark=cash(q,f,j,s),hi=INT32_MIN,lo=INT32_MAX;double path=0,neg=0;
  int v=cash(q,f,f,s),turns=0,prev=0;for(int z=f;z<=j;++z){int c=cash(q,f,z,s);hi=std::max(hi,c);lo=std::min(lo,c);int d=c-v;path+=std::abs(d);neg+=std::max(0,-d);if(d&&prev&&((d>0)!=(prev>0)))++turns;if(d)prev=d;v=c;}
  o[0]=mark/100.f;o[1]=hi/100.f;o[2]=lo/100.f;o[3]=(hi-mark)/100.f;o[4]=(mark-lo)/100.f;o[5]=(q[j].t-q[f].t)/1000.f;o[6]=path/100;o[7]=neg/100;o[8]=turns;o[9]=(q[j].a-q[j].b)/100.f;
  int ws[]={250,1000,3000,7000,14000};for(int k=0;k<5;++k){int a=j;while(a>0&&q[a-1].t>=q[j].t-ws[k]&&q[a].t-q[a-1].t<=GAP)--a;
   int m0=q[a].a+q[a].b,mt=q[j].a+q[j].b;double p=0;for(int u=a+1;u<=j;++u)p+=std::abs((q[u].a+q[u].b)-(q[u-1].a+q[u-1].b));
   o[10+2*k]=(s?m0-mt:mt-m0)/200.f;o[11+2*k]=p/200.;
  }
 }
}
