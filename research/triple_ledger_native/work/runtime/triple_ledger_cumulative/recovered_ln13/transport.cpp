// Evidence-only transport for the recovered original LN13 Market geometry.
// Timestamp grouping and midpoint origin are inherited from LN15 scanner.cpp.
// This is NOT the missing original LN13 fast.cpp main or LN14 learner.
#include "geometry.hpp"
#include <cstdint>
struct Quote { int64_t t; int32_t b,a; };
static_assert(sizeof(Quote)==16);
extern "C" int ln13_geometry_read(const Quote* q, int64_t n, const int64_t* ids, int64_t k, float* out) {
    if(!q || n<=0 || k<0 || (k && (!ids || !out))) return -1;
    if(!k) return 0;
    Market m; const double origin=.5*(double(q[0].b)+q[0].a); int64_t j=0;
    for(int64_t i=0;i<n && j<k;) {
        int64_t end=i;
        while(end+1<n && q[end+1].t==q[i].t) ++end;
        const Quote& v=q[end];
        if(v.b<=0 || v.a<v.b || (i && v.t<q[i-1].t) || ids[j]<end) return -2;
        m.push(v.t,.5*(double(v.b)+v.a)-origin,double(v.a)-v.b);
        if(ids[j]==end) { m.feat(v.t,out+j*B); ++j; }
        i=end+1;
    }
    return j==k?0:-3;
}
