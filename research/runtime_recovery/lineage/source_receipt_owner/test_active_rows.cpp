#include "active_rows.hpp"
#include <vector>
#include <deque>
#include <unordered_map>
#include <cassert>
#include <iostream>
#include <cstdint>
struct Evidence{int64_t id;};
struct Ids{std::unordered_map<size_t,int64_t> d;int64_t operator[](size_t k)const{auto it=d.find(k);return it==d.end()?-1:it->second;}};
struct Actual{std::deque<Evidence> v;size_t base=0;const Evidence&operator[](size_t i)const{return v.at(i-base);}};
struct Ledger{Actual actual;Ids by_id;size_t resident()const{return actual.v.size();}size_t first_index()const{return actual.base;}
 void fill(int64_t id){actual.v.push_back({id});by_id.d[id]=actual.base+actual.v.size()-1;}
 void expire(){auto id=actual.v.front().id;by_id.d.erase(id);actual.v.pop_front();++actual.base;}
};
struct Row{uint64_t key=0;double economic=0;};
int main(){ActiveSourceRows<Row> a,b;Ledger l;std::vector<Row> dense(1000000),dense2(1000000);uint64_t checks=0;
 for(size_t k=0;k<dense.size();++k){
  while(l.resident()&&size_t(l.actual.v.front().id/2)+379<k)l.expire();
  // Different invocation schedules model an independently eligible hazard
  // adviser. Do not invent a prior when it was unavailable on the fill offer.
  auto&r=a.create(k,l);r=dense[k]={k+1,double(k%47)-23.};
  if(k%7){auto&q=b.create(k,l);q=dense2[k]={k+1,-double(k%21)};}
  for(auto z:l.actual.v){auto id=size_t(z.id/2);auto*x=a.get(id);assert(x&&x->key==dense[id].key&&x->economic==dense[id].economic);auto*y=b.get(id);assert((y!=nullptr)==bool(dense2[id].key));if(y)assert(y->key==dense2[id].key&&y->economic==dense2[id].economic);checks+=2;}
  if(k%39==0)l.fill(2*k+(k%2));
  assert(a.live.size()<=12&&b.live.size()<=12);
 }
 std::cout<<"offers=1000000 comparisons="<<checks<<" peak_independent="<<a.peak<<","<<b.peak<<" mismatches=0\n";
}
