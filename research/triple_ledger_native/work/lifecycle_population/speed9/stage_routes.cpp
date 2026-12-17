// Source-exact V19 / V20 routing. Original model inference remains in Python.
// One call processes both original schedules with separate state and thresholds.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
using I=int32_t;
static int argmax2(const float* p){return std::isnan(p[0])?0:std::isnan(p[1])?1:p[1]>p[0]?1:0;}
static float max2(const float* p){return (std::isnan(p[0])||std::isnan(p[1]))?std::numeric_limits<float>::quiet_NaN():std::max(p[0],p[1]);}
static I correct(I p,const float* score,const double* t){
    const float d=score[0]-score[1]; return p==1 && d>t[0]?0:p==0 && -d>t[1]?1:p;
}
extern "C" int tl_v19_route(int m,int k,const I* p,const float* sc,const float* ps,const float* gate,
                            const double* main,const double* paired,const double* delay,const I* present,I* o,float* pri){
    if(m<1||m>9||k<0||k>2||p[0]<-1||p[0]>1||p[1]<-1||p[1]>1)return 0;
    std::fill(o,o+48,-1);std::fill(pri,pri+48,1.f);
    for(int mode=0;mode<2;mode++){
        I pa=p[mode],*z=o+mode*24;float* pr=pri+mode*24;
        const double* c=main+mode*16,*pc=paired+mode*10;const float* g=gate+mode*8;
        const I side=m>=2?argmax2(sc):pa;
        if(k==0){
            z[0]=pa;
            for(int j=0;j<4;j++)z[1+j]=m>=2?correct(pa,sc+2*j,c+2*j):pa;
            z[5]=pa>=0?side:-1;
        }
        for(int j=1;j<=2;j++){
            const int i=6+(j-1)*3, d=mode*2+j-1;
            if(m>=3&&!present[d])z[i+1]=-2;
            if(k==j&&pa>=0){
                z[i]=pa;z[i+2]=side;
                if(m<3)z[i+1]=pa;
                else if(present[d])z[i+1]=correct(pa,sc,delay+2*d);
            }
            const bool wait=pa>=0&&m>=3&&(g[4*(j-1)]+.25f*g[4*(j-1)+1])>c[2*(j+3)];
            if(k==0&&!wait)z[11+j]=pa;
            else if(k==j&&wait)z[11+j]=side;
        }
        for(int j=0;j<2;j++){
            if(k==0&&pa>=0){z[14+j]=pa;pr[14+j]=1e6f;}
            else if(k<2&&pa<0&&m>=2&&max2(sc+8)>c[2*(6+j)]){z[14+j]=argmax2(sc+8);pr[14+j]=max2(sc+8);}
        }
        if(pa<0)continue;
        if(k==0)z[16]=pa;
        if(k){
            int j=17+(k-1)*2,s=1-pa;z[j]=m>=2&&ps[s]>pc[2*(k-1)+s]?s:pa;z[j+1]=pa;
        }
        float pg[2]={g[2]+.2f*g[3],g[6]+.2f*g[7]};
        int choice=pg[0]>=pg[1]?1:2;
        for(int j=0;j<3;j++){
            bool w=m>=3&&max2(pg)>pc[2*(2+j)];
            if(k==0&&!w)z[21+j]=pa;
            else if(k==choice&&w)z[21+j]=m>=2?argmax2(ps+2):pa;
        }
    }return 1;
}
extern "C" int tl_v20_route(int m,int k,int64_t d,int64_t origin,int64_t decision,int64_t dt,const I* p,
                            const float* sc,const float* full,const float* gate,const float* ps,const float* ds,
                            const double* main,const double* paired,I* state,I* o,float* pri){
    if(m<1||m>9||k<0||k>2||p[0]<-1||p[0]>1||p[1]<-1||p[1]>1)return 0;
    std::fill(o,o+40,-1);std::fill(pri,pri+40,1.f);
    for(int mode=0;mode<2;mode++){
        I pa=p[mode],*z=o+mode*20;float* pr=pri+mode*20;const double* c=main+mode*12,*pc=paired+mode*8;
        const float* g=gate+2*mode;I side=m>=2?argmax2(sc+4):pa;pr[10]=pr[11]=0;
        if(k==0){
            z[0]=pa;for(int j=0;j<3;j++)z[1+j]=m>=2?correct(pa,sc+2*j,c+2*j):pa;
            z[4]=pa>=0?side:-1;
            if(pa>=0&&g[0]+.25f*g[1]>c[6])state[mode]=1;else z[9]=pa;
            for(int j=0;j<2;j++){
                pr[10+j]=0;
                if(pa>=0){z[10+j]=pa;pr[10+j]=1e6f;}
                else if(m>=2&&max2(full)>c[2*(4+j)]){z[10+j]=argmax2(full);pr[10+j]=max2(full);}
            }
            z[12]=pa;
            if(pa>=0){
                for(int j=0;j<3;j++)z[13+j]=m>=2?correct(pa,ps+2*j,pc+2*j):pa;
                z[16]=m>=2?argmax2(ps+4):pa;
                int s=1-pa;z[17]=m>=2&&ds[2*mode+s]>pc[6+s]?s:pa;
                int flips=(z[3]!=pa)+(z[15]!=pa)+(z[17]!=pa);
                z[18]=flips?s:pa;z[19]=flips>=2?s:pa;
            }
        }else{
            int j=5+(k-1)*2;z[j]=pa;z[j+1]=pa>=0?side:-1;
            if(k==1&&state[mode]==1){
                if(g[0]+.25f*g[1]>c[7]&&decision-dt<1000&&d-origin<12)state[mode]=2;
                else{z[9]=side;state[mode]=3;}
            }
            if(k==2&&state[mode]==2){z[9]=side;state[mode]=3;}
        }
    }return 1;
}
