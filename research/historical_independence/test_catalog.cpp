#include "catalog.hpp"
#include <cassert>
int main(){
 bool reject=false;try{strict_source_bundle(0);}catch(const std::logic_error&){reject=true;}assert(reject);
 hgsource::Catalog c{{1000,2},{2000,3}};
 {hgsource::Scope s(c);assert(strict_source_bundle(1000)==1);assert(strict_source_bundle(1999)==1);assert(strict_source_bundle(2000)==2);
 assert(strict_source_bundle(2000+365LL*86400000)==2);
 reject=false;try{strict_source_bundle(999);}catch(const std::runtime_error&){reject=true;}assert(reject);}
}
