#pragma once
#include <deque>
namespace hgaovl_event {
using namespace std;
struct Window{int64_t ms;int l=0;deque<int> lo,hi;double tv=0;Window(int64_t t):ms(t){};void add(const vector<Q>&q,int i){if(i)tv+=abs(double(q[i].b)+q[i].a-q[i-1].b-q[i-1].a);while(l<i&&q[l].t<q[i].t-ms){tv-=abs(double(q[l+1].b)+q[l+1].a-q[l].b-q[l].a);l++;}while(!lo.empty()&&q[lo.back()].a>=q[i].a)lo.pop_back();lo.push_back(i);while(!hi.empty()&&q[hi.back()].b<=q[i].b)hi.pop_back();hi.push_back(i);while(lo.front()<l)lo.pop_front();while(hi.front()<l)hi.pop_front();}};
void emitfeat(const vector<Q>&q,int i,const array<Window,4>&w,double es,double ea,double em,float*out){double b=q[i].b,a=q[i].a,m=.5*(a+b),sp=a-b;for(auto&v:w){double low=q[v.lo.front()].a,high=q[v.hi.front()].b,den=1+max(0.,high-low)+sp;double old=.5*(q[v.l].a+q[v.l].b);*out++=(a-low)/den;*out++=(high-b)/den;*out++=(m-old)/(1+v.tv*.5+sp);*out++=(a-q[v.l].a)/den;*out++=(b-q[v.l].b)/den;*out++=log1p(max(0.,high-low))/8;*out++=log1p(max(0.,v.tv*.5))/10;*out++=log1p(i-v.l)/10;*out++=log1p(double(q[i].t-q[v.lo.front()].t))/12;*out++=log1p(double(q[i].t-q[v.hi.front()].t))/12;*out++=(m-old)/den;*out++=sp/den;}
 *out++=log1p(sp)/5;*out++=(sp-es)/(1+es);*out++=log1p(max(0.,ea))/6;*out++=em/(1+ea);*out++=i?log1p(double(q[i].t-q[i-1].t))/12:0;*out++=i?(b-q[i-1].b)/(1+es+ea):0;*out++=i?(a-q[i-1].a)/(1+es+ea):0;*out++=sin(6.283185307179586*(q[i].t%86400000)/86400000.);*out++=cos(6.283185307179586*(q[i].t%86400000)/86400000.);*out++=log1p(double(q[i].t-q[w[3].l].t))/12;*out++=i>=4?(m-.5*(q[i-4].a+q[i-4].b))/(1+ea*4+sp):0;*out++=i>=16?(m-.5*(q[i-16].a+q[i-16].b))/(1+ea*16+sp):0;}
struct Clock {
 vector<Q> q;array<Window,4>w{Window(2000),Window(10000),Window(30000),Window(120000)};double es=0,ea=0,em=0;int64_t last=-1000000000000LL;int month=-1,ordinal=-1;array<float,60>x{};int reason=0;
 int advance(const Q*all,int j,bool nat){int m=aovl_source_month(all[j].t);if(m!=month){q.clear();w={Window(2000),Window(10000),Window(30000),Window(120000)};es=all[j].a-all[j].b;ea=em=0;last=-1000000000000LL;month=m;}if(ordinal>=0&&ordinal+1!=j)throw logic_error("V11 event clock frontier");ordinal=j;q.push_back(all[j]);int i=int(q.size())-1;
double b=q[i].b,a=q[i].a,sp=a-b,dm=i?.5*(b+a-q[i-1].b-q[i-1].a):0;for(auto&v:w)v.add(q,i);double alpha=i?1-exp(-max(1.,double(q[i].t-q[i-1].t))/3000.):1.;es+=alpha*(sp-es);ea+=.025*(abs(dm)-ea);em+=.025*(dm-em);

reason=0; // independent clocks: extreme acquisition/distribution and first recovery of executable side.
 if(i>=16&&q[i].t-last>=10000&&q[i].t-q[w[1].l].t>=8000){double range=max(0.,double(q[w[1].hi.front()].b)-q[w[1].lo.front()].a);double d=1+range+sp;bool buy_ext=a-q[w[1].lo.front()].a<=.12*d&&dm<0;bool sell_ext=q[w[1].hi.front()].b-b<=.12*d&&dm>0;bool buy_recovery=dm>0&&a-q[w[0].lo.front()].a<.28*d&&q[i].b>q[i-1].b;bool sell_recovery=dm<0&&q[w[0].hi.front()].b-b<.28*d&&q[i].a<q[i-1].a;
  if(buy_ext||sell_ext)reason=1;if(buy_recovery||sell_recovery)reason|=2; // not an entry-side label, model chooses one direction.
  if(reason&&sp>1.5*es+2)reason=0;
 }
if(nat||reason)emitfeat(q,i,w,es,ea,em,x.data());if(reason)last=q[i].t;return nat?0:reason;}
};
}
