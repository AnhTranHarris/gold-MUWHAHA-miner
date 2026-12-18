#include "record_blocks.hpp"
#include <array>
#include <cassert>
#include <iostream>
struct Packet { size_t id=0;std::array<double,854> predictions{}; };
int main(){
  tlreceived::Blocks<Packet> x;
  auto& a=x.prepare(); a.id=0; a.predictions[100]=123;
  assert(x.size()==0);
  try{x.at(0);assert(false);}catch(const std::out_of_range&){}
  x.commit();const Packet* first=&x.at(0);
  for(size_t k=1;k<10000;k++){auto& r=x.prepare();assert(x.size()==k);r.id=k;r.predictions[k%854]=double(k);x.commit();}
  assert(first==&x.at(0));assert(first->predictions[100]==123);
  for(size_t k=1;k<x.size();k++){assert(x.at(k).id==k);assert(x.at(k).predictions[k%854]==double(k));}
  auto y=x;assert(&y.at(0)!=first && y.size()==x.size());
  auto& r=y.prepare();r.id=10000;y.commit();
  assert(y.at(10000).id==10000 && x.size()==10000);
  y=x;assert(y.size()==10000 && y.at(9999).id==9999);
  std::cout<<"10001 construction, publication, address stability, boundary and copy checks passed\n";
}
