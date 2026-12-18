// V13/V14 exact inherited Speed12 geometry; no model combination.
#include <cstdint>
#include <cstring>
#include <cstddef>
extern "C" void tl_v13_transform(const float* x,int s,float* z) noexcept {
    std::memcpy(z,x,52*4);
    if(!s)return;
    for(int h=0;h<4;h++){int j=h*8;z[j]=x[j+1];z[j+1]=x[j];z[j+2]=-x[j+3];z[j+3]=-x[j+2];z[j+6]=x[j+7];z[j+7]=x[j+6];}
    for(int h=0;h<3;h++){int j=32+h*4;z[j]=-x[j+1];z[j+1]=-x[j];}
    z[46]=x[47];z[47]=x[46];z[48]=x[49];z[49]=x[48];
}
template<size_t N> static void select(float*& o,const float* x,const int (&j)[N]) {for(int k:j)*o++=x[k];}
template<size_t N> static void squared(float*& o,const float* x,const int (&j)[N]) {for(int k:j)*o++=x[k]*x[k];}
template<size_t N> static void multiply(float*& o,const float* a,const int (&j)[N],const float* b,const int (&k)[N],float sign=1) {for(size_t i=0;i<N;i++)*o++=a[j[i]]*(sign*b[k[i]]);}
static void copy(float*& o,const float* p,int n){std::memcpy(o,p,n*4);o+=n;}
static int pack13(const float* z,int f,int s,float* o) noexcept {
    float* p=o;*p++=1;copy(p,z,52);
    const int q[]={0,1,8,9,16,17,24,25,32,33,36,37,44,45,46,47,48,49};
    squared(p,z,q);
    for(int k=0;k<4;k++)*p++=float(k==f);
    for(int h=0;h<4;h++)*p++=z[8*h]*z[8*h+2+s];
    *p++=z[48]*z[0];*p++=z[49]*z[8];*p++=z[44]*z[45];*p++=z[32]*z[36];*p++=z[33]*z[37];*p++=z[46]*z[48];*p++=z[47]*z[49];
    return p-o==86;
}
extern "C" int tl_v14_pack(const float* a,int mask,int s,float* o) noexcept {
    float* p=o;const float* u=a+s*24;const float* z=a+48;
    const int rec[]={2,10,18},conf[]={3,11,19},dep[]={1,9,17},age[]={5,13,21},pos[]={0,8,16},flow0[]={0,4,8},flow1[]={1,5,9};
    *p++=1;copy(p,u,24);copy(p,a+(1-s)*24,24);copy(p,z,24);
    for(int k=0;k<6;k++)*p++=float((uint32_t(mask)>>(6*s+k))&1);
    squared(p,u,rec);squared(p,u,conf);multiply(p,u,rec,u,conf);multiply(p,u,dep,u,rec);multiply(p,u,rec,u,age);
    if(s)multiply(p,u,conf,z,flow1,-1);else multiply(p,u,conf,z,flow0);
    *p++=u[2]*u[10];*p++=u[10]*u[18];*p++=u[3]*u[19];multiply(p,u,pos,u,dep);
    return p-o==103;
}

extern "C" int tl_v13_prepare(const float* x,int mask,float* transforms,int64_t* forms) noexcept {
    for(int side=0;side<2;++side){
        const unsigned m=(uint32_t(mask)>>(3*side))&7u;
        forms[side]=m&1?0:m&2?1:m&4?2:3;
        tl_v13_transform(x,side,transforms+52*side);
    }
    return 1;
}
extern "C" int tl_v13_pair(const float* z,const int64_t* forms,float* out) noexcept {
    for(int s=0;s<2;++s)if(!pack13(z+52*s,int(forms[s]),s,out+86*s))return 0;
    return 1;
}
extern "C" int tl_v14_pair(const float* a,int mask,float* out) noexcept {
    for(int s=0;s<2;++s)if(!tl_v14_pack(a,mask,s,out+103*s))return 0;
    return 1;
}
