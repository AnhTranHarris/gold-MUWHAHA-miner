#define main scanner_main
#include "kernel.cpp"
#undef main
int main(){Market a,b;I t=1000000;for(int i=0;i<300;i++)a.push(t+i*100,((i/50)%2?100-i%50:i%50)*2,20);I g=t+400000; a.push(g,45,20);b.push(g,45,20);float x[B],y[B];a.feat(g,x);b.feat(g,y);for(int j=0;j<B;j++)if(x[j]!=y[j]||!std::isfinite(x[j])){fprintf(stderr,"reset mismatch %d %.9g %.9g\n",j,x[j],y[j]);return 1;}for(int i=1;i<=100;i++){a.push(g+i*250,45+sin(i*.3)*50,20);b.push(g+i*250,45+sin(i*.3)*50,20);a.feat(g+i*250,x);b.feat(g+i*250,y);for(int j=0;j<B;j++)if(x[j]!=y[j]||!std::isfinite(x[j]))return 2;}printf("101 rows, %d features: gap reset equals fresh state\n",B);}
