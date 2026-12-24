#include <iostream>
#include <fstream>
#include <cstdint>
int main(int argc,char**argv){if(argc!=2)return 2;std::ifstream f(argv[1],std::ios::binary);if(!f)return 3;uint64_t n=0,h=14695981039346656037ULL;char buf[65536];while(f){f.read(buf,sizeof(buf));auto q=f.gcount();n+=q;for(std::streamsize i=0;i<q;++i){h^=static_cast<unsigned char>(buf[i]);h*=1099511628211ULL;}}if(!f.eof())return 4;std::cout<<n<<" "<<h<<"\n";}
