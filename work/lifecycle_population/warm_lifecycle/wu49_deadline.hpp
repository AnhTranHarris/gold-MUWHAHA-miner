#pragma once
// A pure scheduling predicate, derived only from the current/previous received
// quote and pending decision ordinals. The original processing loops remain
// authoritative. Return true on any ambiguous layout, first quote, or gap.
namespace tlwake {
inline uint64_t checks=0, skipped_passes=0, avoided_visits=0;
template<class Pending> bool crossed(const Pending& pending,const Q*q,int j,int lag,int shift,bool strict=false) {
 if(pending.empty())return false;
 if(j<=0)return true;
 int first=*pending.begin(), last=*pending.rbegin();
 if(first<0||last<first||last+shift>j)return true;
 const int64_t lo=q[j-1].t-lag, hi=q[j].t-lag;
 if(lo==hi)return false;
 if(strict ? (q[last+shift].t<lo||q[first+shift].t>=hi)
           : (q[last+shift].t<=lo||q[first+shift].t>hi))return false;
 auto a=q+first+shift,b=q+last+shift+1;
 const Q* p=strict ? std::lower_bound(a,b,lo,[](const Q&v,int64_t t){return v.t<t;})
                  : std::upper_bound(a,b,lo,[](int64_t t,const Q&v){return t<v.t;});
 if(p==b)return false;
 const auto it=pending.lower_bound(int(p-q)-shift);
 return it!=pending.end() && (strict?q[*it+shift].t<hi:q[*it+shift].t<=hi);
}
template<class Pending> bool run(const Pending&p,bool due){
 ++checks;if(!due){++skipped_passes;avoided_visits+=p.size();}
 return due;
}
}
