#include "outcome.hpp"
#pragma pack(push,1)
struct Proposal{I t,ord,fill;int side;float score;};
#pragma pack(pop)
int main(int argc,char**argv){if(argc!=4)return 2;auto q=load<Quote>(argv[1]);auto p=load<Proposal>(argv[2]);ofstream o(argv[3],ios::binary);for(auto &v:p){if(v.ord<=0||size_t(v.ord)>=q.size()||q[v.ord-1].t!=v.t||q[v.ord].t!=v.fill||(v.side!=1&&v.side!=-1))return 3;auto y=outcome(q,size_t(v.ord));o.write((char*)y.data(),sizeof(y));}return o?0:4;}
