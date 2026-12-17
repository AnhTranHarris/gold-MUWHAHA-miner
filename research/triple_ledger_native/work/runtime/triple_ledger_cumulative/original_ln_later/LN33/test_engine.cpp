#include "engine.hpp"
#include <cassert>
#include <iostream>
int main(){
 Engine e; const I t=100000; e.observe({t,1000,1002}); e.add(1);
 // Subsequent same-millisecond ordinal is eligible. Same entry prices never change.
 e.observe({t,1004,1006}); assert(e.r.front().exit_ord[0]==1);
 for(int k=1;k<30;k++) e.observe({t+k*1000,1000,1002});
 e.observe({t+30000,1010,1012});e.observe({t+30000,1020,1022});
 assert(!e.r.front().done && e.r.front().optimal(1)==18);
 e.observe({t+30001,2000,2002});assert(e.r.front().done&&e.r.front().valid);
 assert(e.r.front().optimal(1)==18&&e.r.front().exit_t[0]==t+30000&&e.r.front().a==1002);
 assert(e.r.front().exit_ord[0]==32); // anchor + same-ms + 29 increments + 2 horizon quotes
 e.observe({t+120000,1000,1002});assert(e.r.empty());
 Engine g;g.observe({t,100,102});g.add(-1);g.observe({t+3000,99,101});assert(g.r.front().done&&!g.r.front().valid);
 Engine b;b.observe({t,100,102});b.add(1);b.observe({t+1,95,97});assert(b.r.front().best(0)==-1&&b.r.front().optimal(-1)==3);
 bool thrown=false;try{b.observe({t,100,102});}catch(const std::runtime_error&){thrown=true;}assert(thrown);
 std::cout<<"boundary_duplicates,strict_exit_ordinal,expired_window,gap_invalid,side_flip,chronology: PASS\n";
}
