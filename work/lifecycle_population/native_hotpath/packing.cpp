#include <algorithm>
#include <cstdint>
extern "C" int tl_v14_pack(const float*u,int mask,int s,float*o){
 const float*own=u+24*s,*other=u+24*(1-s),*z=u+48;float*p=o;*p++=1;
 std::copy_n(own,24,p);p+=24;std::copy_n(other,24,p);p+=24;std::copy_n(z,24,p);p+=24;
 for(int k=0;k<6;k++)*p++=float((uint32_t(mask)>>(6*s+k))&1);
 const int rec[]={2,10,18},conf[]={3,11,19},dep[]={1,9,17},age[]={5,13,21},head[]={0,8,16};
 auto mul=[&](const int*a,const int*b){for(int k=0;k<3;k++)*p++=own[a[k]]*own[b[k]];};
 mul(rec,rec);mul(conf,conf);mul(rec,conf);mul(dep,rec);mul(rec,age);
 for(int k=0;k<3;k++)*p++=own[conf[k]]*(s?-z[1+4*k]:z[4*k]);
 *p++=own[rec[0]]*own[rec[1]];*p++=own[rec[1]]*own[rec[2]];*p++=own[conf[0]]*own[conf[2]];mul(head,dep);
 return p-o==103;
}
