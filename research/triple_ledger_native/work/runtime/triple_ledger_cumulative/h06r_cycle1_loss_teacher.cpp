#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include <array>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int S=17,F=46,Y=10,NA=-1000000000;
constexpr int widths[6]={1000,5000,15000,30000,60000,300000};
struct Bar{int o,h,l,c,n;};
struct Bars{int64_t origin;int width;vector<Bar> bars;vector<int> prev;Bars(const Q*q,int n,int w):width(w){origin=q[0].t/w;int N=q[n-1].t/w-origin+1;prev.resize(N);int last=-1;for(int j=0;j<n;){int64_t bucket=q[j].t/w;int v=q[j].b+q[j].a;Bar b{v,v,v,v,0};do{v=q[j].b+q[j].a;b.h=max(b.h,v);b.l=min(b.l,v);b.c=v;b.n++;j++;}while(j<n&&q[j].t/w==bucket);int k=bucket-origin;for(int z=last+1;z<=k;z++)prev[z]=int(bars.size())-1;bars.push_back(b);last=k;}}
 void get(int64_t t,int sg,int cost,float*x)const{int k=t/width-origin;int j=prev[k];if(j<0){for(int z=0;z<4;z++)x[z]=0;return;}auto b=bars[j];auto a=bars[max(0,j-2)];x[0]=asinh(sg*(b.c-b.o)/(2.*cost));x[1]=sg*(2.*b.c-b.h-b.l)/max(1,b.h-b.l);x[2]=asinh((b.h-b.l)/(2.*cost));x[3]=asinh(sg*(b.c-a.o)/(2.*cost));}
};
struct Engine{const Q*q;int n;vector<Bars> bars;Engine(const Q*q_,int n_):q(q_),n(n_){for(auto w:widths)bars.emplace_back(q,n,w);}};
extern "C" void* make(const Q*q,int n){return new Engine(q,n);}extern "C" void destroy(void*p){delete (Engine*)p;}
// Event observations: 16 time milestones plus actual reference request. Deduplicate and sort in Python.
// y: immediate execution, advantage vs reference, delayed cash increments 1/3/5s,
// 3s and 8s executable trajectory classes, future maximum/minimum delta, positive-run duration.
extern "C" void scan(void*p,const int*f,const int8_t*s,const int16_t*ref,int N,float*x,int32_t*off,int32_t*y,int8_t*group,int8_t*strictout){auto&e=*(Engine*)p;auto q=e.q;int n=e.n;const int ages[]={250,500,1000,2000,3000,5000,7000,9000,12000,15000,18000,21000,24000,26000,28000,29000};
 for(int i=0;i<N;i++){int u=f[i],sg=s[i]?-1:1,rr=ref[i]>0?u+ref[i]:n;int64_t t=q[u].t;int cost=max(10,q[u].a-q[u].b+2);auto mark=[&](int j){return -(s[i]?q[u].b-q[j].a-2:q[j].b-q[u].a-2);};int end=u;while(end+1<n&&q[end+1].t<=t+30000&&q[end+1].t-q[end].t<=2000)end++;bool strict=end>u&&end+1<n&&q[end+1].t>t+30000&&q[end+1].t-q[end].t<=2000;strictout[i]=strict;
 int refcash=rr<end?mark(rr+1):NA,hi=mark(u),lo=hi,hiidx=u,last=hi,cross=0,run=-1,maxrun=0,next=0;double ef=0,af=0,es=0,as=0,ba=0;bool ever=false;
 for(int j=u+1;j<=end;j++){int v=mark(j),dv=v-last,age=q[j].t-t;cross+=(v>0)!=(last>0);last=v;if(v>hi){hi=v;hiidx=j;}lo=min(lo,v);ever|=v>0;if(v>0){if(run<0)run=j;maxrun=max(maxrun,int(q[j].t-q[run].t));}else run=-1;ef=.8*ef+.2*dv;af=.8*af+.2*abs(dv);es=.97*es+.03*dv;as=.97*as+.03*abs(dv);ba=.9*ba+.1*sg*((q[j].b-q[j-1].b)-(q[j].a-q[j-1].a));int ids[S],k=0;while(next<16&&age>=ages[next])ids[k++]=next++;if(j==rr)ids[k++]=16;if(!k)continue;
 float z[F];z[0]=1;z[1]=age/30000.;z[2]=asinh(v/double(cost));z[3]=asinh(hi/double(cost));z[4]=asinh(lo/double(cost));z[5]=asinh((hi-v)/double(cost));z[6]=asinh((v-lo)/double(cost));z[7]=ef/(af+.001);z[8]=es/(as+.001);z[9]=asinh(ef/double(cost));z[10]=asinh(ba/double(cost));z[11]=asinh((q[j].a-q[j].b)/double(cost));z[12]=asinh(cross/5.);z[13]=(q[j].t-q[hiidx].t)/30000.;z[14]=run<0?0:min(1.,(q[j].t-q[run].t)/8000.);z[15]=min(1.,maxrun/8000.);for(int b=0;b<6;b++)e.bars[b].get(q[j].t,sg,cost,z+16+4*b);z[40]=asinh(cost/20.);z[41]=asinh((j-u)*1000./max(1,age));z[42]=asinh((q[j].t-q[j-1].t)/100.);z[43]=sin(6.28318530718*(q[j].t%86400000)/86400000.);z[44]=cos(6.28318530718*(q[j].t%86400000)/86400000.);z[45]=asinh(sg*((q[j].b+q[j].a)-(q[u].b+q[u].a))/(2.*cost));
 int label[Y];fill(label,label+Y,NA);if(j<end){int im=mark(j+1);label[0]=im;if(refcash!=NA)label[1]=im-refcash;const int delays[]={1000,3000,5000};for(int a=0;a<3;a++){int64_t target=q[j].t+delays[a];if(target>t+29000)continue;int h=lower_bound(q+j+1,q+end+1,target,[](const Q& a,int64_t b){return a.t<b;})-q;if(h<end)label[2+a]=mark(h+1)-im;}
 // Label future requests, not instantaneous marks: eligible request h, executable next quote h+1.
 if(strict){for(int a=0;a<2;a++){int64_t limit=min<int64_t>(q[j].t+(a?8000:3000),t+30000);int mx=NA,mn=-NA,pr=-1,ex=-1,ps=0,espan=0,target=max(cost,v+cost);for(int h=j+1;h<end&&q[h+1].t<=limit;h++){int w=mark(h+1);mx=max(mx,w);mn=min(mn,w);if(w>0){if(pr<0)pr=h+1;ps=max(ps,int(q[h+1].t-q[pr].t));}else pr=-1;if(w>=target){if(ex<0)ex=h+1;espan=max(espan,int(q[h+1].t-q[ex].t));}else ex=-1;}if(mx!=NA){label[5+a]=mx<=0?0:ps<1000?1:(mx>=max(3*cost,hi+cost)&&espan>=1000)?3:2;if(a){label[7]=mx-im;label[8]=mn-im;label[9]=ps;}}}}}
 for(int b=0;b<k;b++){int ix=i*S+ids[b];off[ix]=j-u;copy(z,z+F,x+ix*F);copy(label,label+Y,y+ix*Y);group[ix]=s[i]*3+(v>0?2:ever?1:0);}
 }}}
