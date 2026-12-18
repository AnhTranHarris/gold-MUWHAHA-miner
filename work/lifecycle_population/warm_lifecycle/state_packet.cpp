// Exact V17 state design: 211 original basis + 7 state flags + 51 gated interactions.
// No score, model weight, side, or authority is shared across the schedules.
#include <cstring>
extern "C" int tl_v17_state_packet(const float* basis, float* output) noexcept {
    if (!basis || !output) return 0;
    constexpr int select[17]={1,3,4,7,11,19,25,30,39,49,52,60,70,80,100,120,140};
    constexpr int width=269;
    // The three occupancy gates use the identical selected values.
    float gated[3][51];
    for (int bucket=0;bucket<3;++bucket)
        for (int gate=0;gate<3;++gate)
            for (int j=0;j<17;++j)
                gated[bucket][gate*17+j]=(gate==bucket?1.0f:0.0f)*basis[select[j]];
    for (int state=0;state<7;++state) {
        float* dst=output+state*width;
        std::memcpy(dst,basis,211*sizeof(float));
        for(int j=0;j<7;++j)dst[211+j]=state==j?1.0f:0.0f;
        std::memcpy(dst+218,gated[state==6?2:state/3],51*sizeof(float));
    }
    return 1;
}
