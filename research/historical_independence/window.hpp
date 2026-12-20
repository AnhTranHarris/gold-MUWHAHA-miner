#pragma once
#include <cstddef>
#include <cstdint>
#include <stdexcept>
// A single monotonic cursor shared by V9, V10 and V11. Keep one quote of
// chronological slack because a received fill can precede its decision frame.
// The visitor only receives filled probes within the operational time window.
// The immutable research archive is not an input to a policy outside this range.
namespace tlhistorical {
constexpr int64_t window_ms=120000;
struct Recent {
 size_t first=0;
 int highest=-1;
 uint64_t visits=0,expired=0,queries=0,backsteps=0,peak=0;
 template<class Q,class Probes,class F> void each(const Q*q,int d,const Probes&probes,F fn) {
  if(d<0||d<highest-1)throw std::logic_error("source frontier exceeds one quote slack");
  if(d<highest)++backsteps;
  if(d>highest)highest=d;
  int64_t stable=q[highest>0?highest-1:0].t-window_ms;
  while(first<probes.size()&&q[probes[first].decision].t<stable){++first;++expired;}
  int64_t cutoff=q[d].t-window_ms;int last=-1;uint64_t count=0;++queries;
  for(size_t i=first;i<probes.size();++i){
   const auto&p=probes[i];if(p.decision>d||p.fill<0||p.fill>d)break;
   if(q[p.decision].t<cutoff||p.fill==last)continue;
   if(fn(p)){last=p.fill;++count;++visits;}
  }
  if(count>peak)peak=count;
 }
};
}
