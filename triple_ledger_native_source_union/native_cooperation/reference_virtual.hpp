#pragma once
struct VirtualBooks{
 struct Ticket{I issued;int grp;Q f,last;Pub pub;bool started=false,valid=true,have=false;double hi[2]{-1e30,-1e30},early[2]{-1e30,-1e30},lo[2]{},loEarly[2]{};};
 deque<Ticket> q;size_t censored=0,peak=0;
 void advance(Q z,Recip&r){for(auto&v:q){if(!v.started){v.started=true;v.f=v.last=z;if(z.t-v.issued>2000)v.valid=false;continue;}if(z.t-v.last.t>2000)v.valid=false;I t=z.t-v.f.t;if(t<=30000){for(int s=0;s<2;s++){double x=executable(s,v.f,z);v.lo[s]=min(v.lo[s],x);if(t<=15000){v.early[s]=max(v.early[s],x);v.loEarly[s]=min(v.loEarly[s],x);}if(v.last.t>=v.f.t+15000&&t<30000){v.hi[s]=max(v.hi[s],x);v.have=true;}}}v.last=z;}
  while(!q.empty()&&q.front().started&&z.t>q.front().f.t+30000){auto&v=q.front();if(v.valid&&v.have){EventEvidence p{v.issued,v.grp,v.pub,{}};for(int s=0;s<2;s++){p.target.ok[PBOOK][s][0]=p.target.ok[PBOOK][s][1]=true;p.target.v[PBOOK][s][0]=v.early[s]>=1.5;p.target.v[PBOOK][s][1]=v.hi[s]>=1.5;}r.publish(p,z.t,PBOOK);EventEvidence l{v.issued,v.grp,v.pub,{}};for(int s=0;s<2;s++){l.target.ok[LBOOK][s][0]=l.target.ok[LBOOK][s][1]=true;l.target.v[LBOOK][s][0]=v.loEarly[s]<-3;l.target.v[LBOOK][s][1]=v.lo[s]<-3&&v.hi[s]<1.5;}r.publish(l,z.t,LBOOK);}else ++censored;q.pop_front();}
 }
 void add(I t,int grp,const Pub&p){Ticket v{};v.issued=t;v.grp=grp;v.pub=p;q.push_back(v);peak=max(peak,q.size());}
};
