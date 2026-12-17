#define main lifecycle_main
#include "lifecycle.cpp"
#undef main
int main(int argc,char**argv){try{if(argc!=4)return 2;auto q=load<Quote>(argv[1]);ifstream src(argv[2]);ofstream dst(argv[3],ios::binary);I id,ord,t,exit;int s;while(src>>id>>ord>>t>>exit>>s){if(ord<=0||size_t(ord)>q.size()||q[ord-1].t!=t||(s!=1&&s!=-1))throw runtime_error("ledger ordinal");auto y=outcome(q,size_t(ord-1));dst.write((char*)&y[(s==1?0:1)*8],8*sizeof(float));}return src.eof()&&dst?0:3;}catch(exception&x){cerr<<x.what()<<'\n';return 5;}}
