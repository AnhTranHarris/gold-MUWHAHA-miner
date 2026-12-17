#include "followthrough.hpp"
#include "outcome.hpp"
#include <algorithm>
#pragma pack(push,1)
struct Signal{I t;int side;float score;};struct Result{I t,ord,fill;int side;float score;int kind;};
#pragma pack(pop)
int main(int argc,char**argv){try{if(argc!=4)return 2;auto q=load<Quote>(argv[1]);auto s=load<Signal>(argv[2]);std::vector<Result> out;size_t j=0;for(auto &v:s){while(j+1<q.size()&&q[j+1].t<=v.t)++j;if(q[j].t!=v.t)throw std::runtime_error("anchor not found");FollowThrough st;st.begin(q[j],v.side,v.score);for(size_t k=j+1;k+1<q.size();++k){int e=st.update(q[k]);if(e==2)break;if(e){out.push_back({q[k].t,I(k+1),q[k+1].t,v.side*e,v.score,e});break;}}}std::stable_sort(out.begin(),out.end(),[](const Result&a,const Result&b){if(a.ord!=b.ord)return a.ord<b.ord;return a.score>b.score;});std::ofstream f(argv[3],std::ios::binary);f.write((char*)out.data(),out.size()*sizeof(Result));std::cerr<<"signals="<<s.size()<<" resolved="<<out.size()<<'\n';return f?0:3;}catch(std::exception&e){std::cerr<<e.what()<<'\n';return 4;}}
