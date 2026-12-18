#include <cstdint>
#include <cstddef>
static inline int32_t direction(int base,float score,const double *th){
    if(base==1 && double(score)>th[0])return 0;
    if(base==0 && double(-score)>th[1])return 1;
    return base;
}
extern "C" int tl_v18_static_packet(const int32_t*p,const float*sc,const float*qual,
    const float*probe,const float*ps,const float*g,const double*th,const double*pth,
    int32_t*arms,float *comp){
    if(!p||!sc||!qual||!probe||!ps||!g||!th||!pth||!arms||!comp)return 0;
    constexpr int idx[6]={0,0,1,2,3,4};
    // Each constant term is identical in both schedules. Independent
    // thresholds, score operands, composites and output packets remain.
    float q30[2],q20[2],p35[2],p15[2],s10[2];
    for(int s=0;s<2;++s){
        q30[s]=.30f*qual[s];q20[s]=.20f*qual[s];
        p35[s]=.35f*probe[4+s];p15[s]=.15f*probe[4+s];
        s10[s]=.10f*(s?-ps[4]:ps[4]);
    }
    for(int mode=0;mode<2;++mode){
        const int b=p[mode];if(b<-1||b>1)return 0;
        for(int k=0;k<6;++k)arms[11*mode+k]=direction(b,sc[idx[k]],th+12*mode+2*k);
        for(int k=0;k<5;++k)arms[11*mode+6+k]=direction(b,ps[k],pth+10*mode+2*k);
        const float *d=g+1202+76*mode;float *c=comp+42*mode;
        for(int k=0;k<14;++k){
            const int s=k%2;
            const float d65=.65f*d[k];
            c[k]=.70f*d[k]+q30[s];
            c[14+k]=d65+p35[s];
            c[28+k]=((d65+q20[s])+p15[s])+s10[s];
        }
    }
    return 1;
}
