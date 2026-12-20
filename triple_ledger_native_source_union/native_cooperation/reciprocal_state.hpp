#pragma once
constexpr int ABOOK=0,PBOOK=1,LBOOK=2;
struct Pub{float v[3][2][2]{};bool ok[3][2][2]{};};
struct Moment{double n=0,x=0,y=0,xx=0,xy=0;
 void add(double a,double b,int s){n+=s;x+=s*a;y+=s*b;xx+=s*a*a;xy+=s*a*b;if(n<.5)*this={};}
 pair<double,double> forecast(double a)const{if(n<3)return {0,0};double m=x/n,z=y/n,c=xy/n-m*z,var=max(0.,xx/n-m*m);double slope=c/(var+.025);return {clip(z+clip(slope,-2,2)*(a-m),0,1),n/(n+12.)};}
};
struct Peer{float val[3][3][2][2]{};bool ok[3][3][2][2]{};};
struct EventEvidence{I issued;int grp;Pub prior,target;};
struct Recip{
 // recipient, teacher, context, recipient-side, recipient-horizon, teacher-side, teacher-horizon.
 Moment a[3][3][5][2][2][2][2]{};deque<EventEvidence> active;
 double ownSum[5][2]{},ownN[5][2]{};size_t delivered[3][3]{},expired=0,peak=0;size_t maturity[3]{};
 void apply(const EventEvidence&e,int sign){
  for(int r=0;r<3;r++)for(int s=0;s<2;s++)for(int h=0;h<2;h++)if(e.target.ok[r][s][h]){
   double y=e.target.v[r][s][h];if(r==ABOOK&&h==1)for(int g:{0,e.grp+1}){ownSum[g][s]+=sign*y;ownN[g][s]+=sign;}
   for(int t=0;t<3;t++)if(t!=r)for(int u=0;u<2;u++)for(int k=0;k<2;k++)if(e.prior.ok[t][u][k]){for(int g:{0,e.grp+1})a[r][t][g][s][h][u][k].add(e.prior.v[t][u][k],y,sign);if(sign>0)++delivered[t][r];}
  }
 }
 void expire(I now){while(!active.empty()&&active.front().issued<now-TTL){apply(active.front(),-1);active.pop_front();++expired;}}
 void publish(EventEvidence e,I now,int r){if(e.issued<now-TTL)return;apply(e,1);++maturity[r];auto it=upper_bound(active.begin(),active.end(),e.issued,[](I v,const EventEvidence&x){return v<x.issued;});active.insert(it,move(e));peak=max(peak,active.size());}
 pair<double,bool> actual(int g,int s)const{double n=ownN[0][s]+ownN[g+1][s],z=ownSum[0][s]+ownSum[g+1][s];return {n?(z+1)/(n+2):.5,n>0};}
 Peer infer(const Pub&p,int g)const{Peer v;for(int r=0;r<3;r++)for(int t=0;t<3;t++)if(t!=r)for(int s=0;s<2;s++)for(int h=0;h<2;h++){double sum=0,n=0;for(int u=0;u<2;u++)for(int k=0;k<2;k++)if(p.ok[t][u][k])for(int c:{0,g+1}){auto [z,w]=a[r][t][c][s][h][u][k].forecast(p.v[t][u][k]);sum+=z*w;n+=w;}
   if(n>0){v.val[r][t][s][h]=sum/n;v.ok[r][t][s][h]=true;}
  }return v;}
};
