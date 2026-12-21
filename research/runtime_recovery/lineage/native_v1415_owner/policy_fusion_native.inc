// One scalar native state transition per mode; original specialist slot banks
// remain independent. No weights, teacher labels, or new decisions are invented.
#include <cstdint>
#include <cmath>
#include <algorithm>
static int free_slots(const int64_t *slot,int64_t dt,int &first,int &rem){
    first=-1;int n=0;int64_t best=INT64_MAX;
    for(int i=0;i<3;i++)if(slot[i]<dt){if(first<0)first=i;++n;}else best=std::min(best,slot[i]-dt);
    rem=best==INT64_MAX?0:best<5000?1:best<15000?2:3;return n;
}
extern "C" int v14_route(int m,int pop,int mask,int64_t dt,int64_t t,int f,int parent,
    const double *x,const double *th,int64_t *slots,int32_t *last,int32_t *o){
    constexpr int ks[]={0,0,1,2,2,2,3,3},allow[]={1,2,3,3,3,3,3,3},
      comp[]={0,0,0,1,1,1,1,2},wide[]={0,0,0,0,1,1,1,0};
    int e=(pop==3)?int(bool(mask&63))+2*int(bool(mask>>6)):-1;
    double cost=static_cast<float>(x[32]);
    for(int i=0;i<8;i++){
        if(m<=2){o[i]=parent;continue;}
        auto slot=slots+3*i;int first,r,nf=free_slots(slot,dt,first,r);
        int s=parent,elig=e>=0?e:(wide[i]?3:0);
        if(!nf||last[i]==f){o[i]=-1;continue;}
        double penalty=comp[i]?cost*(nf==1?1.:nf==2?.35:0.):0.;
        if(s<0){
            double best=-1e30;
            for(int side=0;side<2;side++)if((allow[i]&(1<<side))&&(elig&(1<<side))){
                double score=double(static_cast<float>(x[5*side+ks[i]]))-penalty-th[2*i+side];
                if(score>=0&&score>best){best=score;s=side;}
            }
        }else if(comp[i]==2&&nf==1&&double(static_cast<float>(x[5*s+ks[i]]))-penalty<th[2*i+s]-.08)s=-1;
        if(s<0){o[i]=-1;continue;}
        if(t-dt>2000){slot[first]=dt+2000;o[i]=-1;continue;}
        slot[first]=t+30000;last[i]=f;o[i]=s;
    }
    return 1;
}
extern "C" int v15_route(int pop,int mask,int old,int64_t dt,int64_t t,int f,int parent,int press,
    const double*x,const double*th,const uint8_t*fb,int64_t*slots,int32_t*last,int32_t*o){
    constexpr int ks[]={0,0,1,2,3,2,2,3},allow[]={1,2,3,3,3,3,3,3},
      comp[]={0,0,0,1,1,2,2,2},kind[]={0,0,1,1,1,2,2,2};
    int e0=int(bool(mask&63))+2*int(bool(mask>>6)),rev=int(bool(old&1))+2*int(bool(old&8));
    int e[]={pop==3?e0:0,pop==3?e0:pop==2?rev:0,pop==3?e0:3};
    float z[113];for(int i=0;i<113;i++)z[i]=static_cast<float>(x[i]);
    for(int i=0;i<12;i++){
        if(fb[i]){o[i]=parent;continue;}
        auto slot=slots+3*i;int first,r,nf=free_slots(slot,dt,first,r);
        int s=parent;auto tr=th+2*i;
        if(!nf||last[i]==f){o[i]=-1;continue;}
        if(i<8){
            double pen=comp[i]?double(z[8+nf-1]):0.;auto sc=z+2*ks[i];int elig=e[kind[i]];
            if(s<0||comp[i]==2){
                int cand=-1;double best=0.;
                for(int side=0;side<2;side++)if((allow[i]&(1<<side))&&(elig&(1<<side))){
                    double val=double(sc[side])-tr[side]-pen;
                    if(val>=best){best=val;cand=side;}
                }
                if(s<0)s=cand;
                else if(comp[i]==2){
                    double val=double(sc[s])-tr[s]-pen+.035;
                    if(val<0)s=cand;else if(cand>=0&&best>val)s=cand;
                }
            }
        }else{
            int k=i==8?0:i==9?1:2;auto sc=z+(k==0?4:k==1?6:39);
            int state=((nf-1)*4+r)*3+press;double pen=double(z[(k==1?77:41)+state]);
            if(s<0){
                double best=0.;
                for(int side=0;side<2;side++)if(e[1]&(1<<side)){
                    double val=double(sc[side])-tr[side]-pen;
                    if(val>=best){best=val;s=side;}
                }
            }
        }
        if(s<0){o[i]=-1;continue;}
        if(t-dt>2000){slot[first]=dt+2000;o[i]=-1;continue;}
        slot[first]=t+30000;last[i]=f;o[i]=s;
    }
    return 1;
}
