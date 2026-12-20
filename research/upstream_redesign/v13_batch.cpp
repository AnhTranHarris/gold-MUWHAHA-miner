// Exact transport fusion: retain all 22 original router objects and state.
#include <cstdint>
#include <cmath>
using Step=int(*)(void*,int64_t,int64_t,int,int,int,const float*,const float*,const float*,const double*,int);
using Mature=int(*)(void*,int,int,int,int);
extern "C" int v13_batch_step(Step step,void** handles,int64_t dt,int64_t t,int f,int pop,int mask,
    const float*x,const int32_t*p,const double*th,const double*ft,int32_t*out){
    if(!step||!handles)return 0;
    constexpr int cols[]={0,0,1,2,3,2,2,2}, allowed[]={1,2,3,3,3,3,3,3};
    int form[2];
    for(int s=0;s<2;s++){int z=(mask>>(3*s))&7;form[s]=(z&1)?0:(z&2)?1:(z&4)?2:3;}
    int ma=pop==2?mask:0;
    for(int m=0;m<2;m++){
        const float*z=x+224+20*m;
        float w[2]={z[4],z[12]},c[2]={z[5],z[13]};
        for(int k=0;k<8;k++){
            float sc[2]={z[cols[k]],z[8+cols[k]]};
            int i=11*m+k;out[i]=step(handles[i],dt,t,f,p[m],ma,sc,w,c,th+16*m+2*k,allowed[k]);
            if(out[i]<-1)return 0;
        }
        for(int k=0;k<3;k++){
            float sc[2]={z[16+(k!=0)],z[18+(k!=0)]};double zeros[2]={0,0};
            for(int s=0;s<2;s++){
                if(form[s]<3)sc[s]=static_cast<float>(double(sc[s])-ft[18*m+6*k+3*s+form[s]]);
                if(std::isnan(sc[s]))sc[s]=0;
                else if(std::isinf(sc[s]))sc[s]=sc[s]>0?1e10f:-1e10f;
            }
            int i=11*m+8+k;out[i]=step(handles[i],dt,t,f,p[m],ma,sc,sc,sc,zeros,3);
            if(out[i]<-1)return 0;
        }
    }
    return 1;
}
extern "C" int v13_batch_mature(Mature mature,void** handles,int f,int valid,int y0,int y1){
    if(!mature||!handles)return 0;
    for(int i=0;i<22;i++)if(!mature(handles[i],f,valid,y0,y1))return 0;
    return 1;
}
