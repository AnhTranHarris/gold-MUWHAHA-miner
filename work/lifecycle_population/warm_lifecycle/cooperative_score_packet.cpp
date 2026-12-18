// Exact source-order float32 scoring. Each model matrix product stays in
// its original independent BUY/SELL, mode and head. No FMA/reassociation.
#include <cstddef>
static inline float clamp(float x,float lo,float hi) noexcept {
    // Strict comparisons preserve signed zero at the boundary, like np.clip.
    return x<lo?lo:(x>hi?hi:x);
}
extern "C" int tl_v15_score(const float* b,const float* s,const float* costs,
                            float bt,float ba,float st,float sa,float* out) noexcept {
    const float* r[2]={b,s};const float t[2]={bt,st},a[2]={ba,sa};
    for(std::size_t i=0;i<2;++i){
        const float* x=r[i];
        const float w=clamp(x[0],0.f,1.f),m=clamp(x[1],0.f,1.f);
        const float cash=.5f+.5f*t[i],failure=clamp(x[3],0.f,1.f);
        const float exclusive=clamp(x[4],0.f,1.f),best=clamp(x[5],0.f,1.f);
        const float a0=clamp(x[7],0.f,1.f),a1=.5f+.5f*a[i],v=clamp(x[10],0.f,1.f);
        out[i]=(.68f*w+.17f*m)+.15f*cash;
        out[2+i]=(((.57f*w+.18f*m)+.18f*cash)-.04f*failure)+.07f*exclusive;
        out[4+i]=(((((.55f*w+.15f*m)+.12f*cash)+.07f*a0)+.04f*a1)+.04f*v)+.03f*best;
        out[6+i]=(((.39f*w+.17f*m)+.33f*cash)+.06f*a1)+.05f*v;
    }
    for(std::size_t k=0;k<3;++k)out[8+k]=clamp(.026f*costs[2*k]+.025f*costs[2*k+1],-.02f,.12f);
    return 1;
}
extern "C" int tl_v17_regime_score(const float* g,const float* ac,const float* v,
                                  const float* d,float rt,float* out) noexcept {
    const float vh=v[0]-.5f;
    out[0]=((((g[1]+4.f*(g[0]-rt))+.3f*g[3])+.3f*g[2])+.3f*vh)+.3f*(ac[0]-rt);
    out[1]=(d[0]+.3f*d[1])+.08f*vh;
    return 1;
}
