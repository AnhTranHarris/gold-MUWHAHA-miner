#define main innov_main
#include "innov.cpp"
#undef main
int main(int argc,char**argv){if(argc!=3)return 2;std::string kind=argv[1];if(kind=="forecast"){Forecast f;f.read(argv[2]);float x[72],p[4];while(fread(x,4,72,stdin)==72){f.score(x,p);fwrite(p,4,4,stdout);}}else{Residual f;f.read(argv[2]);float x[58],v[2];double p[3],q[3];while(fread(x,4,58,stdin)==58&&fread(v,4,2,stdin)==2){p[1]=v[0];p[2]=v[1];p[0]=1-p[1]-p[2];f.score(x,p,q);fwrite(q+1,8,2,stdout);}}return 0;}
