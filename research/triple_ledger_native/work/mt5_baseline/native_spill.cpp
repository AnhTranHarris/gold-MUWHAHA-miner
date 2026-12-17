// Storage-only C++ allocation interposition for the unchanged native engine.
// Preserve allocation address stability, alignment, data bytes and lifetimes.
// Restrict spill to the original engine's operator-new callers; other libraries
// receive ordinary libc allocation. No modification to model or entry logic.
#include <new>
#include <atomic>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <cstddef>
#include <climits>
#include <dlfcn.h>
#include <pthread.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/statvfs.h>
#include <linux/falloc.h>
#include <cerrno>

namespace {
constexpr size_t A=alignof(std::max_align_t), PAGE=4096, CHUNK=32ULL<<20;
constexpr uint64_t MAGIC=0x7350494c4c534146ULL;
struct Free {size_t off,len; Free* next;};
struct Chunk {char* base; size_t len,live; off_t offset; Free* free; Chunk* next;};
struct alignas(std::max_align_t) Head {uint64_t magic; size_t bytes;};
static_assert(sizeof(Head)%A==0);
pthread_mutex_t mu=PTHREAD_MUTEX_INITIALIZER;
std::atomic<uintptr_t> lo{UINTPTR_MAX},hi{0};
Chunk* chunks=nullptr;Chunk* spare=nullptr;int fd=-1;off_t next_offset=0;
size_t mapped=0,peak=0,active=0,calls=0,freed=0,failed=0;
size_t threshold=4096,reserve_bytes=2ULL<<30,max_spill=2560ULL<<20,cap_fallback=0;
thread_local bool capped=false;
const char* path=nullptr;
pthread_once_t init_flag=PTHREAD_ONCE_INIT;
size_t round_up(size_t n,size_t a){if(n>SIZE_MAX-(a-1))return 0;return (n+a-1)/a*a;}
void init(){
 path=std::getenv("TL_SPILL_DIR");
 const char* p=std::getenv("TL_SPILL_MIN_BYTES");if(p){auto n=std::strtoull(p,nullptr,10);if(n>=1024)threshold=n;}
 p=std::getenv("TL_SPILL_MAX_BYTES");if(p){auto n=std::strtoull(p,nullptr,10);if(n>=CHUNK)max_spill=n;}
 p=std::getenv("TL_SPILL_RESERVE_BYTES");if(p){auto n=std::strtoull(p,nullptr,10);if(n>=128ULL<<20)reserve_bytes=n;}
}
bool engine(void* caller,size_t n){
 if(n<1024)return false;
 pthread_once(&init_flag,init);
 if(!path||!*path||n<threshold)return false;
 Dl_info i{};return dladdr(caller,&i)&&i.dli_fname&&std::strstr(i.dli_fname,"engine_mt5_baseline.so");
}
Free* node(size_t o,size_t n,Free* next){
 auto* p=static_cast<Free*>(std::malloc(sizeof(Free)));if(!p)return nullptr;
 *p={o,n,next};return p;
}
bool open_file(){
 if(fd>=0)return true;char name[4096];
 int n=std::snprintf(name,sizeof(name),"%s/tl-spill-XXXXXX",path);
 if(n<=0||size_t(n)>=sizeof(name))return false;
 fd=mkstemp(name);if(fd<0)return false;
 if(unlink(name)){close(fd);fd=-1;return false;}return true;
}
Chunk* make(size_t bytes){
 size_t cap=round_up(bytes>CHUNK?bytes:CHUNK,PAGE);
 if(!cap||cap>static_cast<size_t>(LLONG_MAX)||next_offset>LLONG_MAX-static_cast<off_t>(cap))return nullptr;
 if(cap>max_spill||mapped>max_spill-cap){capped=true;return nullptr;}
 if(!open_file())return nullptr;
 struct statvfs st{};if(fstatvfs(fd,&st))return nullptr;
 unsigned long long avail=static_cast<unsigned long long>(st.f_bavail)*st.f_frsize;
 if(avail<reserve_bytes||cap>avail-reserve_bytes)return nullptr;
 Chunk* c=static_cast<Chunk*>(std::malloc(sizeof(Chunk)));
 Free* f=node(0,cap,nullptr);if(!c||!f){std::free(c);std::free(f);return nullptr;}
 off_t o=next_offset;
 int err=posix_fallocate(fd,o,cap);if(err){std::free(c);std::free(f);return nullptr;}
 void* p=mmap(nullptr,cap,PROT_READ|PROT_WRITE,MAP_SHARED,fd,o);
 if(p==MAP_FAILED){fallocate(fd,FALLOC_FL_PUNCH_HOLE|FALLOC_FL_KEEP_SIZE,o,cap);std::free(c);std::free(f);return nullptr;}
 next_offset+=cap;*c={static_cast<char*>(p),cap,0,o,f,chunks};chunks=c;
 uintptr_t a=reinterpret_cast<uintptr_t>(p);
 if(a<lo.load(std::memory_order_relaxed))lo.store(a,std::memory_order_release);
 if(a+cap>hi.load(std::memory_order_relaxed))hi.store(a+cap,std::memory_order_release);
 mapped+=cap;if(mapped>peak)peak=mapped;return c;
}
void release(Chunk* c){
 Chunk** p=&chunks;while(*p&&*p!=c)p=&(*p)->next;if(!*p)return;
 *p=c->next;munmap(c->base,c->len);
 // The extent is dead; reclaim physical storage. The logical file is sparse.
 fallocate(fd,FALLOC_FL_PUNCH_HOLE|FALLOC_FL_KEEP_SIZE,c->offset,c->len);
 mapped-=c->len;while(c->free){Free* f=c->free;c->free=f->next;std::free(f);}std::free(c);
}
void* spill(size_t n){
 if(n>SIZE_MAX-sizeof(Head))return nullptr;
 size_t need=round_up(n+sizeof(Head),A);if(!need)return nullptr;
 capped=false;pthread_mutex_lock(&mu);
 Chunk* best=nullptr;Free** where=nullptr;size_t fit=SIZE_MAX;
 // First suitable chunk, best-fit among its blocks; reuse freed scratch.
 for(Chunk* c=chunks;c&&!best;c=c->next){
  for(Free** q=&c->free;*q;q=&(*q)->next)if((*q)->len>=need&&(*q)->len<fit){best=c;where=q;fit=(*q)->len;}
 }
 if(!best){best=make(need);if(best)where=&best->free;}
 if(!best){if(capped)++cap_fallback;else ++failed;pthread_mutex_unlock(&mu);return nullptr;}
 Free* f=*where;size_t off=f->off;
 if(f->len==need){*where=f->next;std::free(f);}else{f->off+=need;f->len-=need;}
 if(best==spare)spare=nullptr;
 Head* h=reinterpret_cast<Head*>(best->base+off);h->magic=MAGIC;h->bytes=need;
 ++best->live;active+=need;++calls;
 if(calls%10000==0)std::fprintf(stderr,"TL_SPILL calls=%zu mapped=%zu live=%zu peak=%zu\n",calls,mapped,active,peak);
 pthread_mutex_unlock(&mu);return h+1;
}
bool unspill(void* p) noexcept {
 if(!p)return true;auto a=reinterpret_cast<uintptr_t>(p);
 if(a<lo.load(std::memory_order_acquire)||a>=hi.load(std::memory_order_acquire))return false;
 pthread_mutex_lock(&mu);
 Chunk* c=chunks;while(c&&(a<reinterpret_cast<uintptr_t>(c->base)||a>=reinterpret_cast<uintptr_t>(c->base)+c->len))c=c->next;
 if(!c){pthread_mutex_unlock(&mu);return false;}
 Head* h=reinterpret_cast<Head*>(p)-1;
 if(h->magic!=MAGIC||h->bytes<sizeof(Head)||h->bytes>c->len||!c->live){std::fprintf(stderr,"TL_SPILL invalid delete\n");std::abort();}
 size_t off=reinterpret_cast<char*>(h)-c->base,n=h->bytes;h->magic=0;
 Free** q=&c->free;Free* prev=nullptr;while(*q&&(*q)->off<off){prev=*q;q=&(*q)->next;}
 Free* next=*q;
 if(prev&&prev->off+prev->len==off){prev->len+=n;if(next&&prev->off+prev->len==next->off){prev->len+=next->len;prev->next=next->next;std::free(next);}}
 else if(next&&off+n==next->off){next->off=off;next->len+=n;}
 else {Free* f=node(off,n,next);if(!f)std::abort();*q=f;}
 --c->live;active-=n;++freed;
 if(!c->live){
  if(!spare)spare=c;
  else if(c!=spare)release(c);
 }
 pthread_mutex_unlock(&mu);return true;
}
void* alloc(size_t n,void* caller){
 if(!n)n=1;
 if(engine(caller,n)){
  if(void* p=spill(n))return p;
  // Failure is explicit rather than silently overflowing RAM/storage.
  if(!capped)throw std::bad_alloc();
 }
 for(;;){if(void* p=std::malloc(n))return p;auto h=std::get_new_handler();if(!h)throw std::bad_alloc();h();}
}
void dispose(void* p) noexcept{if(p&&!unspill(p))std::free(p);}
}
void* operator new(size_t n){return alloc(n,__builtin_return_address(0));}
void* operator new[](size_t n){return alloc(n,__builtin_return_address(0));}
void* operator new(size_t n,const std::nothrow_t&)noexcept{try{return alloc(n,__builtin_return_address(0));}catch(...){return nullptr;}}
void* operator new[](size_t n,const std::nothrow_t&)noexcept{try{return alloc(n,__builtin_return_address(0));}catch(...){return nullptr;}}
void operator delete(void* p)noexcept{dispose(p);}
void operator delete[](void* p)noexcept{dispose(p);}
void operator delete(void* p,size_t)noexcept{dispose(p);}
void operator delete[](void* p,size_t)noexcept{dispose(p);}
void operator delete(void* p,const std::nothrow_t&)noexcept{dispose(p);}
void operator delete[](void* p,const std::nothrow_t&)noexcept{dispose(p);}
__attribute__((destructor)) static void report(){
 if(calls||failed||cap_fallback)std::fprintf(stderr,"TL_SPILL FINAL calls=%zu freed=%zu mapped=%zu active=%zu peak=%zu failed=%zu cap_fallback=%zu\n",calls,freed,mapped,active,peak,failed,cap_fallback);
}
