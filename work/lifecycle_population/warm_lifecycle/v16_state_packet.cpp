// WU18. Exact original V16 statefeat, all seven states, independent BUY/SELL
// basis. No learned weights or forecast arithmetic in this helper.
// Original frozen research.py SHA-256:
// e0d4097d99a3c9c0714b173a531d92c958489e90316ae3ea54ea8735e004d52a
#include <cstring>
#include <cstddef>
extern "C" int tl_v16_state_packet(const float* buy,const float* sell,int rows,float* result) noexcept {
    if (!buy || !sell || !result || rows<1 || rows>64) return 0;
    constexpr int idx[]={1,2,5,6,8,9,10,12,15,17,22,23,26,27,30,38,40,45,54,72,89,104,121,138};
    constexpr int B=239,F=318;
    const float* basis[2]={buy,sell};
    for(int side=0;side<2;++side) {
        for(int st=0;st<7;++st) {
            const int family=st==6?2:st/3;
            for(int i=0;i<rows;++i) {
                const float* b=basis[side]+std::size_t(i)*B;
                float* f=result+((std::size_t(side)*7+st)*rows+i)*F;
                std::memcpy(f,b,B*sizeof(float));
                for(int k=0;k<7;++k)f[B+k]=st==k?1.0f:0.0f;
                // Preserve floating multiplication incl. the original signed
                // zero. No memset of features or fast-math.
                for(int g=0;g<3;++g)
                    for(int k=0;k<24;++k)
                        f[B+7+g*24+k]=(family==g?1.0f:0.0f)*b[idx[k]];
            }
        }
    }
    return 1;
}
