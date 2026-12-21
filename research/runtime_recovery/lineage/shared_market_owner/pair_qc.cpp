#include "../reciprocal/clean_geometry.hpp"
#include "../native_trailing/shared_hft.hpp"
#include <cstring>
int main(int argc,char**argv){
 if(argc!=5)return 2;Tape t(argv[1]);const Q*q=t.q+stoll(argv[2]);int j=0;
 // Select a contiguous received interval; only the position identities are a
 // contrived QC schedule. Real quotes and frozen HFT model are unchanged.
 for(int i=0;i<100000;i++){if(q[i+100].t-q[i].t>=26000)continue;bool ok=true;for(int k=i+1;k<=i+100;k++)ok&=q[k].t-q[k-1].t<=2000;if(ok){j=i;break;}}
 q+=j;string model=argv[3],out=argv[4];UniqueHft primary(q,model,out+".sharedA",nullptr,9),secondary(q,model,out+".sharedB",&primary,9);
 UniqueHft refA(q,model,out+".refA",nullptr,9),refB(q,model,out+".refB",nullptr,9);
 int checks=0;for(int i=0;i<=100;i++){
  int fA=-1,fB=-1,sA=0,sB=0,idA=-1,idB=-1;
  if(i>=2&&i<30){fA=1;idA=2;}else if(i>=30&&i<65){fA=29;sA=1;idA=5;}else if(i>=80){fA=79;idA=6;}
  if(i>=2&&i<50){fB=1;idB=2;}else if(i>=50&&i<80){fB=49;sB=1;idB=7;}else if(i>=80){fB=79;idB=6;}
  primary.advance(i,fA,sA,idA);secondary.advance(i,fB,sB,idB);refA.advance(i,fA,sA,idA);refB.advance(i,fB,sB,idB);
  for(auto pair:{pair<UniqueHft*,UniqueHft*>{&primary,&refA},{&secondary,&refB}}){
   auto&a=*pair.first;auto&b=*pair.second;if(a.eligible!=b.eligible)throw runtime_error("eligibility");
   if(!a.eligible)continue;
   if(memcmp(a.frame,b.frame,sizeof a.frame)||a.path->hi!=b.path->hi||a.path->lo!=b.path->lo)throw runtime_error("divergent path");
   checks+=96;
   for(int type:{7,9}){HftMenu x{},y{};int xa=UniqueHft::select(&a,type,a.ord,a.fill,a.side,i,&x),xb=UniqueHft::select(&b,type,b.ord,b.fill,b.side,i,&y);if(xa!=xb||(xa>0&&memcmp(&x,&y,sizeof x)))throw runtime_error("divergent menu");}
  }
 }
 if(!secondary.path_reuse||!secondary.path_evals)throw runtime_error("both modes required");
 cout<<"paired_divergence_fields="<<checks<<" common_paths="<<secondary.path_reuse<<" independent_paths="<<secondary.path_evals<<"\n";
}
