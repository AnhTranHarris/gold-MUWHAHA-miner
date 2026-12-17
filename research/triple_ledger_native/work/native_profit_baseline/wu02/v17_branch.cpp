#include "../../runtime/triple_ledger_cumulative/original_v17/engine.cpp"
extern "C" void v17_target(int n,const int64_t*dt,const int64_t*t,const int8_t*p,const float*sc,const double*th,const int32_t*y,const int64_t*before,double*out){
 S slots{before[0],before[1],before[2]};int j=avail(slots,dt[0]);int st=state(slots,dt[0]);float value[4]{};int chosen=-1;
 if(j>=0&&t[0]-dt[0]<=2000){
  S yes=slots,no=slots;yes[j]=t[0]+30000;
  for(int z=1;z<n&&dt[z]<=dt[0]+90000;z++){
   if(t[z]-dt[z]>2000)continue;
   bool viable=p[z]>=0;for(int k=0;k<7&&!viable;k++)viable=offer(z,k,p,sc,th,0,3)>=0;if(!viable)continue;
   for(int b=0;b<2;b++){auto&rs=b?no:yes;int k=avail(rs,dt[z]);if(k<0)continue;int s=offer(z,state(rs,dt[z]),p,sc,th,0,3);if(s<0)continue;rs[k]=t[z]+30000;int sign=b?1:-1;int v=y[3*z],g=y[3*z+1+s];value[0]+=sign*(v?g:0);value[1]+=sign*(v&&g>0);value[2]+=sign;value[3]+=sign*!v;}
  }
  chosen=offer(0,st,p,sc,th,0,3);
 }
 for(int k=0;k<4;k++)out[k]=value[k];out[4]=st;out[5]=chosen;
}
