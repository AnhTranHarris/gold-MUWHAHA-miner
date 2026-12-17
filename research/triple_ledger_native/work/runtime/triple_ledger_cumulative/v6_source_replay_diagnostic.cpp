// Original research-only streaming-state replay. No host binding, no persistent
// coefficient export, no order authority and no training of Triple Ledger.
#define main source_stream_cli
#include "original_v6/stream.cpp"
#undef main
extern "C" int diagnostic(const Row* r,const Feature* f,int n,Out* out) {
 try { if (!r||!f||n<=0||!out) return 0;
 vector<Row> rows(r,r+n); vector<Feature> feats(f,f+n);
 int k=0; for (const auto& p:policies) { auto v=replay(rows,p); for(int j=0;j<n;j++)out[16*j+k]=v[j]; k++; }
 for(int m=0;m<7;m++,k++){auto v=stream(rows,feats,m);for(int j=0;j<n;j++)out[16*j+k]=v[j];}
 return k==16;
 } catch (...) {return 0;}
}
