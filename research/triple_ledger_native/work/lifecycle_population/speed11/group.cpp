#include <cstdint>
using Run = int (*)(void*, const void*, int64_t*, double*);
extern "C" int tl_group(void* callback, void* const* configs, int n, const void* x, double* out) {
    if (!callback || !configs || n<=0 || !x || !out) return 0;
    auto run=reinterpret_cast<Run>(callback);
    for(int j=0;j<n;++j) {
        int64_t count=0;
        if(!configs[j] || run(configs[j],x,&count,out+j)!=0 || count!=1) return 0;
    }
    return 1;
}
