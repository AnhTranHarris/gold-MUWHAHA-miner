#include "wu52_deadline_calendar.hpp"
#include <map>
#include <set>
#include <random>
#include <iostream>
#include <cassert>
struct R { int phase=0; int64_t a,b; };
int main(){
 std::mt19937 gen(52);
 tlcalendar::Calendar<15> cal;
 std::set<int> left,right;
 std::map<int,R> a,b;
 int64_t t=0;
 uint64_t transitions=0;
 for(int j=0;j<120000;j++){
  t+=int(gen()%90);
  if(j%9000==0){t+=1000000;left.clear();right.clear();a.clear();b.clear();cal.invalidate();}
  if(j%993==0)cal.invalidate(); // restart with only authoritative state
  if(j%7==0){int64_t first=t+32000, second=t+int(gen()%110000)+32000;
   R r{0,first,second};a[j]=b[j]=r;left.insert(j);right.insert(j);cal.add(j,first);
  }
  if(j%997==0)t+=50000; // gaps spanning both independent phases
  auto due=[&](int d){auto&r=b.at(d);return r.phase==0?r.a:r.b;};
  const auto& selected=cal.collect(right,due,t,2);
  std::vector<std::pair<int,int>> old_events,new_events;
  for(int d:left)if(!a[d].phase && a[d].a<=t){a[d].phase=1;old_events.emplace_back(0,d);}
  for(auto it=left.begin();it!=left.end();){int d=*it;if(a[d].phase && a[d].b<=t){old_events.emplace_back(1,d);a[d].phase=2;it=left.erase(it);}else ++it;}
  for(int d:selected)if(!b[d].phase && b[d].a<=t){b[d].phase=1;new_events.emplace_back(0,d);}
  for(int d:selected){if(b[d].phase && b[d].b<=t){new_events.emplace_back(1,d);b[d].phase=2;right.erase(d);}else cal.add(d,due(d));}
  assert(left==right && old_events==new_events);
  transitions+=old_events.size();
 }
 const auto& s=tlcalendar::stats[15];std::cout<<"{\"quotes\":120000,\"exact_transitions\":"<<transitions<<",\"old_visits\":"<<s.original_visits<<",\"scheduled_visits\":"<<s.due_visits<<",\"rebuilds\":"<<s.rebuilds<<",\"verified_frontiers\":"<<s.verified<<"}\n";
}
