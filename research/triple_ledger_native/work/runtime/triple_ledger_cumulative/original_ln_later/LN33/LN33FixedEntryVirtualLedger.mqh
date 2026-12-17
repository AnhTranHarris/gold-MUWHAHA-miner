// Research include, no orders, native MQL5 draft; MetaEditor verification pending.
// Call ObserveQuote for each observed ordinal, AddAnchor only for an independently
// generated proposal whose entry quote is the most recently observed quote.
#ifndef LN33_FIXED_ENTRY_VIRTUAL_LEDGER_MQH
#define LN33_FIXED_ENTRY_VIRTUAL_LEDGER_MQH
#define LN33_WINDOW 120000
#define LN33_HORIZON 30000
#define LN33_MAX_GAP 2000
struct LN33VirtualEntry
{
   long t,last,ready,ordinal;
   int b,a,side,lb,hb,la,ha,cb,ca;
   bool done,valid;
   float path[2];
   long peak[2],exit_t[2],exit_ord[2];
   int exit_price[2],exit_mae[2];
};
class CLN33VirtualLedger
{
private:
   LN33VirtualEntry m_ring[];
   int m_head,m_count,m_cap,m_bid,m_ask;
   long m_time,m_ordinal;
   bool m_has,m_failed;
   int Slot(const int k){return (m_head+k)%m_cap;}
   float Mark(const int j,const int d){return (float)(d==1?m_ring[j].cb-m_ring[j].a:m_ring[j].b-m_ring[j].ca);}
   float MFE(const int j,const int d){return (float)(d==1?m_ring[j].hb-m_ring[j].a:m_ring[j].b-m_ring[j].la);}
   float MAE(const int j,const int d){return (float)(d==1?m_ring[j].a-m_ring[j].lb:m_ring[j].ha-m_ring[j].b);}
   float Optimal(const int j,const int d){int k=(d==1?0:1);if(m_ring[j].exit_ord[k]<0)return (float)(m_ring[j].b-m_ring[j].a);return (float)(d==1?m_ring[j].exit_price[k]-m_ring[j].a:m_ring[j].b-m_ring[j].exit_price[k]);}
   float Utility(const int j,const int d,const int mode){if(mode==0)return Optimal(j,d);if(mode==1)return Mark(j,d)+0.25f*MFE(j,d)-0.5f*MAE(j,d);if(mode==2)return m_ring[j].path[d==1?0:1];return MFE(j,d)-0.5f*MAE(j,d);}
   int Best(const int j,const int mode){float x=Utility(j,1,mode),y=Utility(j,-1,mode);return x==y?m_ring[j].side:(x>y?1:-1);}
public:
   bool Init(const int capacity=512)
   {
      m_head=0;m_count=0;m_cap=capacity;m_time=0;m_ordinal=-1;m_has=false;m_failed=false;m_bid=0;m_ask=0;
      if(capacity<1||capacity>512||ArrayResize(m_ring,capacity)!=capacity){m_failed=true;return false;}return true;
   }
   bool Healthy(){return !m_failed&&m_cap>0;}
   int Count(){return m_count;}
   bool ObserveQuote(const long t,const int bid,const int ask)
   {
      if(!Healthy()||t<=0||bid<=0||ask<bid||(m_has&&t<m_time)){m_failed=true;return false;}
      m_has=true;m_time=t;m_bid=bid;m_ask=ask;m_ordinal++;
      while(m_count>0&&m_ring[m_head].t<=t-LN33_WINDOW){m_head=(m_head+1)%m_cap;m_count--;}
      for(int k=m_count-1;k>=0;k--)
      {
         int j=Slot(k);if(t-m_ring[j].t>LN33_HORIZON+LN33_MAX_GAP&&m_ring[j].done)break;
         if(m_ring[j].done||!m_ring[j].valid)continue;
         long due=m_ring[j].t+LN33_HORIZON;
         if(t-m_ring[j].last>LN33_MAX_GAP){m_ring[j].valid=(m_ring[j].last==due&&m_ring[j].exit_ord[0]>=0);m_ring[j].done=true;m_ring[j].ready=t;continue;}
         if(t<=due)
         {
            if(bid<m_ring[j].lb)m_ring[j].lb=bid;if(bid>m_ring[j].hb)m_ring[j].hb=bid;
            if(ask<m_ring[j].la)m_ring[j].la=ask;if(ask>m_ring[j].ha)m_ring[j].ha=ask;
            m_ring[j].cb=bid;m_ring[j].ca=ask;m_ring[j].last=t;
            for(int d=0;d<2;d++){int px=(d==0?bid:ask);if(m_ring[j].exit_ord[d]<0||(d==0?px>m_ring[j].exit_price[d]:px<m_ring[j].exit_price[d])){m_ring[j].exit_price[d]=px;m_ring[j].exit_t[d]=t;m_ring[j].exit_ord[d]=m_ordinal;m_ring[j].exit_mae[d]=(int)MAE(j,d==0?1:-1);}}
            for(int k2=0;k2<2;k2++){int d=(k2==0?1:-1);float u=Mark(j,d)-0.5f*(float)MathMax(0.0,MAE(j,d));if(u>m_ring[j].path[k2]){m_ring[j].path[k2]=u;m_ring[j].peak[k2]=t;}}
         }
         if(t>due){m_ring[j].done=true;m_ring[j].ready=t;m_ring[j].valid=(m_ring[j].exit_ord[0]>=0);}
      }
      return true;
   }
   bool AddAnchor(const int side)
   {
      if(!Healthy()||!m_has||(side!=1&&side!=-1)||m_count>=m_cap){m_failed=true;return false;}
      int j=Slot(m_count);ZeroMemory(m_ring[j]);m_ring[j].valid=true;m_ring[j].t=m_time;m_ring[j].last=m_time;m_ring[j].ordinal=m_ordinal;m_ring[j].side=side;
      m_ring[j].b=m_bid;m_ring[j].lb=m_bid;m_ring[j].hb=m_bid;m_ring[j].cb=m_bid;
      m_ring[j].a=m_ask;m_ring[j].la=m_ask;m_ring[j].ha=m_ask;m_ring[j].ca=m_ask;for(int d=0;d<2;d++){m_ring[j].path[d]=-1.5f*(float)(m_ask-m_bid);m_ring[j].peak[d]=m_time;m_ring[j].exit_ord[d]=-1;}m_count++;return true;
   }
   // Immutable anchor, provisional/final side and both utilities for audit or integration.
   bool ReadEntry(const int index,long &entry,long &ordinal,int &original,int &virtual_side,bool &complete,bool &valid,float &buy_utility,float &sell_utility,const int mode=0)
   {
      if(!Healthy()||index<0||index>=m_count||mode<0||mode>3)return false;
      int j=Slot(index);entry=m_ring[j].t;ordinal=m_ring[j].ordinal;original=m_ring[j].side;virtual_side=Best(j,mode);complete=m_ring[j].done;valid=m_ring[j].valid;buy_utility=Utility(j,1,mode);sell_utility=Utility(j,-1,mode);return true;
   }
   // Best observed later exit on executable side; no retrospective execution.
   bool ReadOptimalExit(const int index,const int direction,long &exit_time,long &exit_ordinal,int &exit_price,float &gross_cents,int &adverse_cents,bool &complete,bool &valid)
   {
      if(!Healthy()||index<0||index>=m_count||(direction!=1&&direction!=-1))return false;
      int j=Slot(index),k=(direction==1?0:1);if(m_ring[j].exit_ord[k]<0)return false;
      exit_time=m_ring[j].exit_t[k];exit_ordinal=m_ring[j].exit_ord[k];exit_price=m_ring[j].exit_price[k];gross_cents=Optimal(j,direction);adverse_cents=m_ring[j].exit_mae[k];complete=m_ring[j].done;valid=m_ring[j].valid;return true;
   }
   bool Snapshot(float &out[])
   {
      if(!Healthy()||!m_has||ArrayResize(out,96)!=96)return false;
      ArrayInitialize(out,0.0);
      for(int mode=0;mode<3;mode++)
      {
         float w[4],ss[4],quality[4],flips[4],conf[4];ArrayInitialize(w,0.0);ArrayInitialize(ss,0.0);ArrayInitialize(quality,0.0);ArrayInitialize(flips,0.0);ArrayInitialize(conf,0.0);
         for(int k=0;k<m_count;k++)
         {
            int j=Slot(k);long age=m_time-m_ring[j].t;if(!m_ring[j].valid||age<500||age>=LN33_WINDOW)continue;
            int band=(age<10000?0:(age<30000?1:(age<60000?2:3))),d=Best(j,mode),ix=mode*32+band*8;
            float u=Utility(j,d,mode),margin=(float)MathAbs(Utility(j,1,mode)-Utility(j,-1,mode));
            float c=(float)MathMin(1.0,margin/100.0)*(float)MathMin(1.0,(float)age/3000.0);
            out[ix]+=1;out[ix+1]+=(m_ring[j].done?1:0);w[band]+=c;ss[band]+=c*d;quality[band]+=c*(float)MathMax(-2000.0,MathMin(2000.0,u));flips[band]+=c*(d!=m_ring[j].side?1:0);conf[band]+=c;out[ix+6]=(float)d;out[ix+7]=(float)age/1000.0;
         }
         for(int band=0;band<4;band++){int ix=mode*32+band*8;if(w[band]>0){out[ix+2]=ss[band]/w[band];out[ix+3]=quality[band]/w[band];out[ix+4]=flips[band]/w[band];}if(out[ix]>0)out[ix+5]=conf[band]/out[ix];}
      }
      return true;
   }
};
#endif
