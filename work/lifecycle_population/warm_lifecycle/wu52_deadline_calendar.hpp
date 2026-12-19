#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <functional>
#include <limits>
#include <queue>
#include <stdexcept>
#include <utility>
#include <vector>

// Derived, non-authoritative scheduling state. Original pending sets and records
// remain the recovery authority. Each received frontier dispatches the same
// chronological set of matured records (ordered by original decision identity).
namespace tlcalendar {
inline constexpr int64_t never = std::numeric_limits<int64_t>::max();
struct Counters { uint64_t original_visits=0, due_visits=0, pushes=0, rebuilds=0, frontiers=0, verified=0; };
inline std::array<Counters,22> stats{};
template<int Stage> class Calendar {
    using Item=std::pair<int64_t,int>;
    std::priority_queue<Item,std::vector<Item>,std::greater<Item>> heap;
    bool valid=false;
    std::vector<int> due;
public:
    int month=-1;
    void invalidate(){heap={}; due.clear(); valid=false; month=-1;}
    void add(int id,int64_t t){
        if(valid && t!=never){heap.emplace(t,id); ++stats[Stage].pushes;}
    }
    template<class Pending,class Deadline>
    const std::vector<int>& collect(const Pending& pending,Deadline deadline,int64_t now,int passes=1){
        auto& c=stats[Stage];
        if(!valid){
            heap={};valid=true;
            for(int id:pending)add(id,deadline(id));
            ++c.rebuilds;
        }
        due.clear();
        while(!heap.empty()&&heap.top().first<=now){auto id=heap.top().second;heap.pop();due.push_back(id);}
        std::sort(due.begin(),due.end());
        if(std::adjacent_find(due.begin(),due.end())!=due.end())throw std::logic_error("duplicate calendar event");
        c.original_visits+=uint64_t(pending.size())*passes;
        c.due_visits+=uint64_t(due.size())*passes;
        ++c.frontiers;
        static const bool verify=[](){auto*p=std::getenv("TL_WU52_VERIFY");return p&&p[0]=='1';}();
        if(verify){
            std::vector<int> reference;
            for(int id:pending)if(deadline(id)<=now)reference.push_back(id);
            if(reference!=due)throw std::logic_error("calendar selected event disparity");
            ++c.verified;
        }
        return due;
    }
};
}
