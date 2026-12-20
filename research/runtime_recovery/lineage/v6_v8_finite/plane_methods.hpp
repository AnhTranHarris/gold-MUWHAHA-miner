 template<class Label>void mature(int64_t t,int d,Label label){
  // Exact source-fill cutoff, even when the next quote is much later.
  touch(expired_head);
  while(expired_head<impulses.size()&&t-impulses[expired_head].i.fill>=adaptive_limit){
   apply_evidence(*month,e8,x8,impulses[expired_head++],t,-1);if(!active)expired++;
  }
  touch(head);
  while(head<queue.size()&&queue[head].row.t+32000<=t){
   auto&p=queue[head];Row r=p.row;
   // No unsettled source packet beyond the two-minute operational cap.
   if(t-r.t>=pending_limit){++head;if(!active)stale++;continue;}
   if(!label(p.id,r,d)){if(!active)late++;break;}
   ++head;
   if(r.valid){
    bool any=false;for(int k=3;k<16;k++)any|=p.s6[k]>=0;
    for(int md=0;md<2;md++){for(int k=5;k<12;k++)any|=p.s7[12*md+k]>=0;for(int k=4;k<6;k++)any|=p.s8[6*md+k]>=0;for(int k=0;k<2;k++)any|=p.fdb[md][k].side>=0;}
    if(any){auto e=evidence_packet(p,r,t);apply_evidence(*month,e8,x8,e,t,1);impulses.push_back(e);if(!active){added++;peak_impulses=max<uint64_t>(peak_impulses,impulses.size()-expired_head);}}
   }
   if(!active)matures++;
  }
 }
 // Reserve only admissions already issued at the original decision. Fill
 // latency can invalidate admission, but must never retrospectively improve it.
 static void reserve(int64_t(&slots)[3],const Row&r,bool issued){
  if(!issued)return;touch(slots);
  for(auto&slot:slots)if(slot<r.dt){slot=r.t-r.dt>2000?r.dt+2000:r.t+30000;return;}
  throw logic_error("issued specialist reservation conflict");
 }
 template<class Label>void commit(Input x,double th,Label label){
  mature(x.row.dt,x.decision,label);
  auto&m=*month;auto&r=x.row;bool valid=r.t-r.dt<=2000;
  if(r.p[1+r.base_side]>=th){ // Base consumes a reservation even if fill times out.
   if(x.issued6[0]>=0)reserve(m.base,r,true);
  }
  for(int k:{7,8,12,13,15})reserve(m.slots6[k],r,x.issued6[k]>=0);
  for(int md=0;md<2;md++){
   for(int k:{10,11})reserve(m.slots7[md][k],r,x.issued7[12*md+k]>=0);
   if(aovl_source_month(r.dt)%12+1>1)for(int k=0;k<2;k++)reserve(m.slots8[md][k],r,x.issued8[12*md+10+k]>=0);
  }
  Pending p{};p.row=r;p.f=x.f;copy_n(x.h,2,p.h);p.id=x.id;
  p.s6.fill(-1);p.s7.fill(-1);p.s8.fill(-1);for(auto&f:p.fdb)for(auto&a:f)a.side=-1;
  if(valid){
   p.s6=x.issued6;p.s7=x.issued7;for(int md=0;md<2;md++){
    for(int k=0;k<6;k++)p.s8[6*md+k]=x.issued8[12*md+k];
    auto f=eight::expert_advice(r,x.p8[md],x.geo,x.par8[md],aovl_source_month(r.dt)%12+1);
    for(int k=0;k<2;k++){p.fdb[md][k]=f;p.fdb[md][k].side=x.issued8[12*md+6+k];}
   }
  }
  queue.push_back(std::move(p));
  if(!active){commits++;issued_commits++;maxpending=max<uint64_t>(maxpending,queue.size()-head);}else preview_commits++;
 }
