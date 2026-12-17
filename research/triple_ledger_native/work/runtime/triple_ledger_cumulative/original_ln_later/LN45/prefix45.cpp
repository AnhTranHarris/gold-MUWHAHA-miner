#define SEQUENCE_NO_MAIN
#include "sequence.cpp"
#include <cstring>
int main(int argc,char**argv){if(argc!=3)return 2;auto q=read44<Quote>(argv[1]);auto k=read44<Key44>(argv[2]);if(k.empty())return 3;std::vector<Features> full;std::vector<size_t> js;for(size_t n=0;n<24;++n){auto a=k[(k.size()-1)*n/23];checkkey(q,a);js.push_back((size_t)a.ord-1);full.push_back(sequence(q,a.ord-1,a.side));}for(int n=23;n>=0;--n){auto a=k[(k.size()-1)*size_t(n)/23];q.resize(js[n]+1);auto f=sequence(q,js[n],a.side);if(std::memcmp(f.data(),full[n].data(),sizeof(f)))return 4;}std::cout<<24<<'\n';}
