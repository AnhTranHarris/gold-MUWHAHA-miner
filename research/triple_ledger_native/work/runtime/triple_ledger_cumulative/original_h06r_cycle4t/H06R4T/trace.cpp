#include <vector>
#include <array>
#include <deque>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <stdexcept>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
struct Window{int64_t ms;int l=0;deque<int> lo,hi;double tv=0;Window(int64_t t):ms(t){};void add(const vector<Q>&q,int i){if(i)tv+=abs(double(q[i].b)+q[i].a-q[i-1].b-q[i-1].a);while(l<i&&q[l].t<q[i].t-ms){tv-=abs(double(q[l+1].b)+q[l+1].a-q[l].b-q[l].a);l++;}while(!lo.empty()&&q[lo.back()].a>=q[i].a)lo.pop_back();lo.push_back(i);while(!hi.empty()&&q[hi.back()].b<=q[i].b)hi.pop_back();hi.push_back(i);while(lo.front()<l)lo.pop_front();while(hi.front()<l)hi.pop_front();}};
void emitfeat(const vector<Q>&q,int i,const array<Window,4>&w,double es,double ea,double em,float*out){double b=q[i].b,a=q[i].a,m=.5*(a+b),sp=a-b;for(auto&v:w){double low=q[v.lo.front()].a,high=q[v.hi.front()].b,den=1+max(0.,high-low)+sp;double old=.5*(q[v.l].a+q[v.l].b);*out++=(a-low)/den;*out++=(high-b)/den;*out++=(m-old)/(1+v.tv*.5+sp);*out++=(a-q[v.l].a)/den;*out++=(b-q[v.l].b)/den;*out++=log1p(max(0.,high-low))/8;*out++=log1p(max(0.,v.tv*.5))/10;*out++=log1p(i-v.l)/10;*out++=log1p(double(q[i].t-q[v.lo.front()].t))/12;*out++=log1p(double(q[i].t-q[v.hi.front()].t))/12;*out++=(m-old)/den;*out++=sp/den;}
 *out++=log1p(sp)/5;*out++=(sp-es)/(1+es);*out++=log1p(max(0.,ea))/6;*out++=em/(1+ea);*out++=i?log1p(double(q[i].t-q[i-1].t))/12:0;*out++=i?(b-q[i-1].b)/(1+es+ea):0;*out++=i?(a-q[i-1].a)/(1+es+ea):0;*out++=sin(6.283185307179586*(q[i].t%86400000)/86400000.);*out++=cos(6.283185307179586*(q[i].t%86400000)/86400000.);*out++=log1p(double(q[i].t-q[w[3].l].t))/12;*out++=i>=4?(m-.5*(q[i-4].a+q[i-4].b))/(1+ea*4+sp):0;*out++=i>=16?(m-.5*(q[i-16].a+q[i-16].b))/(1+ea*16+sp):0;}
