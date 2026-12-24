#pragma once
#include <fstream>
#include <string>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <stdexcept>
namespace op_sink {
inline bool operational(){const char*s=std::getenv("TL_OPERATIONAL_REPLAY");return s&&std::strcmp(s,"1")==0;}
inline bool witness(){const char*s=std::getenv("TL_OPERATIONAL_WITNESS");return s&&std::strcmp(s,"1")==0;}
inline uint64_t hash(uint64_t h,const char*p,size_t n){while(n--){h^=static_cast<unsigned char>(*p++);h*=1099511628211ULL;}return h;}
inline void report(const std::string&p,uint64_t count,uint64_t hash){if(!witness())return;std::ofstream f(p+".witness");f<<count<<" "<<hash<<"\n";if(!f)throw std::runtime_error("operational witness write");}
class ReceiptSink{
 std::string path;std::ofstream out;bool keep=!operational(),check=witness(),closed=false;uint64_t bytes=0,digest=14695981039346656037ULL;
public:
 ReceiptSink(const std::string&p,std::ios::openmode mode):path(p){if(keep)out.open(p,mode);}
 explicit operator bool()const{return !keep||bool(out);}
 ReceiptSink&write(const char*p,std::streamsize n){if(keep)out.write(p,n);else if(check){bytes+=n;digest=hash(digest,p,n);}return *this;}
 void close(){if(closed)return;if(keep)out.close();else if(check)report(path,bytes,digest);closed=true;}
 ~ReceiptSink(){if(!closed){try{close();}catch(...){std::terminate();}}}
};
}
