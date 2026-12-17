#include "entry_seek.hpp"
#include "../LN36/outcome.hpp"
#pragma pack(push,1)
struct Admission{I t,ord,fill;int side;float score;};
#pragma pack(pop)
// Fixed native parent anchors, entry decisions use strictly observed quotes.
int main(int argc,char**argv){try{if(argc!=5)return 2;auto q=load<Quote>(argv[1]);auto a=load<Admission>(argv[2]);int mode=std::stoi(argv[4]);std::ofstream o(argv[3],std::ios::binary);I last=-1000000000000000000LL;size_t cancel=0,too_close=0,n=0,trigger=0;for(auto e:a){size_t anchor=size_t(e.ord)-1;if(q[anchor].t!=e.t)throw std::runtime_error("anchor");EntrySeek39 s;s.begin(q[anchor],e.side,e.score,mode);bool found=false;for(size_t j=anchor+1;j<q.size();++j){int state=s.observe(q[j]);if(state<0)break;if(state==1){found=true;if(j+1==q.size())break;if(q[j].t-last<1500)++too_close;last=q[j].t;Admission p{q[j].t,I(j+1),q[j+1].t,e.side,e.score};o.write((char*)&p,sizeof(p));++n;trigger+=q[j].t<s.deadline;break;}}if(!found)++cancel;}std::cerr<<"mode="<<mode<<" proposals="<<n<<" cancel="<<cancel<<" trigger="<<trigger<<" cooldown_short="<<too_close<<'\n';return o?0:3;}catch(std::exception&e){std::cerr<<e.what()<<'\n';return 4;}}
