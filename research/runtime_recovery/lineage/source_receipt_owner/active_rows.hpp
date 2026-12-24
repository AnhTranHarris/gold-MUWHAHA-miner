#pragma once
#include <map>
#include <cstddef>
#include <algorithm>
#include <stdexcept>
// Source advisers and route projections consume only matched, still-resident
// ledger identities. Keep the current offer until the next offer, then fully
// retire it if it has not become an authoritative fill. Absolute IDs unchanged.
template<class T> struct ActiveSourceRows {
 std::map<size_t,T> live;size_t last=size_t(-1),peak=0;
 template<class Ledger> T& create(size_t k,const Ledger&b){
  if(last!=size_t(-1)&&k<=last)throw std::logic_error("source offer reversal");
  if(b.resident()==0)live.clear();
  else{
   size_t first=b.actual[b.first_index()].id/2;
   live.erase(live.begin(),live.lower_bound(first));
   if(last!=size_t(-1)&&b.by_id[2*last]<0&&b.by_id[2*last+1]<0)live.erase(last);
  }
  auto it=live.try_emplace(k);if(!it.second)throw std::logic_error("duplicate active source identity");
  last=k;peak=std::max(peak,live.size());return it.first->second;
 }
 const T* get(size_t k)const{auto i=live.find(k);return i==live.end()?nullptr:&i->second;}
 T& at(size_t k){return live.at(k);}
 const T& at(size_t k)const{return live.at(k);}
};
