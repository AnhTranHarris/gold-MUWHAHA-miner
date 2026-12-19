// Shared, causal single-event geometry. No model weights, no decisions,
// no cross-event memory. Four separate original specialist basis vectors.
#include <initializer_list>
#include <cmath>
#include <cstring>
extern "C" int tl_observer_basis(const float* x,float* b0,float* b1,float* d0,float* d1) {
    float sq[40],m2[40],m5[40];
    for (int i=0;i<40;i++) if (!std::isfinite(x[i])) return 0;
    for (int i=1;i<40;i++) { sq[i]=x[i]*x[i]; m2[i]=x[2]*x[i]; m5[i]=x[5]*x[i]; }
    auto b=[&](float* y,int n) {
        std::memcpy(y,x,n*sizeof(float));
        std::memcpy(y+n,sq+1,(n-1)*sizeof(float));
        std::memcpy(y+2*n-1,m2+1,(n-1)*sizeof(float));
        std::memcpy(y+3*n-2,m5+1,(n-1)*sizeof(float));
    };
    b(b0,12); b(b1,40);
    auto d=[&](float* y,int n) {
        std::memcpy(y,x,n*sizeof(float)); int p=n;
        std::memcpy(y+p,sq+1,11*sizeof(float)); p+=11;
        for (int i:{1,5,6,7,8,9,10}) y[p++]=m2[i];
        if(n==40) {
            for(int i=16;i<40;i+=6)y[p++]=x[i]*x[2];
            for(int i=18;i<40;i+=6)y[p++]=x[i]*x[5];
            for(int i=20;i<40;i+=6)y[p++]=x[i]*x[7];
            for(int i=13;i<15;i++)y[p++]=x[i]*x[2];
        }
    };
    d(d0,12); d(d1,40); return 1;
}
