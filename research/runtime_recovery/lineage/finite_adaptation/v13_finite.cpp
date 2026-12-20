// Independent V13 policies: fixed policies require only pending identities;
// adaptive policies consume compact, expiring directional sufficient statistics.
#include "finite_book.hpp"
#include <deque>
#include <memory>
#include <unordered_map>
#include <unordered_set>
struct Row {int64_t dt,t;int f,mask,valid=0;int y[2]{};float win[2]{},cash[2]{};int selected=-1;bool due=false,taught=false;};
using Bank=tlfinite::Book<24,5>;
struct Adaptive {
    Bank bank;
    std::unordered_map<int,Row> rows;
    std::deque<int> pending,late_ready;
    size_t late_received=0;
    Adaptive(){rows.reserve(128);}
    static size_t cell(const Row&r,int s){
        int z=(r.mask>>(3*s))&7;
        int form=(z&1)?0:(z&2)?1:(z&4)?2:3;
        return 12*s+form+4*((r.dt/21600000)%3);
    }
    void consume(const Row&r,int64_t now){
        int s=r.selected;
        if(s<0||!r.valid)return;
        int winner=r.y[1]>r.y[0];
        bool duel=r.y[winner]>0&&r.y[0]!=r.y[1];
        for(int side=0;side<2;++side){
            if(side!=s&&!duel)continue;
            Bank::Vec v{};
            if(side==s){v[0]=1.;v[1]=(r.y[s]>0)-r.win[s];v[2]=std::asinh(r.y[s]/100.)-r.cash[s];}
            if(duel){v[3]=1.;v[4]=(winner==side)-.5;}
            bank.add(cell(r,side),now,r.t,v);
        }
    }
};
struct Stream13 {
    std::array<int64_t,3> slot{-1,-1,-1};
    std::unique_ptr<Adaptive> a;
    std::unordered_set<int> fixed_pending;
    bool shared_identity=false;
    size_t peak=0,retired=0;
    int previous=-1,lastfill=-1;
    int64_t frontier=-1,last_t=-1;
    explicit Stream13(bool adapt,bool shared=false):a(adapt?std::make_unique<Adaptive>():nullptr),shared_identity(shared){if(!a&&!shared_identity)fixed_pending.reserve(128);}
    size_t pending()const{return a?a->rows.size():fixed_pending.size();}
    void erase(int id){a->rows.erase(id);++retired;}
    int step(int64_t dt,int64_t t,int f,int parent,int mask,const float*score,const float*win,const float*cash,const double*th,int allowed){
        if(dt<0||dt<frontier||t<dt||t<last_t||f<=previous||parent< -1||parent>1)throw std::logic_error("V13 route order");
        frontier=dt;last_t=t;
        if(a){
            a->bank.advance(dt);
            // A late observation can alter only a later decision, not a prior route.
            while(!a->late_ready.empty()){
                int id=a->late_ready.front();a->late_ready.pop_front();a->consume(a->rows.at(id),dt);erase(id);
            }
            while(!a->pending.empty()&&a->rows.at(a->pending.front()).t+32000<=dt){
                int id=a->pending.front();a->pending.pop_front();auto&r=a->rows.at(id);r.due=true;
                if(r.taught){a->consume(r,dt);erase(id);}
            }
        }
        Row r{};r.dt=dt;r.t=t;r.f=f;r.mask=mask;int s=parent;
        if(s<0){
            double best=-1e30;
            for(int k=0;k<2;k++){
                if(!(allowed&(1<<k))||!((mask>>(3*k))&7))continue;
                double u=score[k];
                if(a){const auto&v=a->bank.read(Adaptive::cell(r,k),dt);u+=.15*v[1]/(v[0]+30)+.05*v[2]/(v[0]+30)+.07*v[4]/(v[3]+30);}
                double z=u-th[k];if(z>=0&&z>best){s=k;best=z;}
            }
        }
        if(s>=0&&f!=lastfill){
            int k=0;while(k<3&&slot[k]>=dt)++k;
            if(k<3){if(t-dt>2000)slot[k]=dt+2000;else{r.selected=s;lastfill=f;slot[k]=t+30000;}}
        }
        previous=f;
        if(a){
            std::copy_n(win,2,r.win);std::copy_n(cash,2,r.cash);
            a->rows.emplace(f,r);a->pending.push_back(f);
        }else if(!shared_identity)fixed_pending.insert(f);
        peak=std::max(peak,pending());return r.selected;
    }
    void mature(int f,int valid,int y0,int y1){
        if(!a){if(fixed_pending.erase(f)!=1)throw std::logic_error("V13 fixed teacher identity");++retired;return;}
        auto it=a->rows.find(f);
        if(it==a->rows.end()||it->second.taught)throw std::logic_error("V13 teacher identity");
        auto&r=it->second;r.valid=valid;r.y[0]=y0;r.y[1]=y1;r.taught=true;
        if(r.due){
            if(r.selected>=0&&valid){a->late_ready.push_back(f);++a->late_received;}
            else erase(f);
        }
    }
};
extern "C" void* v13_router_new(int a){try{return new Stream13(a!=0);}catch(...){return nullptr;}}
extern "C" void v13_router_free(void*p){delete static_cast<Stream13*>(p);}
extern "C" int v13_router_step(void*p,int64_t d,int64_t t,int f,int par,int mask,const float*sc,const float*w,const float*c,const double*th,int allow){
    try{return static_cast<Stream13*>(p)->step(d,t,f,par,mask,sc,w,c,th,allow);}catch(...){return -3;}
}
extern "C" int v13_router_mature(void*p,int f,int valid,int y0,int y1){
    try{static_cast<Stream13*>(p)->mature(f,valid,y0,y1);return 1;}catch(...){return 0;}
}
extern "C" size_t v13_router_stat(void*p,int k){
    const auto&s=*static_cast<Stream13*>(p);
    switch(k){case 0:return s.pending();case 1:return s.peak;case 2:return s.retired;
        case 10:return s.a?s.a->late_received:0;default:return s.a?s.a->bank.stat(k-3):0;}
}
extern "C" int v13_router_read(void*p,int64_t now,int k,double*out){
    try{
        auto&s=*static_cast<Stream13*>(p);
        if(!s.a||k<0||k>=24||!out)return 0;
        const auto&v=s.a->bank.read(k,now);std::copy(v.begin(),v.end(),out);return 1;
    }catch(...){return 0;}
}

