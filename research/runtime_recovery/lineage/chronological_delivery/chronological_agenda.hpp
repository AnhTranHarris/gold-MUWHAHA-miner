#pragma once
#include <set>
#include <map>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <stdexcept>
namespace tl_chrono {
// One cancellable deadline per row, plus genuinely quote-sensitive movement,
// next-received-quote fills and gap-sensitive pre-trigger clocks.
class Agenda {
 using Deadline=std::pair<int64_t,size_t>;
 std::set<Deadline> deadlines;
 std::map<size_t,int64_t> by_id;
 std::set<size_t> next, movement, gap_sensitive;
 std::vector<size_t> due;
public:
 static constexpr int64_t never=std::numeric_limits<int64_t>::max();
 uint64_t quotes=0, wakes=0, old_visits=0, peak=0, gap_wakes=0;
 size_t size()const{return by_id.size();}
 void erase(size_t id){
  auto it=by_id.find(id);
  if(it!=by_id.end()){if(it->second!=never)deadlines.erase({it->second,id});by_id.erase(it);}
  next.erase(id);movement.erase(id);gap_sensitive.erase(id);
 }
 void clear(){deadlines.clear();by_id.clear();next.clear();movement.clear();gap_sensitive.clear();}
 void schedule(size_t id,int64_t time,bool n=false,bool m=false,bool g=false){
  erase(id);if(time==never&&!n&&!m&&!g)return;
  by_id.emplace(id,time);if(time!=never)deadlines.emplace(time,id);
  if(n)next.insert(id);if(m)movement.insert(id);if(g)gap_sensitive.insert(id);
  peak=std::max<uint64_t>(peak,size());
 }
 void expect(size_t id){schedule(id,never,true);}
 const std::vector<size_t>& ready(int64_t t,bool gap=false){
  ++quotes;old_visits+=size();due.clear();
  due.insert(due.end(),next.begin(),next.end());next.clear();
  due.insert(due.end(),movement.begin(),movement.end());
  if(gap){gap_wakes+=gap_sensitive.size();due.insert(due.end(),gap_sensitive.begin(),gap_sensitive.end());}
  for(auto it=deadlines.begin();it!=deadlines.end()&&it->first<=t;){
   due.push_back(it->second);it=deadlines.erase(it);
  }
  if(due.size()>1){std::sort(due.begin(),due.end());due.erase(std::unique(due.begin(),due.end()),due.end());}
  wakes+=due.size();return due;
 }
 template<class Needs>void verify(Needs needs)const{
  for(auto const&kv:by_id)if(needs(kv.first)&&!std::binary_search(due.begin(),due.end(),kv.first))
   throw std::logic_error("chronological delivery skipped authorized evidence");
 }
 void report(const char* name)const{std::fprintf(stderr,"CHRONO_AGENDA %s quotes=%llu legacy_visits=%llu wakes=%llu avoided=%llu gap_wakes=%llu peak=%llu pending=%zu\n",name,(unsigned long long)quotes,(unsigned long long)old_visits,(unsigned long long)wakes,(unsigned long long)(old_visits>=wakes?old_visits-wakes:0),(unsigned long long)gap_wakes,(unsigned long long)peak,size());}
};
}
