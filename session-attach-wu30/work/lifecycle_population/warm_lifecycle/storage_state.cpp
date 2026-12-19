// Canonical compressed file streaming: no giant memory blob and no raw quotes.
#include <zlib.h>
namespace wu27 {
template<class T>struct numeric_array:std::false_type{};
template<class T,size_t N>struct numeric_array<std::array<T,N>>:std::bool_constant<std::is_arithmetic_v<T>&&!std::is_same_v<T,bool>>{};
template<class T,size_t N>struct numeric_array<T[N]>:std::bool_constant<std::is_arithmetic_v<T>&&!std::is_same_v<T,bool>>{};
template<class T>struct numeric_vector:std::false_type{};
template<class T,class A>struct numeric_vector<std::vector<T,A>>:std::bool_constant<std::is_arithmetic_v<T>&&!std::is_same_v<T,bool>>{};
template<bool Read>struct DiskArchive{
 static constexpr bool reading=Read;
 static constexpr uint64_t LIMIT=8ULL*1024*1024*1024;
 size_t max_slots,frontier;uint64_t bytes=0;gzFile file=nullptr;
 std::vector<uint8_t> buffer=std::vector<uint8_t>(1<<20);size_t pos=0,used=0;
 DiskArchive(const char*path,size_t slots,size_t end):max_slots(slots),frontier(end){uint16_t one=1;if(*reinterpret_cast<uint8_t*>(&one)!=1||!path)throw std::runtime_error("wire ABI");file=gzopen(path,Read?"rb":"wb1");if(!file)throw std::runtime_error("open storage");gzbuffer(file,1<<20);}
 DiskArchive(const DiskArchive&)=delete;DiskArchive&operator=(const DiskArchive&)=delete;
 ~DiskArchive(){if(file)gzclose(file);}
 void flush(){if constexpr(!Read){if(pos&&gzwrite(file,buffer.data(),unsigned(pos))!=int(pos))throw std::runtime_error("storage write");pos=0;}}
 void block(uint8_t*p,size_t n){if(n>LIMIT-bytes)throw std::runtime_error("storage byte bound");bytes+=n;
  while(n){if constexpr(Read){if(pos==used){int k=gzread(file,buffer.data(),unsigned(buffer.size()));if(k<=0)throw std::runtime_error("storage truncated");used=size_t(k);pos=0;}size_t k=std::min(n,used-pos);std::memcpy(p,buffer.data()+pos,k);p+=k;pos+=k;n-=k;}
   else{auto k=std::min(n,buffer.size()-pos);std::memcpy(buffer.data()+pos,p,k);pos+=k;p+=k;n-=k;if(pos==buffer.size())flush();}}
 }
 size_t count(size_t n){uint64_t x=n;item(x);if(x>100000000ULL)throw std::runtime_error("storage collection bound");return size_t(x);}
 template<class T>void item(T&t){
  if constexpr(std::is_same_v<T,bool>){uint8_t b=t?1:0;block(&b,1);if(b>1)throw std::runtime_error("boolean value");if constexpr(Read)t=b!=0;}
  else if constexpr(std::is_arithmetic_v<T>){block(reinterpret_cast<uint8_t*>(&t),sizeof(t));}
  else if constexpr(numeric_array<T>::value){block(reinterpret_cast<uint8_t*>(&t),sizeof(t));}
  else if constexpr(numeric_vector<T>::value){using V=typename T::value_type;auto n=count(t.size());if(n>(LIMIT-bytes)/sizeof(V))throw std::runtime_error("vector bytes");if constexpr(Read)t.resize(n);if(n)block(reinterpret_cast<uint8_t*>(t.data()),n*sizeof(V));}
  else fields(*this,t);
 }
 template<class...T>void operator()(T&...t){(item(t),...);}
 void finish(){if constexpr(Read){if(pos!=used||gzgetc(file)!=-1||!gzeof(file))throw std::runtime_error("storage suffix");}else flush();if(gzclose(file)!=Z_OK){file=nullptr;throw std::runtime_error("storage close");}file=nullptr;}
};
}
namespace wu30 {
struct Head{
 uint64_t magic=0x3033564f41544cULL;uint32_t version=1;int64_t next=-1,utc=-1,bid=0,ask=0,slots=0;
 template<class A>void wu27_state(A&a){a(magic,version,next,utc,bid,ask,slots);if(magic!=0x3033564f41544cULL||version!=1||next<1||next!=int64_t(a.frontier)||ask<bid||slots!=int64_t(a.max_slots))throw std::runtime_error("storage header");}
};
struct Owned {Head head;hgaovl::Connection source;hg3::Framework::WU30Lanes lanes;};
inline std::unique_ptr<Owned> read(const char*path,size_t cap,size_t end,uint64_t*out_bytes){
 if(cap>100000000ULL||end<1||end>100000000ULL)throw std::runtime_error("storage scope");
 auto s=std::make_unique<Owned>();wu27::DiskArchive<true>a(path,cap,end);a(s->head);s->source.wu30_storage(a);for(auto&x:s->lanes)a(x);a.finish();if(out_bytes)*out_bytes=a.bytes;return s;
}
inline void stats(const Head&h,const hgaovl::Connection&c,uint64_t bytes,int64_t*out){if(!out)return;auto counts=c.wu30_counts();out[0]=h.next;out[1]=h.slots;out[2]=bytes;std::copy(counts.begin(),counts.end(),out+3);}
}
extern "C" int hg_wu30_storage_export(void*p,const char*path,int64_t*out){try{if(!p)return 0;std::lock_guard<std::mutex>lock(event_mutex);auto&r=*static_cast<ReplayState*>(p);if(r.failed||r.finalized||r.next<1||r.next>r.n)return 0;auto&q=r.q[r.next-1];wu30::Head h;h.next=r.next;h.utc=q.t;h.bid=q.b;h.ask=q.a;h.slots=r.N;wu27::DiskArchive<false>a(path,h.slots,h.next);a(h);auto&c=r.reciprocal.aovl();c.wu30_storage(a);r.reciprocal.wu30_write_lanes(a);a.finish();wu30::stats(h,c,a.bytes,out);return 1;}catch(...){return 0;}}
extern "C" int hg_wu30_storage_verify(const char*path,const char*copy,uint64_t cap,uint64_t end,int64_t*out){try{uint64_t bytes=0;auto s=wu30::read(path,cap,end,&bytes);wu27::DiskArchive<false>a(copy,cap,end);a(s->head);s->source.wu30_storage(a);for(auto&x:s->lanes)a(x);a.finish();if(a.bytes!=bytes)return 0;wu30::stats(s->head,s->source,bytes,out);return 1;}catch(...){return 0;}}
extern "C" int hg_wu30_storage_restore(void*p,const char*path){try{if(!p)return 0;std::lock_guard<std::mutex>lock(event_mutex);auto&r=*static_cast<ReplayState*>(p);if(r.failed||r.finalized||r.next<1||r.next>r.n)return 0;auto s=wu30::read(path,r.N,r.next,nullptr);auto&q=r.q[r.next-1];auto&c=r.reciprocal.aovl();if(s->head.utc!=q.t||s->head.bid!=q.b||s->head.ask!=q.a||!c.wu30_matches(s->source))return 0;c.wu30_apply(std::move(s->source),r.q,r.next);r.reciprocal.wu30_apply_lanes(std::move(s->lanes));return 1;}catch(...){return 0;}}