// One event owner validates common teacher identity. Fixed schedules have their
// own scores, thresholds and reservation slots, but no duplicate teacher stores.
struct Batch13 {
    std::array<std::unique_ptr<Stream13>,22> routes;
    std::unordered_set<int> pending;
    size_t peak=0,retired=0;
    int last=-1;
    Batch13(){pending.reserve(128);for(int i=0;i<22;++i)routes[i]=std::make_unique<Stream13>(i%11==5,true);}
    size_t reside()const{return pending.size()+routes[5]->pending()+routes[16]->pending();}
    int step(int64_t dt,int64_t t,int f,int pop,int mask,const float*x,const int32_t*p,const double*th,const double*ft,int32_t*out){
        if(f<=last||!x||!p||!th||!ft||!out)throw std::logic_error("V13 batch source identity");
        constexpr int cols[]={0,0,1,2,3,2,2,2},allowed[]={1,2,3,3,3,3,3,3};
        int form[2];for(int s=0;s<2;++s){int z=(mask>>(3*s))&7;form[s]=(z&1)?0:(z&2)?1:(z&4)?2:3;}
        int ma=pop==2?mask:0;
        for(int m=0;m<2;++m){
            const float*z=x+224+20*m;
            float w[2]={z[4],z[12]},c[2]={z[5],z[13]};
            for(int k=0;k<8;++k){
                float sc[2]={z[cols[k]],z[8+cols[k]]};
                int i=11*m+k;out[i]=routes[i]->step(dt,t,f,p[m],ma,sc,w,c,th+16*m+2*k,allowed[k]);
            }
            for(int k=0;k<3;++k){
                float sc[2]={z[16+(k!=0)],z[18+(k!=0)]};double zeros[2]={0,0};
                for(int s=0;s<2;++s){
                    if(form[s]<3)sc[s]=static_cast<float>(double(sc[s])-ft[18*m+6*k+3*s+form[s]]);
                    if(std::isnan(sc[s]))sc[s]=0;
                    else if(std::isinf(sc[s]))sc[s]=sc[s]>0?1e10f:-1e10f;
                }
                int i=11*m+8+k;out[i]=routes[i]->step(dt,t,f,p[m],ma,sc,sc,sc,zeros,3);
            }
        }
        last=f;pending.insert(f);peak=std::max(peak,reside());return 1;
    }
    int mature(int f,int valid,int y0,int y1){
        if(!pending.count(f))throw std::logic_error("V13 batch teacher duplicate");
        routes[5]->mature(f,valid,y0,y1);routes[16]->mature(f,valid,y0,y1);
        pending.erase(f);++retired;return 1;
    }
    size_t stat(int k)const{
        switch(k){
            case 0:return reside();case 1:return peak;case 2:return retired+routes[5]->retired+routes[16]->retired;
            case 9:return routes[5]->a->bank.stat(6);
            case 10:return routes[5]->a->late_received+routes[16]->a->late_received;
            case 11:return pending.size();
            case 12:return retired;
            case 13:return (size_t(last>=0)?retired+pending.size():0)*19; // avoided identity inserts vs 20 fixed copies
            default:return routes[5]->a->bank.stat(k-3)+routes[16]->a->bank.stat(k-3);
        }
    }
};
extern "C" void* v13_finite_batch_new(){try{return new Batch13;}catch(...){return nullptr;}}
extern "C" void v13_finite_batch_free(void*p){delete static_cast<Batch13*>(p);}
extern "C" int v13_finite_batch_step(void*p,int64_t d,int64_t t,int f,int pop,int mask,const float*x,const int32_t*parent,const double*th,const double*ft,int32_t*out){
    try{return static_cast<Batch13*>(p)->step(d,t,f,pop,mask,x,parent,th,ft,out);}catch(...){return 0;}
}
extern "C" int v13_finite_batch_mature(void*p,int f,int valid,int y0,int y1){try{return static_cast<Batch13*>(p)->mature(f,valid,y0,y1);}catch(...){return 0;}}
extern "C" size_t v13_finite_batch_stat(void*p,int k){return p?static_cast<Batch13*>(p)->stat(k):0;}
