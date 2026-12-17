#ifndef LN38_RECLAIM_MQH
#define LN38_RECLAIM_MQH
// Research port of forward38.hpp mode 6. Prices in integer cents.
// Caller must deliver every observed quote in ordinal order, including equal timestamps.
// No orders, no future quote access. This file is not MetaEditor-compiled.
#define LN38_CAPACITY 8192
class CLN38Reclaim {
 private:
   long tm[LN38_CAPACITY];
   int bid[LN38_CAPACITY],ask[LN38_CAPACITY];
   int head,n;
   bool healthy;
   int Index(const int k) { return (head+k)%LN38_CAPACITY; }
   bool Window(const long h,double &ret,double &eff,double &pos,double &range) {
     if(!healthy || n<=0) return false;
     int end=Index(n-1),p=n-1;
     while(p>0 && tm[Index(p)]>tm[end]-h) --p;
     int j=Index(p),lo=bid[j]+ask[j],hi=lo,first=lo,prev=lo;
     double travel=0.;
     for(int k=p+1;k<n;++k) {
       j=Index(k);int mid=bid[j]+ask[j];if(mid<lo)lo=mid;if(mid>hi)hi=mid;
       travel+=0.5*MathAbs(mid-prev);prev=mid;
     }
     double dm=0.5*(prev-first),width=hi-lo;
     ret=dm/100.;eff=dm/(1.+travel);pos=2.*(prev-lo)/(1.+width)-1.;range=width/200.;
     return true;
   }
 public:
   CLN38Reclaim(){Reset();}
   void Reset(){head=0;n=0;healthy=true;}
   bool Observe(const long t,const int b,const int a) {
     if(t<=0 || b<=0 || a<b) {healthy=false;return false;}
     if(n>0) {
       long last=tm[Index(n-1)];
       if(t<last){healthy=false;return false;}
       if(t-last>2000)Reset();
     }
     if(!healthy)return false;
     // Keep one observation at or before the longest requested horizon.
     while(n>1 && tm[Index(1)]<=t-8000){head=Index(1);--n;}
     if(n>=LN38_CAPACITY){healthy=false;return false;}
     int i=Index(n);tm[i]=t;bid[i]=b;ask[i]=a;++n;return true;
   }
   bool Adjustment(double &adj){
     adj=0.;double r0,e0,p0,z0,r1,e1,p1,z1,r8,e8,p8,z8;
     if(!Window(250,r0,e0,p0,z0)||!Window(1000,r1,e1,p1,z1)||!Window(8000,r8,e8,p8,z8))return false;
     // Match research float feature rounding before computing the adjustment.
     double sh=(float)r0+0.5*(float)r1,pull=-(float)e8-0.5*(float)p8,vel=sh/(0.15+(float)z1);
     if(pull*vel>0.)adj=0.12*MathTanh(pull)*MathTanh(MathAbs(vel))*(vel>0.?1.:-1.);
     return true;
   }
};
#endif
