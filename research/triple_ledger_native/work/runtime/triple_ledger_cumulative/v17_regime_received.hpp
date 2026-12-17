#pragma once
#include <deque>
namespace hgaovl17 {
using namespace std;
struct W{int64_t ms;int l=0;deque<int>bl,bh,al,ah;double rv=0,tv=0,spread=0,up=0,down=0;W(int64_t t):ms(t){};void add(const vector<Q>&q,int i){auto z=q[i];spread+=z.a-z.b;if(i){double d=.5*(z.a+z.b-q[i-1].a-q[i-1].b);rv+=d*d;tv+=abs(d);up+=max(d,0.);down+=max(-d,0.);}while(l<i&&q[l].t<z.t-ms){double d=.5*(q[l+1].a+q[l+1].b-q[l].a-q[l].b);rv-=d*d;tv-=abs(d);up-=max(d,0.);down-=max(-d,0.);spread-=q[l].a-q[l].b;l++;}while(!bl.empty()&&q[bl.back()].b>=z.b)bl.pop_back();bl.push_back(i);while(!bh.empty()&&q[bh.back()].b<=z.b)bh.pop_back();bh.push_back(i);while(!al.empty()&&q[al.back()].a>=z.a)al.pop_back();al.push_back(i);while(!ah.empty()&&q[ah.back()].a<=z.a)ah.pop_back();ah.push_back(i);while(bl.front()<l)bl.pop_front();while(bh.front()<l)bh.pop_front();while(al.front()<l)al.pop_front();while(ah.front()<l)ah.pop_front();}
void feat(const vector<Q>&q,int i,float*&p){auto z=q[i];double sb=z.a-z.b,db=z.b-q[l].b,da=z.a-q[l].a,rb=q[bh.front()].b-q[bl.front()].b,ra=q[ah.front()].a-q[al.front()].a,den=1+sqrt(max(0.,rv))+sb;*p++=db/den;*p++=da/den;*p++=(z.b-q[bl.front()].b)/(1+rb);*p++=(q[ah.front()].a-z.a)/(1+ra);*p++=(db+da)/(2+2*max(0.,tv));*p++=log1p(max(0.,rv))/12;*p++=log1p(rb)/10;*p++=log1p(ra)/10;*p++=(up-down)/(1+up+down);*p++=double(q[bh.front()].t-q[bl.front()].t)/ms;*p++=double(q[ah.front()].t-q[al.front()].t)/ms;*p++=log1p(i-l)/16;*p++=(sb-spread/(i-l+1))/(1+spread/(i-l+1));*p++=double(z.t-q[l].t)/ms;}};

}
