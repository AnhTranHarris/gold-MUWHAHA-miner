#include "forest.hpp"
#include <iostream>
#include <iomanip>
int main(int argc,char**argv){if(argc!=3)return 2;Forest43 f;f.load(argv[1]);int n=std::stoi(argv[2]);std::vector<float>x(n);std::cout<<std::setprecision(17);while(std::cin.read(reinterpret_cast<char*>(x.data()),n*sizeof(float)))std::cout<<f.predict(x.data())<<'\n';return std::cin.eof()?0:3;}
