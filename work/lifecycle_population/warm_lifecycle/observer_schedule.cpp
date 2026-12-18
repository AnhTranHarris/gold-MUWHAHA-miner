// Exact read-only scheduling, no policy, forecasting, or state ownership.
#include <cstdint>
#include <limits>
using I = int32_t;
using L = int64_t;
using Count = int(*)(void*,int,int,int,int);
using Read = int(*)(void*,int,int,int,int,int,int64_t,int64_t*,double*,double*,float*);
extern "C" L tl_lane_counts(void* owner,Count count,const I* keys,I nk,I* counts) {
    if(!owner||!count||!keys||!counts||nk<0) return -1;
    L total=0;
    for(I k=0;k<nk;++k) {
        auto a=keys+4*k; I n=count(owner,a[0],a[1],a[2],a[3]);
        if(n<0) return -1;
        counts[k]=n;total+=n;
    }
    return total;
}
extern "C" L tl_lane_reads(void* owner,Read read,const I* keys,I nk,const I* counts,L cut,L capacity,I* offsets,I* lanes,L* m,double* hist,double* path,float* r1) {
    if(!owner||!read||nk<0||capacity<0||capacity>std::numeric_limits<I>::max())return -1;
    L n=0;
    for(I k=0;k<nk;++k) {
        offsets[k]=static_cast<I>(n);
        auto a=keys+4*k;
        if(counts[k]<0)return -1;
        for(I i=0;i<counts[k];++i) {
            if(n>=capacity)return -1;
            if(read(owner,a[0],a[1],a[2],a[3],i,cut,m+n*14,hist+n*300,path+n*24,r1+n*134)){
                lanes[n]=i;++n;
            }
        }
    }
    offsets[nk]=static_cast<I>(n);return n;
}
