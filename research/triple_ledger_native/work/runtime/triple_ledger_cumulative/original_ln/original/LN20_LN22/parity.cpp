#define main micro_main
#include "micro.cpp"
#undef main
int main(int argc,char**argv){if(argc<2)return 2;Graph base;base.read(argv[1]);float x[754],v[72];double p[3],q[3];if(argc==2){while(fread(x,4,754,stdin)==754){base.score(x,p);fwrite(p+1,8,2,stdout);}}else{MicroModel m;m.read(argv[2]);while(fread(x,4,754,stdin)==754&&fread(v,4,72,stdin)==72){base.score(x,p);m.score(v,p,q);fwrite(q+1,8,2,stdout);}}}
