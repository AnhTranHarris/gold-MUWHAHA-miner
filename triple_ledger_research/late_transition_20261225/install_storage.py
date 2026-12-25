"""Bounded rolling native state: one slot owner, no per-quote deque transport."""
from pathlib import Path
import sys
s=Path(sys.argv[1])
def get(n):return (s/n).read_text()
def put(n,x):
 p=s/n
 if p.is_symlink():p.unlink()
 p.write_text(x)
def rep(x,a,b,n=1):
 if x.count(a)!=n:raise RuntimeError((a[:120],x.count(a),n))
 return x.replace(a,b)
put('rolling_slots.hpp','''#pragma once
#include <array>
#include <vector>
#include <cstddef>
#include <stdexcept>
namespace tl_rolling_slots {
// Monotonic rolling state grows only with simultaneous live occupancy; a
// power-of-two ring reuses the same slots without deque block churn.
template<class T>class Ring {
 std::vector<T> cells;size_t head=0,count=0;
 void grow(){size_t n=cells.empty()?8:cells.size()*2;std::vector<T> next(n);for(size_t k=0;k<count;k++)next[k]=(*this)[k];cells.swap(next);head=0;}
 size_t index(size_t i)const{return (head+i)&(cells.size()-1);}
public:
 bool empty()const{return count==0;}size_t size()const{return count;}
 T& operator[](size_t i){return cells[index(i)];}const T& operator[](size_t i)const{return cells[index(i)];}
 T& front(){return (*this)[0];}const T& front()const{return (*this)[0];}
 T& back(){return (*this)[count-1];}const T& back()const{return (*this)[count-1];}
 void clear(){head=count=0;}
 void push_back(const T&v){if(count==cells.size())grow();cells[index(count++)]=v;}
 void pop_front(){head=index(1);--count;}
 void pop_back(){--count;}
};
// Fixed logical received-index suffix. Each slot is overwritten only when it
// has fallen outside the exact inherited lookback; no external ordinal map.
template<class T,size_t N>class Fixed {
 std::array<T,N> cells{};size_t next=0;
public:
 void clear(){next=0;}
 bool empty()const{return next==0;}
 const T& operator[](size_t i)const{if(i>=next||next-i>N)throw std::out_of_range("expired rolling prefix");return cells[i%N];}
 const T& back()const{return (*this)[next-1];}
 void push_back(const T&v){cells[next%N]=v;++next;}
};
}
''')
n='rolling_market.hpp';x=get(n)
x=rep(x,'#include <array>','#include <array>\n#include "rolling_slots.hpp"')
a=x.index(' A sum{};double weight=0;std::deque<B> bins;uint64_t seq=0;')
b=x.index(' double get(size_t i,double neutral=0)',a)
x=x[:a]+''' A sum{};double weight=0;tl_rolling_slots::Ring<B> closed;B open{};bool active=false;uint64_t seq=0;
 void seed(int64_t t,const A&initial){sum=initial;weight=1;closed.clear();seq=0;open={key(t),seq,initial,1};active=true;}
 void expire(int64_t t,double alpha){
  double decay=1-alpha;auto remove=[&](const B&b){double w=std::pow(decay,double(seq-b.seq));for(size_t i=0;i<N;i++)sum[i]-=w*b.sum[i];weight-=w*b.weight;};
  while(!closed.empty()&&closed.front().key<t-horizon){remove(closed.front());closed.pop_front();}
  if(active&&open.key<t-horizon){remove(open);active=false;}
  if(!active){sum.fill(0);weight=0;seq=0;}
 }
 void add(int64_t t,double alpha,const A&x,int64_t anchor=-1){
  expire(t,alpha);if(anchor<0)anchor=t;auto k=key(anchor);if(k<t-horizon)return;
  if(active&&open.key>k)throw std::logic_error("rolling EMA chronology");
  ++seq;double rate=1-alpha;
  if(!active||open.key!=k){if(active)closed.push_back(open);open={k,seq,{},0};active=true;}
  auto&b=open;auto elapsed=seq-b.seq;double d=elapsed==0?1.:elapsed==1?rate:std::pow(rate,double(elapsed));b.seq=seq;
  for(size_t i=0;i<N;i++){sum[i]+=alpha*(x[i]-sum[i]);b.sum[i]=d*b.sum[i]+alpha*x[i];}
  weight+=alpha*(1-weight);b.weight=d*b.weight+alpha;
 }
'''+x[b:]
x=rep(x,'std::deque<Witness> q;','tl_rolling_slots::Ring<Witness> q;')
x=rep(x,'std::deque<B>q;int direction','tl_rolling_slots::Ring<B>q;int direction')
put(n,x)
n='v13_received.hpp';x=get(n);x=rep(x,'deque<int> lo,hi;','tl_rolling_slots::Ring<int> lo,hi;');put(n,x)
n='v19_received.hpp';x=get(n);x=rep(x,'tl_source_records::Sequence<int> gaps;','tl_rolling_slots::Fixed<int,16> gaps;')
x=rep(x,'if(gaps.resident()>16)gaps.pop_front();','');put(n,x)
n='v20_received.hpp';x=get(n)
x=rep(x,'tl_source_records::Sequence<int64_t> sg,ab,sp_sum;','struct Prefix{int64_t movement=0,activity=0,spread=0;};tl_rolling_slots::Fixed<Prefix,1025> prefix;')
x=rep(x,'sg.clear();ab.clear();sp_sum.clear();','prefix.clear();')
x=rep(x,'ab[d]-ab[lo]','prefix[d].activity-prefix[lo].activity')
x=rep(x,'sp_sum[d]-sp_sum[lo]','prefix[d].spread-prefix[lo].spread')
x=rep(x,'ab[d]-ab[j]','prefix[d].activity-prefix[j].activity')
x=rep(x,'sg[d]-sg[j]','prefix[d].movement-prefix[j].movement')
x=rep(x,'sp_sum[d]-sp_sum[j]','prefix[d].spread-prefix[j].spread')
x=rep(x,'sg.push_back(sg.back()+(delta>0)-(delta<0));ab.push_back(ab.back()+abs(delta));sp_sum.push_back(sp_sum.back()+v.a-v.b);}else{sg.push_back(0);ab.push_back(0);sp_sum.push_back(v.a-v.b);}if(sg.resident()>1025){sg.pop_front();ab.pop_front();sp_sum.pop_front();}', 'const auto pfx=prefix.back();prefix.push_back({pfx.movement+(delta>0)-(delta<0),pfx.activity+abs(delta),pfx.spread+v.a-v.b});}else{prefix.push_back({0,0,v.a-v.b});}')
put(n,x)
# The same proof-backed mirrored V12 state, independent of offer and admission
# experiments; retain exact projection and every directional feature.
n='v12_received.hpp';x=get(n)
x=rep(x,'void write(float*&o,double p,int64_t t,int h){*o++=dir;*o++=tanh((p-anchor)/h);*o++=tanh((p-ex)/h);','void write(float*&o,double p,int64_t t,int h,bool invert=false){*o++=invert?-dir:dir;*o++=tanh((p-(invert?-anchor:anchor))/h);*o++=tanh((p-(invert?-ex:ex))/h);')
x=rep(x,'DC dc[2][2][4],float*out','DC dc[2][4],float*out')
x=rep(x,'dc[s][k][j].write(out,k?c:p,q[i].t,hs[j]);','dc[s?1-k:k][j].write(out,k?c:p,q[i].t,hs[j],s!=0);')
x=rep(x,'DC dc[2][2][4]{};','DC dc[2][4]{};')
x=rep(x,'for(auto &ss:dc)for(auto &cc:ss)for(auto &d:cc)d=DC{};','for(auto &cc:dc)for(auto &d:cc)d=DC{};',2)
x=rep(x,'for(int s=0;s<2;s++)for(int c=0;c<2;c++){int k=s?1-c:c;double p=(k?q[i].a:q[i].b)*(s?-1:1);auto range=market[k].signed_range(s);for(int h=0;h<4;h++)dc[s][c][h].add(p,q[i].t,hs[h],range);}', 'for(int k=0;k<2;k++){double p=k?q[i].a:q[i].b;auto range=market[k].signed_range(false);for(int h=0;h<4;h++)dc[k][h].add(p,q[i].t,hs[h],range);}')
put(n,x)
# Compile an AVX1/Sandy Bridge native research path without fast-math or FMA.
n='.build_native_retention.sh';x=get(n)
x=rep(x,"'g++ -O2 -ffp-contract=off -std=c++17'","'g++ -O3 -mavx -ffp-contract=off -std=c++17'")
put(n,x)
print('Allocation-reusing finite clocks, fixed per-quote prefix/gap slots and mirrored direction state installed')
