// Causal native opportunity union: exact recovered broad producers, original live
// source publication and source-specific role features on a single ordinal clock.
// No historical decisions, no teacher, no source policy authority change.
#include "broad_frame.hpp"
#include "role_geometry.hpp"
#include <cstring>
#include <memory>
struct OriginalPublication {
 int64_t ordinal=-1, time=0;
 int32_t source_id=0, mask[2]{}, parent[2]{}, policy[32]{};
 float value[336]{}; uint8_t valid[336]{};
};
struct CombinedFrame {
 int64_t ordinal,time;
 Frame broad;
 array<Basis,2> role;
 // Current and previous are distinct: a past observation never stands in for
 // today's selected-route policy evaluation. Only exact live publications are current.
 const OriginalPublication* current;
 const OriginalPublication* prior;
};
using Consumer=void(*)(void*,const CombinedFrame&);
struct DiskRow {
 int64_t ordinal,time,prior_ordinal;
 int32_t broad_mask,clock_mask,has_original,prior_age,role_group,source_id;
 uint64_t geometry_hash;
};
static_assert(sizeof(DiskRow)==56);
struct Plane {
 DataPlane broad;
 RGeometry geom;
 const Q* tape;
 int64_t next=0,received=0;
 OriginalPublication last{};
 Consumer consumer=nullptr;void* ctx=nullptr;
 ofstream events,originals;
 uint64_t broad_count=0,original_count=0,overlap=0,union_count=0,prior_count=0;
 Plane(const Q* q,const string& projection,const string& path):broad(q),geom(q,projection),tape(q),events(path+".events",ios::binary),originals(path+".originals",ios::binary) {
  if(!events||!originals)throw runtime_error("source plane output");
 }
 void tick(const OriginalPublication* o){
  const auto d=next++;const auto q=tape[d];
  if(o&&(o->ordinal!=d||o->time!=q.t))throw runtime_error("publication frontier");
  bool b=broad.next(q);geom.advance();
  broad_count+=b;original_count+=o!=nullptr;overlap+=b&&o;
  if(last.ordinal>=0&&(q.t<last.time||q.t-last.time>TTL))last={};
  if(!b&&!o)return;
  auto f=broad.make(nullptr,false);array<Basis,2> basis{};
  geom.make(f.sources,f.primary,basis,geom.reason);
  const OriginalPublication* prior=last.ordinal>=0?&last:nullptr;
  CombinedFrame frame{d,q.t,move(f),move(basis),o,prior};
  if(consumer)consumer(ctx,frame);
  // Persist compact candidate identities and geometry checksums; full features
  // are available synchronously to the consumer, no population-sized matrix.
  uint64_t h=1469598103934665603ULL;
  auto mix=[&](const float* p,size_t n){for(size_t k=0;k<n;k++){uint32_t v;memcpy(&v,p+k,4);h^=v;h*=1099511628211ULL;}};
  mix(frame.broad.x.data(),DG);for(auto& s:frame.role)mix(s.data(),BW);
  DiskRow row{d,q.t,prior?prior->ordinal:-1,frame.broad.sources,frame.broad.primary,int(o!=nullptr),prior?int(q.t-prior->time):-1,geom.reason,o?o->source_id:0,h};
  events.write((const char*)&row,sizeof row);if(!events)throw runtime_error("event stream");
  ++union_count;prior_count+=prior!=nullptr;
  if(o){originals.write((const char*)o,sizeof(*o));if(!originals)throw runtime_error("publication stream");last=*o;}
 }
 void until(int64_t stop){if(stop<next||stop>received)throw runtime_error("invalid received frontier");while(next<stop)tick(nullptr);}
 void publish(OriginalPublication o){if(o.ordinal>=received)throw runtime_error("unreceived publication");until(o.ordinal);tick(&o);}
 void finish(int64_t stop){until(stop);events.flush();originals.flush();if(!events||!originals)throw runtime_error("flush");}
};
extern "C" {
void* plane_create(const Q* q,const char* projection,const char* path){try{return new Plane(q,projection,path);}catch(const exception&e){fprintf(stderr,"%s\n",e.what());return nullptr;}}
int plane_receive(void* p,int64_t stop){auto&v=*static_cast<Plane*>(p);if(stop<v.received)return 0;v.received=stop;return 1;}
int plane_advance(void*p,int64_t stop){try{static_cast<Plane*>(p)->until(stop);return 1;}catch(const exception&e){fprintf(stderr,"%s\n",e.what());return 0;}}
int plane_publish(void* p,int64_t d,int64_t t,int m,const int32_t*mask,const int32_t*parents,const int32_t*pol,const float*value,const uint8_t*valid){
 try{OriginalPublication o{};o.ordinal=d;o.time=t;o.source_id=m;copy_n(mask,2,o.mask);copy_n(parents,2,o.parent);copy_n(pol,32,o.policy);copy_n(value,336,o.value);copy_n(valid,336,o.valid);static_cast<Plane*>(p)->publish(o);return 1;}catch(const exception&e){fprintf(stderr,"%s\n",e.what());return 0;}
}
int plane_finish(void*p,int64_t stop,uint64_t*out){try{auto&v=*static_cast<Plane*>(p);v.finish(stop);uint64_t a[]={uint64_t(v.next),v.broad_count,v.original_count,v.overlap,v.union_count,v.prior_count};copy_n(a,6,out);return 1;}catch(const exception&e){fprintf(stderr,"%s\n",e.what());return 0;}}
void plane_free(void*p){delete static_cast<Plane*>(p);}
}
