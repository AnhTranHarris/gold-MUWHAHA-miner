// Source-owned scalar layout kernels. Explicit coordinates, not universal head.
#include <cmath>
#include <cstdint>
#include <algorithm>
template<class T>static inline float clean(T x){return std::isfinite(x)?static_cast<float>(x):0.f;}
extern "C" int v5_sequence_pack(const float*x,const float*seq,const int32_t*cols,float*out){
    for(int i=0;i<132;i++)out[i]=clean(x[cols[i]]);
    for(int i=0;i<210;i++)out[132+i]=clean(seq[i]);return 1;
}
extern "C" int v5_basis_pack(const double*r,double*out){
    out[0]=r[5];std::copy_n(r+8,13,out+1);std::copy_n(r,3,out+14);
    out[17]=r[4]-r[3];out[18]=r[7]-r[6];return 1;
}
extern "C" int v5_local_pack(const double*r,const double*seq,const int32_t*cols,double*out){
    v5_basis_pack(r,out);std::copy_n(r+21,8,out+19);
    for(int i=0;i<78;i++)out[27+i]=seq[cols[i]];return 1;
}
extern "C" int v6_feature_pack(const double*r,const float*x,const float*q,const float*d,float*out){
    int k=0;out[k++]=clean(r[5]);for(int i=6;i<21;i++)out[k++]=clean(r[i]);
    for(int i=0;i<5;i++)out[k++]=clean(r[i]);
    for(int i=21;i<29;i++)out[k++]=clean(r[i]);
    constexpr int old[]={0,1,6,8,9,10,11,14},cols[]={0,3,5,6,8,9,11,12,13,18,19,20,24,25};
    for(int a=0;a<12;a++)for(int b:old)out[k++]=clean(x[16*a+b]);
    for(int a=0;a<6;a++)for(int b:cols)out[k++]=clean(q[35*a+b]);
    for(int i=0;i<180;i++)out[k++]=clean(d[i]);
    return k==389;
}
extern "C" int v7_feature_pack(const double*r,const double*v,const float*g,float*out){
    int k=0;for(int i=443;i<455;i++)out[k++]=float(v[i]);
    for(int i=389;i<443;i++)out[k++]=float(v[i]);
    for(int i=0;i<192;i++)out[k++]=g[i];
    for(int i=21;i<29;i++)out[k++]=float(r[i]);
    for(int a:{10,6,14,11})for(int i=1;i<4;i++)out[k++]=float(v[460+4*a+i]);return k==278;
}
extern "C" int v8_feature_pack(const double*v6,const double*v7,const float*g,const int32_t*cols,float*out){
    for(int mode=0;mode<2;mode++){
        float*z=out+mode*187;int k=0;
        for(int i=0;i<72;i++)z[k++]=g[i];
        for(int i=0;i<96;i++)z[k++]=float(v7[66+cols[i]]);
        z[k++]=float(v6[444]);z[k++]=float(v6[445]);
        for(int i=0;i<14;i++)z[k++]=float(v7[278+14*mode+i]);
        for(int i=1;i<4;i++)z[k++]=float(v7[314+4*(12*mode+3)+i]);
        if(k!=187)return 0;
    }return 1;
}
extern "C" int v10_basis_input(const double*x,const float*g,const double*v9,const float*den,float*out){
    // One read of common V9/geometry/density coordinates, 2 separate V8 modes.
    for(int m=0;m<2;m++){
        float*z=out+178*m;int k=0;const double*a=x+211*m;
        for(int i=0;i<187;i+=3)z[k++]=float(a[i]);
        for(int i=168;i<187;i++)z[k++]=float(a[i]);
        for(int i=0;i<60;i++)z[k++]=g[i];
        for(int i=0;i<64;i+=2)z[k++]=float(v9[i]);
        for(int i=0;i<4;i++)z[k++]=den[i];
        if(k!=178)return 0;
    }return 1;
}
extern "C" int v10_basis_pack(const float*q,float*out){
    for(int m=0;m<2;m++){const float*z=q+178*m;float*d=out+393*m;d[0]=1.f;
        for(int i=0;i<178;i++){d[1+i]=z[i];d[179+i]=z[i]*z[i];}
        for(int i=0;i<36;i++)d[357+i]=z[142+i]*z[143];
    }return 1;
}
extern "C" int v11_analog_normalize(float*x){
    constexpr int lo[]={0,6,9,12},hi[]={6,9,12,14};
    for(int i=0;i<4;i++){float q=std::max(x[14+i],1e-12f);
        for(int k=lo[i];k<hi[i];k++)x[k]/=q;
    }return 1;
}
