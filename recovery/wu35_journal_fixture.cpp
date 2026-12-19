// Protected synthetic transport-only fixture; no trading or model change.
#include <array>
#include <algorithm>
#include <vector>
#include <string>
#include <stdexcept>
#include <cstring>
#include <cstdint>
#include <climits>
#include <cassert>
#include <iostream>
#include "../work/lifecycle_population/warm_lifecycle/h06_journal_spool.hpp"
struct Row{int32_t id,mark,state;};
int main(){
 using wu35j::Journal;using wu35j::BLOCK;
 Journal<Row> a("fixture_a"),b("fixture_b");std::vector<Row> reference;
 size_t peak=0;
 for(int i=0;i<200000;i++){
  Row r{i,i*3,-i};a.push_back(r);reference.push_back(r);
  if(i>40){size_t j=i-40;assert(j>=a.sealed());a[j].mark-=17;reference[j].mark-=17;}
  a.seal(i>40?i-40:0);peak=std::max(peak,a.resident());
  if(i==99999){auto state=a.state();b.restore(std::move(state));}
  if(i>=100000){
   b.push_back(r);
   size_t j=i-40;b[j].mark-=17;b.seal(j);
  }
 }
 a.sync();b.sync();
 auto x=a.state(),y=b.state();
 assert(x.sealed==y.sealed&&x.digest==y.digest&&x.tail.size()==y.tail.size());
 assert(!memcmp(x.tail.data(),y.tail.data(),x.tail.size()*sizeof(Row)));
 assert(peak<=BLOCK+41);
 std::array<Row,1024> out;
 for(size_t i=0;i<reference.size();i+=out.size()){
  size_t n=std::min(out.size(),reference.size()-i);a.read(i,n,out.data());assert(!memcmp(out.data(),reference.data()+i,n*sizeof(Row)));
 }
 bool denied=false;try{a[0].mark=0;}catch(const std::runtime_error&){denied=true;}assert(denied);
 denied=false;try{b.read(0,1,out.data());}catch(const std::runtime_error&){denied=true;}assert(denied);
 denied=false;try{a.seal(a.size()+1);}catch(const std::runtime_error&){denied=true;}assert(denied);
 denied=false;try{Journal<Row> bad(a);}catch(const std::runtime_error&){denied=true;}assert(denied);
 // Fresh journal copy must remain supported for the inherited empty-only engine clone.
 Journal<Row> empty("empty"),empty_copy(empty);assert(!empty_copy.size());
 std::cout<<"{\"rows\":"<<reference.size()<<",\"peak_resident_rows\":"<<peak<<",\"sealed\":"<<x.sealed<<",\"exact_full_reporting\":true,\"exact_metadata_only_continuation\":true,\"invalid_operations_rejected\":4}\n";
}
