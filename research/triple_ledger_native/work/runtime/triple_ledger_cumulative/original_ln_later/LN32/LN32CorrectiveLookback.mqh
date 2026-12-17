// LN32 research prototype: bounded streaming shadow state only. NO order submission.
// Uncompiled in MetaEditor; C++ streaming equivalent verified against batch scanner.
// Prices must be integer cents, matching source research; process each quote ordinal in order.
#ifndef LN32_CORRECTIVE_LOOKBACK_MQH
#define LN32_CORRECTIVE_LOOKBACK_MQH
struct LN32Shadow
{
   long decision,entry;
   int b,a,lb,hb,la,ha;
   float p[2];
   bool invalid,done[3],valid[3];
   long ready[3];
   float endmark[6],mfe[6],mae[6],utility[6];
};
class CLN32CorrectiveLookback
{
private:
   LN32Shadow m_ring[];
   int m_head,m_count,m_capacity;
   long m_time;
   int m_bid,m_ask;
   bool m_has,m_failed;
   long Horizon(const int h) { if(h==0)return 3000; if(h==1)return 8000; return 20000; }
   long Window(const int w) { return w==0?15000:120000; }
   float Clip(const float x) { return (float)MathMax(-2000.0,MathMin(2000.0,x)); }
   int Slot(const int k) { return (m_head+k)%m_capacity; }
public:
   bool Init(const int capacity=8192)
   {
      m_head=0; m_count=0; m_time=0; m_bid=0; m_ask=0; m_has=false; m_failed=false; m_capacity=capacity;
      if(capacity<1 || ArrayResize(m_ring,capacity)!=capacity){m_failed=true;return false;}
      return true;
   }
   bool Healthy() { return !m_failed && m_capacity>0; }
   bool ObserveQuote(const long t,const int bid,const int ask)
   {
      if(!Healthy() || t<=0 || ask<bid || (m_has && t<m_time)){m_failed=true;return false;}
      m_time=t; m_bid=bid; m_ask=ask; m_has=true;
      while(m_count>0 && m_ring[m_head].decision<t-144000){m_head=(m_head+1)%m_capacity; m_count--;}
      for(int k=0;k<m_count;k++)
      {
         int j=Slot(k);
         if(m_ring[j].invalid || m_ring[j].done[2] || t<=m_ring[j].decision)continue;
         if(m_ring[j].entry==0)
         {
            if(t-m_ring[j].decision>2000){m_ring[j].invalid=true;continue;}
            m_ring[j].entry=t; m_ring[j].b=bid; m_ring[j].a=ask;
            m_ring[j].lb=bid; m_ring[j].hb=bid; m_ring[j].la=ask; m_ring[j].ha=ask;
         }
         if(bid<m_ring[j].lb)m_ring[j].lb=bid;
         if(bid>m_ring[j].hb)m_ring[j].hb=bid;
         if(ask<m_ring[j].la)m_ring[j].la=ask;
         if(ask>m_ring[j].ha)m_ring[j].ha=ask;
         for(int h=0;h<3;h++)
         {
            long due=m_ring[j].entry+Horizon(h);
            if(m_ring[j].done[h] || t<due)continue;
            m_ring[j].done[h]=true;
            if(t-due>2000)continue;
            m_ring[j].valid[h]=true; m_ring[j].ready[h]=t; int x=h*2;
            m_ring[j].endmark[x]=(float)(bid-m_ring[j].a); m_ring[j].endmark[x+1]=(float)(m_ring[j].b-ask);
            m_ring[j].mfe[x]=(float)(m_ring[j].hb-m_ring[j].a); m_ring[j].mfe[x+1]=(float)(m_ring[j].b-m_ring[j].la);
            m_ring[j].mae[x]=(float)(m_ring[j].a-m_ring[j].lb); m_ring[j].mae[x+1]=(float)(m_ring[j].ha-m_ring[j].b);
            for(int d=0;d<2;d++)m_ring[j].utility[x+d]=(float)(m_ring[j].endmark[x+d]+0.25*m_ring[j].mfe[x+d]-0.5*m_ring[j].mae[x+d]);
         }
      }
      return true;
   }
   // Evaluate Snapshot BEFORE appending the current candidate. Do not insert reference trades.
   bool AddCandidate(const long t,const float pbuy,const float psell)
   {
      if(!Healthy() || !m_has || t!=m_time || !MathIsValidNumber(pbuy) || !MathIsValidNumber(psell) || pbuy<0 || psell<0 || pbuy>1 || psell>1 || m_count>=m_capacity || (m_count>0 && t<=m_ring[Slot(m_count-1)].decision)){m_failed=true;return false;}
      int j=Slot(m_count); ZeroMemory(m_ring[j]); m_ring[j].decision=t; m_ring[j].p[0]=pbuy; m_ring[j].p[1]=psell; m_count++; return true;
   }
   bool Snapshot(float &out[])
   {
      if(!Healthy() || !m_has || ArrayResize(out,216)!=216)return false;
      ArrayInitialize(out,0.0); int col=0;
      for(int h=0;h<3;h++)for(int w=0;w<2;w++)for(int d=0;d<2;d++)for(int mode=0;mode<2;mode++)
      {
         int best=-1,x=h*2+d; float best_score=0;
         for(int k=0;k<m_count;k++)
         {
            int j=Slot(k); if(!m_ring[j].valid[h] || m_ring[j].ready[h]<m_time-Window(w))continue;
            float score=m_ring[j].utility[x]+(mode==1?(float)(40.0*MathLog(1.0+20.0*m_ring[j].p[d])):0.0);
            if(best<0 || score>=best_score){best=j;best_score=score;}
         }
         if(best>=0)
         {
            out[col]=1;out[col+1]=(float)MathLog(1.0+(double)(m_time-m_ring[best].entry));
            out[col+2]=m_ring[best].p[d];out[col+3]=m_ring[best].p[1-d];
            out[col+4]=Clip(m_ring[best].endmark[x]);out[col+5]=Clip(m_ring[best].mfe[x]);out[col+6]=Clip(m_ring[best].mae[x]);
            out[col+7]=Clip((float)(d==1?m_ring[best].b-m_ask:m_bid-m_ring[best].a));out[col+8]=Clip(m_ring[best].utility[x]);
         }
         col+=9;
      }
      return true;
   }
};
#endif
