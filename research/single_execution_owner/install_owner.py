"""Append the execution-owner bridge after the protected rolling storage overlay."""
from pathlib import Path
import subprocess,sys,shutil
D=Path(__file__).resolve().parent
R,O=map(Path,sys.argv[1:3])
subprocess.run([sys.executable,str(D.parent/'rolling_ledger_plane/install.py'),str(R),str(O)],check=True)
shutil.copy2(D/'owner_abi.hpp',O/'owner_abi.hpp')
p=O/'engine_aovl.cpp';s=p.read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
sub('struct ReplayState {','#include "owner_abi.hpp"\nstruct ReplayState {\n OwnerStep owner_step=nullptr;OwnerViews owner_views=nullptr;void*owner_context=nullptr;OwnerSnapshot owner_snapshot{};int64_t owner_active_id=-1;int owner_local_id=-1;')
sub('const bool scheduled_offer=cursor<N&&f[cursor]==j;','const bool scheduled_offer=cursor<N&&f[cursor]==j;\n  const int owner_ordinal=scheduled_offer?cursor/2:-1;')
sub('   if(dl41.enabled&&dl41.last>=0){auto v=dl41.view(j-1,dt);std::copy(v.begin(),v.end(),dl41_views.begin()+k*v.size());}\n   if(loss_book.enabled&&loss_book.last>=0){auto v=loss_book.view(j-1,dt);std::copy(v.begin(),v.end(),loss_views.begin()+k*v.size());}','''   if(owner_views){
     if(!owner_views(owner_context,j-1,dt,dl41_views.data()+k*hg41::View{}.size(),loss_views.data()+k*hg41::View{}.size()))throw std::logic_error("authoritative book view");
   }else{
     if(dl41.enabled&&dl41.last>=0){auto v=dl41.view(j-1,dt);std::copy(v.begin(),v.end(),dl41_views.begin()+k*v.size());}
     if(loss_book.enabled&&loss_book.last>=0){auto v=loss_book.view(j-1,dt);std::copy(v.begin(),v.end(),loss_views.begin()+k*v.size());}
   }''')
sub('const int free=std::max(0,tier.slots-int(open.size()));int state=-1;', 'const int free=std::max(0,tier.slots-int(owner_step?owner_snapshot.open:open.size()));int state=-1;')
sub('if(free>0){int eqfree=', 'if(owner_step){eq=owner_snapshot.eq;margin=owner_snapshot.margin;pending=owner_snapshot.pending;remain=owner_snapshot.remain;}\n   if(free>0){int eqfree=')
sub('tr[2]=open.size();tr[3]=pending;', 'tr[2]=owner_step?owner_snapshot.open:open.size();tr[3]=pending;')
sub('// Frozen approved entry requests were issued on previous quote. Execute only here, never prefilter by coverage.', '''// In the owner-bound producer, all proposals are still emitted. No local
  // execution or economic balance is independently simulated.
  if(owner_step)route31_pick=-1;
  // Frozen approved entry requests were issued on previous quote. Execute only here, never prefilter by coverage.''')
sub('  if(reciprocal.aovl().enabled())reciprocal.observe_aovl(q,j,dl41,loss_book);', '''  if(owner_step){
   OwnerEvent events[2]{};int count=owner_step(owner_context,j,owner_ordinal,events,&owner_snapshot);
   if(count<0||count>2)throw std::logic_error("authoritative quote failed");
   st.bal=owner_snapshot.bal;
   for(int e=0;e<count;e++){
    const auto&x=events[e];
    if(x.received_quote!=j||x.time!=now||x.side<0||x.side>1)throw std::logic_error("owner frontier");
    if(x.kind==2){
     if(owner_active_id!=x.id)throw std::logic_error("owner settlement identity");
     if(owner_local_id>=0){
      dl41.settle(owner_local_id,j,now,x.unit_cash);loss_book.settle(owner_local_id,j,now,x.unit_cash);
      auto*z=row(owner_local_id);z[1]=j;z[4]=now;z[5]=x.unit_cash;diag[1]++;
     }
     owner_active_id=-1;owner_local_id=-1;
    }else if(x.kind==1){
     if(owner_active_id>=0||x.fill!=j||x.decision_quote!=j-1)throw std::logic_error("owner fill identity");
     owner_active_id=x.id;
     // Broad-only trades remain in the common actual book. Only a genuine
     // source offer has an R99 coordinate frame, so project those exact IDs.
     if(owner_ordinal>=0){
      owner_local_id=2*owner_ordinal+x.side;
      auto*z=row(owner_local_id);z[0]=1;z[11]=x.side?q[j].b:q[j].a;z[12]=j-1;z[13]=1;z[16]=x.units;
      dl41.fill(owner_local_id,j,now,q[j].b,q[j].a,x.side,x.units);
      loss_book.fill(owner_local_id,j,now,q[j].b,q[j].a,x.side,x.units);diag[15]++;
     }
    }else throw std::logic_error("owner event kind");
   }
  }
  if(reciprocal.aovl().enabled())reciprocal.observe_aovl(q,j,dl41,loss_book);''')
s+='''
extern "C" int hg_owner_source_bind(void*p,OwnerStep step,OwnerViews views,void*ctx){
 if(!p||!step||!views||!ctx)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||!r.native_forward_schedule||r.owner_step||r.failed||r.finalized)return 0;
 r.owner_step=step;r.owner_views=views;r.owner_context=ctx;r.owner_snapshot={r.st.bal,r.st.bal,0,0,0,INT64_MAX};return 1;
}
extern "C" int hg_owner_book_views(void*p,int j,int64_t t,int64_t*dual,int64_t*loss){
 if(!p||!dual||!loss)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(j!=r.next-1||j<0||r.q[j].t!=t)return 0;
 // At bootstrap no actual trades exist. Otherwise use the identical
 // inherited per-window actual/profit and loss calculations, including
 // strict maturity and the shared 120-second authority.
 if(r.dl41.last<0){std::fill_n(dual,hg41::View{}.size(),0);std::fill_n(loss,hg41::View{}.size(),0);return j==0;}
 auto a=r.dl41.view(j,t);auto b=r.loss_book.view(j,t);std::copy(a.begin(),a.end(),dual);std::copy(b.begin(),b.end(),loss);return 1;
}
extern "C" int hg_owner_live_snapshot(void*p,OwnerSnapshot*out){
 if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);int j=r.next-1;
 if(j<0||j>=r.n)return 0;*out={r.st.bal,r.st.bal,0,int64_t(r.open.size()),0,INT64_MAX};
 const auto now=r.q[j].t;
 for(const auto&v:r.open){out->eq+=v.units*cash(r.q,v.f,j,v.s);out->margin+=v.margin;out->pending+=v.phase==3;
  int64_t due=v.phase==3?v.order.t:std::min(v.due,v.session_flatten);out->remain=std::min(out->remain,std::max<int64_t>(0,due-now));}
 return 1;
}
'''
# Expose source projection counters separately; the independent shadow remains
# in the recipient and is never published as actual.
p.write_text(s)
