#pragma once
// Exact event-time expiry of received, decayed sufficient-statistic impulses.
// Only already-consumed evidence can enter the book. No old features or labels.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <stdexcept>
#include <vector>
namespace tlfinite {
constexpr int64_t horizon_ms=3600000;
constexpr double half_life_ms=1800000.0;
inline double weight(int64_t elapsed) noexcept {
    return elapsed==0 ? 1.0 : std::exp2(-double(elapsed)/half_life_ms);
}
template<size_t C, size_t N> class Book {
public:
    using Vec=std::array<double,N>;
private:
    struct Cell { Vec sum{}; int64_t last=-1; size_t live=0; };
    struct Impulse { int64_t expires; Vec at_expiry; uint16_t cell; };
    struct Later { bool operator()(const Impulse&a,const Impulse&b)const noexcept{return a.expires>b.expires;} };
    std::array<Cell,C> cells{};
    std::vector<Impulse> heap;
    int64_t clock=-1,latest_expiry=-1;
    size_t peak=0,expired=0,accepted=0,stale=0;
    Cell& touch(size_t k,int64_t now){
        if(k>=C)throw std::logic_error("adaptive cell identity");
        auto&c=cells[k];
        if(c.live && c.last!=now){
            const double a=weight(now-c.last);
            for(auto &v:c.sum)v*=a;
        }
        c.last=now;return c;
    }
public:
    void advance(int64_t now){
        if(now<0||now<clock)throw std::logic_error("adaptive frontier reversal");
        if(now==clock)return;
        clock=now;
        if(heap.empty())return;
        // Long gaps retire every impulse in one operation, exactly zeroing all cells.
        if(now>=latest_expiry){
            expired+=heap.size();heap.clear();
            for(auto&c:cells){c.sum={};c.live=0;c.last=now;}
            latest_expiry=-1;return;
        }
        while(!heap.empty()&&heap.front().expires<=now){
            std::pop_heap(heap.begin(),heap.end(),Later{});
            const auto e=heap.back();heap.pop_back();
            auto&c=touch(e.cell,now);
            if(!c.live)throw std::logic_error("adaptive expiry accounting");
            if(--c.live==0)c.sum={};
            else{
                double a=weight(now-e.expires);
                for(size_t i=0;i<N;++i)c.sum[i]-=e.at_expiry[i]*a;
            }
            ++expired;
        }
    }
    bool add(size_t k,int64_t now,int64_t origin,const Vec&v){
        advance(now);
        if(origin<0||origin>now||k>=C)throw std::logic_error("adaptive source identity");
        if(now-origin>=horizon_ms){++stale;return false;}
        for(double z:v)if(!std::isfinite(z))throw std::logic_error("nonfinite adaptive evidence");
        auto&c=touch(k,now);
        Impulse e{origin+horizon_ms,{},static_cast<uint16_t>(k)};
        const double a=weight(e.expires-now);
        for(size_t i=0;i<N;++i){c.sum[i]+=v[i];e.at_expiry[i]=v[i]*a;}
        ++c.live;heap.push_back(e);
        std::push_heap(heap.begin(),heap.end(),Later{});
        latest_expiry=std::max(latest_expiry,e.expires);
        peak=std::max(peak,heap.size());++accepted;return true;
    }
    const Vec& read(size_t k,int64_t now){advance(now);return touch(k,now).sum;}
    size_t stat(int k) const noexcept {
        switch(k){case 0:return heap.size();case 1:return peak;case 2:return expired;case 3:return stale;
            case 4:return accepted;case 5:return heap.capacity()*sizeof(Impulse);case 6:return sizeof(Impulse);
            default:return 0;}
    }
};
}
