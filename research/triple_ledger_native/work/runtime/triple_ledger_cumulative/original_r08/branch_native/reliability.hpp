#pragma once
// Single matured common witness for both forecasts; convex combination shrunk toward 1/2.
struct PairMoment {
 double mass=0,mass2=0,aa=0,cc=0,ac=0;int64_t t=-1;
 void decay(int64_t now,double tau){if(t>=0){double d=std::exp(-double(std::max<int64_t>(0,now-t))/tau);mass*=d;mass2*=d*d;aa*=d;cc*=d;ac*=d;}t=now;}
 void add(double a,double c,int64_t now,double tau){decay(now,tau);mass+=1.;mass2+=1.;aa+=a*a;cc+=c*c;ac+=a*c;}
 double weight()const{double n=mass2?mass*mass/mass2:0.;double den=aa+cc-2*ac;double w=den>1e-12?std::clamp((cc-ac)/den,0.,1.):.5;return .5+(w-.5)*n/(n+64.);}
};
struct Reliability {
 static constexpr int C=3;using Clocks=std::array<PairMoment,3>;
 std::array<std::array<std::array<std::array<Clocks,C>,ACTIONS>,K>,2> cell{};
 static constexpr double tau[3]={120000.,1800000.,21600000.};
 void add(const Episode&e,const PathValues&y,const PathValues&a,const PathValues&b,int64_t now,double risk){
  for(int k=0;k<ACTIONS;++k)if(y.valid[k]){auto terms=[&](const PathValues&p){return std::array<double,C>{p.net[k],p.loss[k],p.net[k]-p.wait_net[k]+risk*(p.loss[k]-p.wait_loss[k])};};auto z=terms(y),x=terms(a),v=terms(b);for(int c=0;c<C;++c)for(int h=0;h<3;++h)cell[e.s][e.group][k][c][h].add(x[c]-z[c],v[c]-z[c],now,tau[h]);}
 }
 double weight(int side,int group,int action,int c,int64_t now){double w=0;for(int h=0;h<3;++h){auto&m=cell[side][group][action][c][h];m.decay(now,tau[h]);w+=m.weight();}return w/3.;}
};
