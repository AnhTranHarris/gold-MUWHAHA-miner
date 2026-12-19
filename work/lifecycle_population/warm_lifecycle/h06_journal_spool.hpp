// WU35 append-only journal: mutable suffix, immutable fixed-size disk blocks.
// The simulator is single-threaded per handle; event_mutex protects API calls.
#include <openssl/sha.h>
#include <unistd.h>
#include <fcntl.h>
#include <cerrno>
#include <cstdlib>
#include <type_traits>
#include <cstdio>
namespace wu35j {
constexpr size_t BLOCK=256;
template<class T> struct Snapshot {
 size_t sealed=0;
 std::array<uint8_t,32> digest{};
 std::vector<T> tail;
 template<class A> void wu27_state(A&a){
  a(sealed,digest,tail);
  if(sealed%BLOCK||tail.size()>size_t(INT32_MAX)-sealed||sealed>size_t(INT32_MAX))throw std::runtime_error("WU35 journal bounds");
  if(!sealed&&digest!=std::array<uint8_t,32>{})throw std::runtime_error("WU35 empty digest");
 }
 size_t size()const{return sealed+tail.size();}
};
template<class T> class Journal {
 static_assert(std::is_trivially_copyable_v<T>);
 const char* tag;
 size_t origin=0;  // first disk record available in this process: zero for ordinary run
 std::FILE* file=nullptr;
 Snapshot<T> s;
 void ensure(){
  if(file)return;
  const char* d=std::getenv("TL_WU35_JOURNAL_DIR");
  if(d&&*d){
   std::string name=std::string(d)+"/"+tag+".bin";
   int fd=::open(name.c_str(),O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);
   if(fd<0)throw std::runtime_error("WU35 cannot create exclusive journal "+name);
   file=fdopen(fd,"w+b");if(!file){::close(fd);throw std::runtime_error("WU35 fdopen");}
  }else file=std::tmpfile();
  if(!file)throw std::runtime_error("WU35 cannot create journal");
 }
 static void io(int fd,void*ptr,size_t bytes,off_t off,bool wr){
  auto*p=static_cast<unsigned char*>(ptr);
  while(bytes){ssize_t n=wr?::pwrite(fd,p,bytes,off) : ::pread(fd,p,bytes,off);
   if(n<0&&errno==EINTR)continue;if(n<=0)throw std::runtime_error("WU35 journal I/O");
   p+=n;off+=n;bytes-=n;
  }
 }
 static std::array<uint8_t,32> chain(const std::array<uint8_t,32>&d,const T*row){
  std::array<unsigned char,32+BLOCK*sizeof(T)> b{};
  std::copy(d.begin(),d.end(),b.begin());std::memcpy(b.data()+32,row,BLOCK*sizeof(T));
  std::array<uint8_t,32> result{};if(!SHA256(b.data(),b.size(),result.data()))throw std::runtime_error("WU35 digest");return result;
 }
 public:
 explicit Journal(const char*t):tag(t){}
 ~Journal(){if(file)std::fclose(file);}
 Journal(const Journal&x):tag(x.tag){if(x.size()||x.file)throw std::runtime_error("WU35 active journal clone prohibited");} Journal& operator=(const Journal&)=delete;
 size_t size()const{return s.size();}
 size_t sealed()const{return s.sealed;}
 size_t resident()const{return s.tail.size();}
 void push_back(const T&row){
  if(size()>=size_t(INT32_MAX))throw std::runtime_error("WU35 journal ordinal overflow");
  s.tail.push_back(row);
 }
 T& operator[](size_t i){
  if(i<s.sealed||i>=size())throw std::runtime_error("WU35 mutable index outside active suffix");
  return s.tail[i-s.sealed];
 }
 void seal(size_t safe){
  if(safe<s.sealed||safe>size())throw std::runtime_error("WU35 unsafe seal frontier");
  size_t count=((safe-s.sealed)/BLOCK)*BLOCK;
  if(!count)return;
  ensure();
  for(size_t j=0;j<count;j+=BLOCK){
   auto* rows=s.tail.data()+j;
   auto next=chain(s.digest,rows);
   io(fileno(file),rows,BLOCK*sizeof(T),off_t(s.sealed-origin+j)*sizeof(T),true);
   s.digest=next;
  }
  s.sealed+=count;s.tail.erase(s.tail.begin(),s.tail.begin()+count);
 }
 void sync(){if(file&&::fdatasync(fileno(file)))throw std::runtime_error("WU35 journal durability");}
 Snapshot<T> state()const{return s;}
 void restore(Snapshot<T>&&x){
  // Existing live handle has its own already-verified identical prefix.
  if(size()){
   if(x.sealed!=s.sealed||x.digest!=s.digest||x.size()!=size())throw std::runtime_error("WU35 incompatible existing journal");
  }else{if(file)throw std::runtime_error("WU35 nonempty file");origin=x.sealed;}
  s=std::move(x);
 }
 void read(size_t begin,size_t n,T*out)const{
  if(begin<origin||begin>size()||n>size()-begin||(!out&&n))throw std::runtime_error("WU35 journal read domain");
  size_t first=begin<s.sealed?std::min(n,s.sealed-begin):0;
  if(first){if(!file)throw std::runtime_error("WU35 missing prefix");io(fileno(file),out,first*sizeof(T),off_t(begin-origin)*sizeof(T),false);}
  if(n>first)std::memcpy(out+first,s.tail.data()+begin+first-s.sealed,(n-first)*sizeof(T));
 }
 // Engineering comparison with WU34 only; never called during quote processing.
 std::vector<T> full()const{std::vector<T> out(size());read(0,out.size(),out.data());return out;}
};
}
