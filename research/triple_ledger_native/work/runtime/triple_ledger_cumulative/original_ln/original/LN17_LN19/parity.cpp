#include "observer.hpp"
#include <iostream>
int main(int argc,char**argv){if(argc!=3)return 2;Forest f;f.read(argv[1]);int n=atoi(argv[2]);std::vector<float>x(n);double p[3];while(fread(x.data(),4,n,stdin)==size_t(n)){f.score(x.data(),p);if(f.cls==1){double v=1/(1+exp(-p[0]));fwrite(&v,8,1,stdout);}else fwrite(p+1,8,2,stdout);}return 0;}
