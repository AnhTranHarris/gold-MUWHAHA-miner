#pragma once
#include "source_month.hpp"
// A deployment can use one frozen authenticated source bundle indefinitely.
// Historic walk-forward research must select the last causally eligible bundle;
// this disallows silently substituting calendar month for an absent catalog.
inline int strict_source_bundle(int64_t t){
 if(!hgsource::active)throw std::logic_error("explicit causal source catalog required");
 int id=hgsource::select(*hgsource::active,t);
 if(id<1||id>9)throw std::logic_error("invalid approved source bundle");
 return id-1;
}
