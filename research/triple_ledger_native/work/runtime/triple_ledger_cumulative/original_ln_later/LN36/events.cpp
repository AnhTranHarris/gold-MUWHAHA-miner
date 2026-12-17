#include "flow.hpp"
#include <fstream>
#include <iostream>
#include <vector>
using namespace std;
#include "event_clock.hpp"
int main(int argc,char**argv){if(argc!=3)return 2;ifstream in(argv[1],ios::binary);ofstream out(argv[2],ios::binary);Flow f;EventClock c;Quote q{},next{};if(!in.read((char*)&q,sizeof(q)))return 3;size_t n=0;while(true){if(f.init&&q.t-f.last.t>MAX_GAP)c.reset();f.observe(q);if(!in.read((char*)&next,sizeof(next)))break;if(next.t!=q.t&&c.observe(f)){out.write((char*)&q.t,sizeof(q.t));++n;}q=next;}cerr<<"events="<<n<<'\n';return in.eof()&&out?0:4;}
