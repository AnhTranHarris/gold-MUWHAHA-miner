// Link the unchanged original 4A scanner. Only bound its read frontier.
#include "original_h06r_dependencies/HybridGate_H06R_CYCLE4A_APEEG_GRID_DIAGNOSTIC_20261128/grid.cpp"
extern "C" int observed_grid(void*p,int fill,int8_t side,int frontier,float*x,int32_t*off,int8_t*g){
 auto&e=*static_cast<Engine*>(p);int saved=e.n;
 if(fill<0||frontier<=fill||frontier>=saved)return 0;
 int32_t ref=frontier-fill,dummy=0;
 e.n=frontier+1;scan(p,&fill,&side,&ref,1,x,off,g,&dummy,&dummy,0);e.n=saved;
 return 1;
}
