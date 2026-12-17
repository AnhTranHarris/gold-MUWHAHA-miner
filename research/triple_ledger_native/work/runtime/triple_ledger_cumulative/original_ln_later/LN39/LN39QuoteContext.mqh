#ifndef LN39_QUOTE_CONTEXT_MQH
#define LN39_QUOTE_CONTEXT_MQH
// UNCOMPILED MQL5 research port. Input chronological integer-cent Bid/Ask quotes.
// Quote-weighted context is not traded-volume VWAP, OFI, or actual market depth.
// Caller must catch up the full ordered quote stream (CopyTicksRange); same-ms quotes are not deduplicated here.
#define L39_CAP 3603
struct L39Sum {double n,mid,spread,rv,net;};
struct L39Bar {long sec,id;double close,lo,hi;L39Sum sum,prefix;};
class CLN39QuoteContext {
private:
   L39Bar bars[L39_CAP],cur; L39Sum total;
   long ptr[5],headL[5],tailL[5],headH[5],tailH[5];
   long loQ[5][L39_CAP],hiQ[5][L39_CAP],horizon[5];
   long seq,base,lastT;int lastB,lastA;bool initialized,healthy;
   int Idx(const long i){return (int)(i%L39_CAP);}
   void ClearSum(L39Sum &s){s.n=0;s.mid=0;s.spread=0;s.rv=0;s.net=0;}
   void Add(L39Sum &a,const L39Sum &b){a.n+=b.n;a.mid+=b.mid;a.spread+=b.spread;a.rv+=b.rv;a.net+=b.net;}
   void Sub(L39Sum &a,const L39Sum &b){a.n-=b.n;a.mid-=b.mid;a.spread-=b.spread;a.rv-=b.rv;a.net-=b.net;}
   void StartBar(const long sec,const double mid){cur.sec=sec;cur.close=mid;cur.lo=mid;cur.hi=mid;ClearSum(cur.sum);ClearSum(cur.prefix);}
   bool Push(){
      if(seq-base>=L39_CAP){healthy=false;return false;}
      cur.id=seq;Add(total,cur.sum);cur.prefix=total;bars[Idx(seq)]=cur;
      for(int k=0;k<5;k++){
         while(tailL[k]>headL[k] && bars[Idx(loQ[k][Idx(tailL[k]-1)])].lo>=cur.lo)--tailL[k];
         while(tailH[k]>headH[k] && bars[Idx(hiQ[k][Idx(tailH[k]-1)])].hi<=cur.hi)--tailH[k];
         if(tailL[k]-headL[k]>=L39_CAP || tailH[k]-headH[k]>=L39_CAP){healthy=false;return false;}
         loQ[k][Idx(tailL[k])]=seq; ++tailL[k];hiQ[k][Idx(tailH[k])]=seq;++tailH[k];
      }++seq;return true;
   }
   void Trim(const long sec){
      for(int k=0;k<5;k++){
         while(ptr[k]<seq && bars[Idx(ptr[k])].sec<sec-horizon[k]+1)++ptr[k];
         while(headL[k]<tailL[k] && loQ[k][Idx(headL[k])]<ptr[k])++headL[k];
         while(headH[k]<tailH[k] && hiQ[k][Idx(headH[k])]<ptr[k])++headH[k];
      }
      if(ptr[4]>base+1)base=ptr[4]-1;
   }
public:
   CLN39QuoteContext(){horizon[0]=30;horizon[1]=120;horizon[2]=300;horizon[3]=900;horizon[4]=3600;Reset();}
   void Reset(){seq=0;base=0;lastT=0;lastB=0;lastA=0;initialized=false;healthy=true;ClearSum(total);for(int k=0;k<5;k++){ptr[k]=0;headL[k]=0;tailL[k]=0;headH[k]=0;tailH[k]=0;}}
   bool Observe(const long t,const int b,const int a){
      if(!healthy || t<=0 || b<=0 || a<b || (initialized && t<lastT)){healthy=false;return false;}
      double mid=0.5*((double)a+b);long sec=t/1000;
      if(!initialized || t-lastT>300000){Reset();initialized=true;lastT=t;lastB=b;lastA=a;StartBar(sec,mid);}
      double d=0.5*((double)a+b-lastA-lastB);if(t-lastT>2000)d=0.;
      if(sec!=cur.sec){if(!Push())return false;StartBar(sec,mid);Trim(sec);}
      cur.close=mid;cur.lo=MathMin(cur.lo,mid);cur.hi=MathMax(cur.hi,mid);cur.sum.n+=1;cur.sum.mid+=mid;cur.sum.spread+=a-b;cur.sum.rv+=d*d;cur.sum.net+=(d>0?1:(d<0?-1:0));lastT=t;lastB=b;lastA=a;return true;
   }
   bool Snapshot(float &out[]){
      if(!healthy || !initialized || ArrayResize(out,40)!=40)return false;
      for(int k=0;k<5;k++){
         L39Sum z=total;if(ptr[k]>base)Sub(z,bars[Idx(ptr[k]-1)].prefix);else if(base>0){healthy=false;return false;}Add(z,cur.sum);
         double lo=cur.lo,hi=cur.hi,first=cur.close;long start=cur.sec;
         if(ptr[k]<seq){if(headL[k]>=tailL[k] || headH[k]>=tailH[k]){healthy=false;return false;}lo=MathMin(lo,bars[Idx(loQ[k][Idx(headL[k])])].lo);hi=MathMax(hi,bars[Idx(hiQ[k][Idx(headH[k])])].hi);first=bars[Idx(ptr[k])].close;start=bars[Idx(ptr[k])].sec;}
         double count=MathMax(1.,z.n),scale=1.+hi-lo;int j=8*k;
         out[j]=(float)((cur.close-first)/scale);out[j+1]=(float)((2*cur.close-hi-lo)/scale);out[j+2]=(float)((cur.close-z.mid/count)/scale);out[j+3]=(float)(z.n/(1.+cur.sec-start));out[j+4]=(float)(MathSqrt(MathMax(0.,z.rv/count))/100.);out[j+5]=(float)(z.spread/count/100.);out[j+6]=(float)(z.net/count);out[j+7]=(float)((lastA-lastB)/scale);
      }return true;
   }
};
#endif