struct DC{int dir=0;double anchor=0,ex=0,prev=0;int64_t start=0,ext=0,prior=0;void add(double p,int64_t t,int h){if(!start){anchor=ex=p;start=ext=t;return;}if(!dir){if(p>=anchor+h||p<=anchor-h){dir=p>anchor?1:-1;ex=p;ext=t;}return;}if(dir*(p-ex)>=0){ex=p;ext=t;}else if(dir*(ex-p)>=h){prev=abs(ex-anchor)/h;prior=t-start;anchor=ex;ex=p;dir=-dir;start=ext=t;}}void write(float*&o,double p,int64_t t,int h){*o++=dir;*o++=tanh((p-anchor)/h);*o++=tanh((p-ex)/h);*o++=tanh(prev/3);*o++=log1p(double(t-start))/15;*o++=log1p(double(t-ext))/15;*o++=log1p(double(prior))/15;}};
constexpr int D=80;
void emit(const vector<Q>&q,int i,DC dc[2][2][4],float*out){int hs[]={5,15,45,120};for(int s=0;s<2;s++){double p=s?-q[i].a:q[i].b,c=s?-q[i].b:q[i].a;for(int k=0;k<2;k++)for(int j=0;j<4;j++)dc[s][k][j].write(out,k?c:p,q[i].t,hs[j]);for(int w:{8,32,128}){int l=max(0,i-w);double pos=0,neg=0,rv=0,lead=0,lag=0,up=0,dn=0,lo=p,hi=p;double lastp=0,lastc=0;for(int j=l+1;j<=i;j++){double dp=s?double(q[j-1].a)-q[j].a:double(q[j].b)-q[j-1].b;double da=s?double(q[j-1].b)-q[j].b:double(q[j].a)-q[j-1].a;pos+=max(0.,dp);neg+=max(0.,-dp);rv+=dp*dp+da*da;lead+=lastc*dp;lag+=lastp*da;lastp=dp;lastc=da;up+=(dp>0&&da<=0);dn+=(dp<0&&da>=0);double v=s?-q[j].a:q[j].b;lo=min(lo,v);hi=max(hi,v);}double den=1+sqrt(rv)+q[i].a-q[i].b;*out++=tanh((pos-neg)/den);*out++=(p-lo)/den;*out++=(hi-p)/den;*out++=(pos-neg)/(1+pos+neg);*out++=(lead-lag)/(1+rv);*out++=up/max(1,i-l);*out++=dn/max(1,i-l);*out++=log1p(double(q[i].t-q[l].t))/15;}}}
extern "C" void scan(const Q* data,int n,const int* f,int N,float* dc_out,float* x_out,int* group){
vector<Q> q(data,data+n); array<Window,4>w{Window(2000),Window(10000),Window(30000),Window(120000)};double es=q[0].a-q[0].b,ea=0,em=0;DC dc[2][2][4];int hs[]={5,15,45,120};int j=0;
for(int i=0;i+1<n&&j<N;i++){
 double b=q[i].b,a=q[i].a,sp=a-b,dm=i?.5*(b+a-q[i-1].b-q[i-1].a):0;for(auto&v:w)v.add(q,i);double alpha=i?1-exp(-max(1.,double(q[i].t-q[i-1].t))/3000.):1.;es+=alpha*(sp-es);ea+=.025*(abs(dm)-ea);em+=.025*(dm-em);
 if(i&&q[i].t-q[i-1].t>2000){for(auto &ss:dc)for(auto &cc:ss)for(auto &d:cc)d=DC{};}for(int s=0;s<2;s++)for(int c=0;c<2;c++){double p=s?-(c?q[i].b:q[i].a):(c?q[i].a:q[i].b);for(int h=0;h<4;h++)dc[s][c][h].add(p,q[i].t,hs[h]);}
 if(f[j]-1!=i)continue;int reason=0;
 if(i>=16&&q[i].t-q[w[1].l].t>=8000){double range=max(0.,double(q[w[1].hi.front()].b)-q[w[1].lo.front()].a);double d=1+range+sp;bool buy_ext=a-q[w[1].lo.front()].a<=.12*d&&dm<0;bool sell_ext=q[w[1].hi.front()].b-b<=.12*d&&dm>0;bool buy_recovery=dm>0&&a-q[w[0].lo.front()].a<.28*d&&q[i].b>q[i-1].b;bool sell_recovery=dm<0&&q[w[0].hi.front()].b-b<.28*d&&q[i].a<q[i-1].a;if(buy_ext||sell_ext)reason=1;if(buy_recovery||sell_recovery)reason|=2;if(reason&&sp>1.5*es+2)reason=0;}
 while(j<N&&f[j]-1==i){emitfeat(q,i,w,es,ea,em,x_out+j*60);emit(q,i,dc,dc_out+j*160);group[j]=reason;j++;}
}
if(j!=N)throw runtime_error("missing rows");}
