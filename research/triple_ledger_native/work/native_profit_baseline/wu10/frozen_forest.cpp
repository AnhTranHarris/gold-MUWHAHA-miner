// Exact sklearn tree traversal and pinned leaf-table arithmetic; no fitting.
#include <cstdint>
#include <cmath>
#include <algorithm>
extern "C" int tl_forest(int rows,int features,int nt,int width,const float* x,const int32_t* off,const int32_t* left,const int32_t* right,const int32_t* feature,const double* threshold,const uint8_t* missing,const float* table,float* output){
 if(rows<1||features<1||nt<1||width<1)return 0;
 for(int i=0;i<rows;++i){
  const float* r=x+int64_t(i)*features;float* out=output+int64_t(i)*width;std::fill_n(out,width,0.f);
  for(int k=0;k<nt;++k){
   int base=off[k],end=off[k+1],j=base;
   while(left[j]>=0){int f=feature[j];if(f<0||f>=features)return 0;float v=r[f];bool l=std::isnan(v)?missing[j]:double(v)<=threshold[j];j=base+(l?left[j]:right[j]);if(j<base||j>=end)return 0;}
   const float* value=table+int64_t(j)*width;
   for(int z=0;z<width;++z)out[z]+=value[z];
  }
  for(int z=0;z<width;++z)out[z]/=float(nt);
 }
 return 1;
}
