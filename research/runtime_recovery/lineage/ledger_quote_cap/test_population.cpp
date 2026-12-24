#define main historical_cli_unused
#include "../reciprocal/directional.cpp"
#undef main
#include "../native_cooperation/range_books.hpp"
#include <cassert>
#include <iomanip>
int main(int argc,char**argv){
 if(argc!=10){std::cerr<<"Expected 9 ordered monthly tapes\n";return 2;}
 uint64_t total=0,retired=0,peak=0;int64_t last=-1;
 for(int a=1;a<argc;++a){
  Tape tape(argv[a]);assert(tape.n>0);
  if(last>=0)assert(tape.q[0].t-last>120000); // independent month resets are proven eligible
  QuoteRange win(tape.q);
  for(size_t i=0;i<tape.n;++i){win.append(i);assert(win.next-win.front<=1200);}
  total+=tape.n;peak=max<uint64_t>(peak,win.peak);retired+=win.count_retired;last=tape.q[tape.n-1].t;
  std::cout<<"month="<<a<<" quotes="<<tape.n<<" peak="<<win.peak<<" count_retired="<<win.count_retired<<std::endl;
 }
 assert(total==71794750&&peak==1189&&retired==0);
 std::cout<<"PASS full population quotes="<<total<<" peak="<<peak<<" count_retired="<<retired<<" no skipped quotes"<<std::endl;
}
