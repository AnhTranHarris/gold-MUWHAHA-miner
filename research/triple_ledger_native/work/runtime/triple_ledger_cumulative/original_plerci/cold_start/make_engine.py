from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'plerci_release/stream_release.cpp').read_text()
# Add overlapping observed quote regimes. No changes to original policy, timers or execution semantics.
f='''
static void regime(const Q*q,int j,int s,double*out){
 const int w[]={7000,30000,120000};
 for(int k=0;k<3;k++){
  int l=j; double move=0,spread=q[j].a-q[j].b; int64_t gap=0;
  while(l>0 && q[l-1].t>=q[j].t-w[k]){move+=std::abs((int64_t(q[l].a)+q[l].b-q[l-1].a-q[l-1].b)*.005);gap=std::max(gap,q[l].t-q[l-1].t);--l;spread+=q[l].a-q[l].b;}
  double d=(int64_t(q[j].a)+q[j].b-q[l].a-q[l].b)*.005*(s?-1:1);
  out[5*k]=d;out[5*k+1]=move?d/move:0;out[5*k+2]=gap*.001;out[5*k+3]=(j-l)*1000.0/std::max<int64_t>(1,q[j].t-q[l].t);out[5*k+4]=spread/(100.*(j-l+1));
 }
}
extern "C" void regime_batch(const Q*q,const int32_t*j,const int8_t*s,int n,double*out){for(int i=0;i<n;i++)regime(q,j[i],s[i],out+15*i);}
// Source snapshots: no post-anchor observations in features. Source exit is used solely for offline labels in Python.
extern "C" void source_snapshot(const Q*q,const int32_t*f,const int32_t*j,const int8_t*s,int n,double*out){for(int i=0;i<n;i++){
 double*x=out+24*i;int hi=INT32_MIN,lo=INT32_MAX,peak=f[i];for(int z=f[i];z<=j[i];z++){int v=cash(q,f[i],z,s[i]);if(v>hi){hi=v;peak=z;}lo=std::min(lo,v);}int mark=cash(q,f[i],j[i],s[i]);
 x[0]=s[i];x[1]=(q[j[i]].t-q[f[i]].t)*.001;x[2]=mark*.01;x[3]=hi*.01;x[4]=lo*.01;x[5]=(hi-mark)*.01;x[6]=(q[j[i]].t-q[peak].t)*.001;x[7]=(q[j[i]].a-q[j[i]].b)*.01;x[8]=(q[j[i]].t%86400000)/86400000.;regime(q,j[i],s[i],x+9);
 }}
'''
assert 'constexpr int RF=45;' in s and 'v[44]=rchanged;' in s
s=s.replace('constexpr int RF=45;',f+'\nconstexpr int RF=60;').replace('v[44]=rchanged;','v[44]=rchanged;regime(q,j,p.s,v+45);')
(D/'stream_regime.cpp').write_text(s)
