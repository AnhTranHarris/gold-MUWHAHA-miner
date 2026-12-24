#pragma once
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <unordered_map>
#include <stdexcept>
#include <type_traits>
#include <utility>
#include <cstdint>
#include <algorithm>
// Absolute ordinals are stable even when resident rows expire. Storage has
// no historical fallback: operational accesses to retired indices fail.
namespace tl_rolling {
constexpr int64_t ttl=120000;
constexpr int64_t quote_limit=1200;
constexpr int64_t normal_quote_benchmark=550;
// Include current received quote in the 1200, and retain an exact 120000ms boundary.
// No wall time or order count is involved.
inline bool retained(int64_t now,int64_t at,int64_t received,int64_t origin){
 return at<=now&&origin<=received&&now-at<=ttl&&received-origin<quote_limit;
}
inline bool expired(int64_t now,int64_t at,int64_t received,int64_t origin){
 return now-at>ttl||received-origin>=quote_limit;
}

inline bool operational(){const char*v=std::getenv("TL_OPERATIONAL_REPLAY");return v&&std::strcmp(v,"1")==0;}
inline bool witness(){const char*v=std::getenv("TL_OPERATIONAL_WITNESS");return v&&std::strcmp(v,"1")==0;}
inline uint64_t receipt_hash(uint64_t h,const void*p,size_t n){const auto* b=static_cast<const unsigned char*>(p);while(n--){h^=*b++;h*=1099511628211ULL;}return h;}

template<class T> class Book {
 std::deque<T> data; size_t first_=0;
public:
 size_t first_index()const{return first_;}
 size_t size()const{return first_+data.size();} // next absolute ordinal
 size_t resident()const{return data.size();}
 T& at(size_t i){if(i<first_||i>=size())throw std::out_of_range("expired ledger ordinal");return data[i-first_];}
 const T& at(size_t i)const{if(i<first_||i>=size())throw std::out_of_range("expired ledger ordinal");return data[i-first_];}
 T& operator[](size_t i){return at(i);}
 const T& operator[](size_t i)const{return at(i);}
 void push_back(const T&v){data.push_back(v);}
 void pop_front(){if(data.empty())throw std::logic_error("empty ledger");data.pop_front();++first_;}
};
class Ids{
 size_t limit=0;std::unordered_map<size_t,int64_t> live;
public:
 struct Proxy{Ids& self;size_t id;operator int64_t()const{return static_cast<const Ids&>(self)[id];}void operator=(int64_t i){if(id>=self.limit)throw std::out_of_range("ledger id");if(i<0)self.live.erase(id);else self.live[id]=i;}};
 size_t size()const{return limit;}
 size_t resident()const{return live.size();}
 void assign(size_t n,int64_t z){if(z!=-1)throw std::logic_error("id default");limit=n;live.clear();}
 void resize(size_t n,int64_t z){if(z!=-1||n<limit)throw std::logic_error("id resize");limit=n;}
 int64_t operator[](size_t i)const{auto it=live.find(i);return it==live.end()?-1:it->second;}
 Proxy operator[](size_t i){return {*this,i};}
 void erase(size_t i){live.erase(i);}
};
// Reporting sink only. No inference API reads this file. The only live read
// allowed is a late broker settlement patch to its own archived order.
template<class T> class Audit {
 static_assert(std::is_trivially_copyable<T>::value,"binary report row");
 mutable FILE* fp=nullptr;size_t count=0;bool keep=!operational();
 void ensure(){if(!fp&&!(fp=std::tmpfile()))throw std::runtime_error("ledger report spool");}
 void seek(size_t i)const{if(!keep)throw std::logic_error("operational archive read forbidden");if(!fp||i>=count||::fseeko(fp,off_t(i)*sizeof(T),SEEK_SET))throw std::runtime_error("ledger report seek");}
public:
 Audit()=default;
 Audit(const Audit&o):keep(o.keep){if(!keep){count=o.count;return;}for(size_t i=0;i<o.count;++i)append(o.read(i));}
 Audit& operator=(const Audit&o){if(this!=&o){Audit t(o);std::swap(fp,t.fp);std::swap(count,t.count);std::swap(keep,t.keep);}return *this;}
 Audit(Audit&&o)noexcept:fp(std::exchange(o.fp,nullptr)),count(std::exchange(o.count,0)),keep(o.keep){}
 ~Audit(){if(fp)std::fclose(fp);}
 size_t size()const{return count;}
 bool retaining()const{return keep;}
 void append(const T&v){if(!keep){++count;return;}ensure();if(::fseeko(fp,0,SEEK_END)||std::fwrite(&v,sizeof(T),1,fp)!=1)throw std::runtime_error("ledger report write");++count;}
 T read(size_t i)const{seek(i);T v{};if(std::fread(&v,sizeof(T),1,fp)!=1)throw std::runtime_error("ledger report read");return v;}
 void patch(size_t i,const T&v){seek(i);if(std::fwrite(&v,sizeof(T),1,fp)!=1)throw std::runtime_error("ledger report patch");}
};
}
