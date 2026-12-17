#include <array>
#include <cstdint>
#include <cstring>
#include <cassert>
#include <iostream>
#include "authority_replay.hpp"
int main(){using namespace hgbranch;Evidence e{};e.phase=2;e.base_floor=100;
 assert(hg_branch_configure(2,1,20,1));assert(!grant(0,20,true,false,100,e));assert(!grant(1,19,true,false,100,e));assert(grant(1,20,true,false,100,e));assert(!distinct_floor(99,e));assert(!distinct_floor(100,e));assert(distinct_floor(101,e));assert(hg_branch_stat(3)==2);assert(!grant(2,21,true,false,100,e));
 assert(hg_branch_configure(2,1,20,1));e.latch=1;assert(!grant(1,20,true,false,100,e));assert(hg_branch_stat(1)==1);e.latch=0;assert(!grant(1,21,true,false,100,e));
 assert(hg_branch_configure(2,1,20,1));e.pending=1;assert(!grant(1,20,true,false,100,e));e.pending=0;
 assert(hg_branch_configure(2,1,20,1));assert(!grant(1,20,true,true,100,e));assert(hg_branch_configure(2,1,20,1));assert(!grant(1,20,false,false,100,e));assert(hg_branch_configure(2,1,20,1));assert(!grant(1,20,true,false,0,e));
 assert(hg_branch_configure(2,1,20,1));assert(grant(1,20,true,false,100,e));committed();triggered(true);assert(hg_branch_stat(4)==1&&hg_branch_stat(5)==1&&hg_branch_stat(6)==1);std::cout<<"authority unit tests passed\n";
}
