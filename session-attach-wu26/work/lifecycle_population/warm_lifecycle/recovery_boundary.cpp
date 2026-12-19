// Appended to the qualified native engine translation unit. No trading writes.
// ABI is fixed-width scalar values, no pointers or platform struct dumps.
extern "C" int hg_recovery_boundary_v1(void* p,int64_t* header,int64_t* pos,double* account,int capacity){
 if(!p||!header||!pos||!account||capacity<1)return 0;
 std::lock_guard<std::mutex> lock(event_mutex);
 auto& r=*static_cast<ReplayState*>(p);
 if(r.failed||r.next<1||r.next>r.n||r.open.size()>size_t(capacity))return 0;
 const Q& q=r.q[r.next-1];
 const int64_t h[]={1,r.next,int64_t(r.open.size()),q.t,q.b,q.a,r.N,r.start_j};
 std::copy(h,h+8,header);
 std::memcpy(account,&r.st,sizeof(State));
 for(size_t k=0;k<r.open.size();++k){
  const auto& a=r.open[k];const Q& f=r.q[a.f];
  const int64_t v[]={a.i,a.f,a.s,a.units,f.t,a.s?f.b:f.a,a.phase,a.order.ord,a.order.t,a.due,a.session_flatten,a.act7,a.act9,a.target,a.floor,a.hi,a.lo,a.peak_j,a.protect,a.hold_anchor};
  std::copy(v,v+20,pos+k*20);
 }
 return 1;
}
