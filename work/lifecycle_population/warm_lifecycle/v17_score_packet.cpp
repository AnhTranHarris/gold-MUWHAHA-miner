// Exact singleton prediction packet. Every original state-head result remains
// independent. Common arithmetic is reused only within this side/schedule.
// Compile without reassociation or FMA: original NumPy float32 op boundaries.
#include <cstddef>
extern "C" int tl_v17_score_packet(const float* g,const float* ac,
                                    const float* vi,const float* v,
                                    float rt,float* out) noexcept {
    const float vh=vi[0]-.5f;
    const float ar=ac[0]-rt;
    out[21]=(g[2]+.25f*g[3])+.1f*vh;
    const float quality=((((g[1]+4.f*(g[0]-rt))+.35f*g[5])+.25f*(g[4]-.5f))+.2f*vh)+.25f*ar;
    const float vp=.15f*vh;
    const float ap=.15f*ar;
    for(std::size_t st=0;st<7;++st) {
        const float* x=v+4*st;
        const float delta=x[1]-rt*x[2];
        out[st]=quality;
        out[7+st]=(((x[0]+4.f*delta)-.15f*x[3])+vp)+ap;
        out[14+st]=(x[0]+.35f*delta)-.1f*x[3];
    }
    return 1;
}
