// Strict finite source-age horizon on the inherited V5 count-decay rules.
// Keeps only compact contributions, not old features, predictions or undo rows.
#include <array>
#include <deque>
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <stdexcept>
#include <cstddef>
#include <cstdio>
namespace {
constexpr int64_t hour=3600000;
template<int G,int K,bool likelihood>struct Book {
    using V=std::array<double,K>;
    struct Cell{V sum{};double mass=0.;uint64_t ordinal=0;size_t live=0;};
    struct Impulse{int64_t t;int group;uint64_t ordinal,global_ordinal;V value;};
    std::array<Cell,G> groups{};Cell global;std::deque<Impulse> due;
    int64_t clock=-1,last_origin=-1;size_t accepted=0,expired=0,stale=0,peak=0,delivered=0;
    // Copy-on-write aggregate cells for ONE preceding received quote only.
    // No raw predictor archive, no historical replay, no mutation on preview.
    std::array<Cell,G> earlier{};std::array<uint64_t,G> stamp{};
    Cell earlier_global{};uint64_t generation=0,global_stamp=0;
    int64_t event=-1,prev_time=-1,event_time=-1;bool capturing=false;
    size_t prev_queries=0,saved_cells=0;
    void save(int g){if(capturing&&stamp[g]!=generation){earlier[g]=groups[g];stamp[g]=generation;++saved_cells;}}
    void save_global(){if(capturing&&global_stamp!=generation){earlier_global=global;global_stamp=generation;++saved_cells;}}
    int begin(int64_t d,int64_t now,int64_t prev){
        if(d==event-1&&now==prev_time){++prev_queries;return 2;}
        if(d==event){if(now!=event_time)throw std::logic_error("V5 repeated event timestamp");return 3;}
        if(d<event||prev>now||prev<clock)throw std::logic_error("V5 prior quote frontier");
        capturing=false;advance(prev);event=d;prev_time=prev;event_time=now;return 1;
    }
    void seal(int64_t d,int64_t now){
        if(d!=event||now!=event_time||capturing)throw std::logic_error("V5 event seal");
        ++generation;capturing=true;advance(now);
    }
    static constexpr double rate=likelihood?.99:.985;
    static void remove(Cell& c,uint64_t seq,const V& v,double decay){
        if(!c.live)throw std::logic_error("expiry count");
        if(--c.live==0){c.sum={};c.mass=0.;return;}
        double a=std::pow(decay,double(c.ordinal-seq));c.mass-=a;
        for(int i=0;i<K;i++)c.sum[i]-=a*v[i];
    }
    void advance(int64_t now){
        if(now<clock||now<0)throw std::logic_error("reversed V5 frontier");
        clock=now;
        while(!due.empty()&&now-due.front().t>=hour){
            auto&e=due.front();save(e.group);remove(groups[e.group],e.ordinal,e.value,rate);
            if constexpr(likelihood){save_global();remove(global,e.global_ordinal,e.value,.999);}
            due.pop_front();++expired;
        }
    }
    void add(int64_t now,int64_t origin,int g,const double*p,const double*y,bool ok){
        advance(now);
        if(origin<0||origin>now||origin<last_origin||g<0||g>=G||!p||!y)throw std::logic_error("V5 teacher order");
        last_origin=origin;++delivered;
        if(!ok)return;
        if(now-origin>=hour){++stale;return;}
        V value{};for(int h=0;h<K;h++){
            value[h]=likelihood?-std::log(std::max(1e-5,y[0]?p[h]:1-p[h])):y[h]-p[h];
            if(!std::isfinite(value[h]))throw std::logic_error("nonfinite teacher");
        }
        save(g);auto&c=groups[g];++c.ordinal;++c.live;c.mass=rate*c.mass+1.;
        for(int h=0;h<K;h++){
            // Local inherited rounding: .985*res + truth - pred (not + residual).
            if constexpr(likelihood)c.sum[h]=rate*c.sum[h]+value[h];
            else c.sum[h]=rate*c.sum[h]+y[h]-p[h];
        }
        if constexpr(likelihood){save_global();++global.ordinal;++global.live;global.mass=.999*global.mass+1.;
            for(int h=0;h<K;h++)global.sum[h]=.999*global.sum[h]+value[h];}
        due.push_back({origin,g,c.ordinal,global.ordinal,value});++accepted;peak=std::max(peak,due.size());
    }
    void evaluate(const Cell&z,const Cell&gg,const double*p,double*out)const{
        if constexpr(likelihood){double w=0.,v=0.;for(int h=0;h<K;h++){
            double err=(z.sum[h]+20*gg.sum[h]/std::max(gg.mass,1.))/(z.mass+20),q=std::exp(-20*err);w+=q;v+=q*p[h];}
            out[0]=v/std::max(w,1e-30);
        }else for(int h=0;h<K;h++)out[h]=p[h]+z.sum[h]/(z.mass+30);
    }
    void read(int64_t now,int g,const double*p,double*out){
        advance(now);if(g<0||g>=G||!p||!out)throw std::logic_error("V5 cell");
        evaluate(groups[g],global,p,out);
    }
    void preview(int64_t d,int64_t now,int g,const double*p,double*out)const{
        if(d!=event-1||now!=prev_time||!capturing||g<0||g>=G||!p||!out)throw std::logic_error("V5 preview identity");
        const auto&z=stamp[g]==generation?earlier[g]:groups[g];
        const auto&gg=global_stamp==generation?earlier_global:global;
        evaluate(z,gg,p,out);
    }
    size_t stat(int k)const{
        switch(k){case 0:return due.size();case 1:return peak;case 2:return expired;case 3:return stale;case 4:return accepted;case 5:return delivered;case 6:return sizeof(Impulse);case 7:return prev_queries;case 8:return saved_cells;default:return 0;}
    }
};
struct Owner{Book<54,19,true> main;Book<32,4,false> local;};
}
extern "C" void* v5_window_new(){try{return new Owner;}catch(...){return nullptr;}}
extern "C" void v5_window_free(void*p){delete static_cast<Owner*>(p);}
extern "C" int v5_window_observe(void*p,int type,int64_t now,int64_t origin,int g,const double*pred,const double*y,int valid){
    try{auto&o=*static_cast<Owner*>(p);if(type==0)o.main.add(now,origin,g,pred,y,valid);else if(type==1)o.local.add(now,origin,g,pred,y,valid);else return 0;return 1;}catch(const std::exception&e){auto&o=*static_cast<Owner*>(p);std::fprintf(stderr,"V5 finite observe: type=%d now=%lld origin=%lld group=%d clock=%lld last_origin=%lld: %s\n",type,(long long)now,(long long)origin,g,(long long)(type?o.local.clock:o.main.clock),(long long)(type?o.local.last_origin:o.main.last_origin),e.what());return 0;}
}
extern "C" int v5_window_read(void*p,int type,int64_t now,int g,const double*pred,double*out){
    try{auto&o=*static_cast<Owner*>(p);if(type==0)o.main.read(now,g,pred,out);else if(type==1)o.local.read(now,g,pred,out);else return 0;return 1;}catch(const std::exception&e){auto&o=*static_cast<Owner*>(p);std::fprintf(stderr,"V5 finite read: type=%d now=%lld group=%d clock=%lld: %s\n",type,(long long)now,g,(long long)(type?o.local.clock:o.main.clock),e.what());return 0;}
}
extern "C" size_t v5_window_stat(void*p,int type,int k){auto&o=*static_cast<Owner*>(p);return type==0?o.main.stat(k):o.local.stat(k);}

extern "C" int v5_window_begin(void*p,int type,int64_t d,int64_t now,int64_t prev){
    try{auto&o=*static_cast<Owner*>(p);return type==0?o.main.begin(d,now,prev):o.local.begin(d,now,prev);}catch(const std::exception&e){std::fprintf(stderr,"V5 begin: d=%lld now=%lld prev=%lld: %s\n",(long long)d,(long long)now,(long long)prev,e.what());return 0;}
}
extern "C" int v5_window_seal(void*p,int type,int64_t d,int64_t now){
    try{auto&o=*static_cast<Owner*>(p);if(type==0)o.main.seal(d,now);else o.local.seal(d,now);return 1;}catch(...){return 0;}
}
extern "C" int v5_window_preview(void*p,int type,int64_t d,int64_t now,int g,const double*pred,double*out){
    try{auto&o=*static_cast<Owner*>(p);if(type==0)o.main.preview(d,now,g,pred,out);else o.local.preview(d,now,g,pred,out);return 1;}catch(...){return 0;}
}
