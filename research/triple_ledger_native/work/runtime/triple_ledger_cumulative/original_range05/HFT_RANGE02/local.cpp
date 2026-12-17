#include <algorithm>
#include <cstdint>
#include <vector>
#include <array>
// Sorted query times, sorted maturity times and record indices. Rolling stats per group.
// Records with maturity==query are deliberately excluded.
extern "C" void rolling(const int64_t*qt,const int*qord,const int64_t*mt,const int*mord,const int*grp,const double*val,int N,int G,int P,const int*windows,int W,float*out){
 for(int w=0;w<W;w++){std::vector<double> sums((size_t)G*P);std::vector<int> counts(G);int l=0,r=0;for(int i=0;i<N;i++){int q=qord[i];int64_t t=qt[q];while(r<N&&mt[mord[r]]<t){int j=mord[r++],g=grp[j];counts[g]++;for(int k=0;k<P;k++)sums[(size_t)g*P+k]+=val[(size_t)j*P+k];}while(l<r&&mt[mord[l]]<t-windows[w]){int j=mord[l++],g=grp[j];counts[g]--;for(int k=0;k<P;k++)sums[(size_t)g*P+k]-=val[(size_t)j*P+k];}int g=grp[q];for(int k=0;k<P;k++)out[((size_t)q*W+w)*P+k]=sums[(size_t)g*P+k];}}
}
