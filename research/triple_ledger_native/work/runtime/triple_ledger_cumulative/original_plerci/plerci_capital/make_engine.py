from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'plerci_seq/stream_chain.cpp').read_text()
# New policy only in thin reserve. Distinct risk-veto reason (status 4).
needle='extern "C" void stream('
add='''static const float* entry_util=nullptr; static const float* exit_util=nullptr; static int policy=0;
extern "C" void configure_capital(const float*e,const float*x,int p){entry_util=e;exit_util=x;policy=p;}
static double utility_at(const float*x,double r){constexpr double k[]={0,2,10,40};r=std::clamp(r,0.,40.);int j=1;while(j<3&&r>k[j])++j;double w=(r-k[j-1])/(k[j]-k[j-1]);return x[j-1]*(1-w)+x[j]*w;}
'''
assert s.count(needle)==1;s=s.replace(needle,add+needle)
needle='if(exit){request(p,j,now);row(i)[15]=1;'
add='''// New action authority only for a thin-reserve single-position account, not the frozen hold/profit engines.
    if((policy&2)&&risk&&seqRoute&&open.size()==1){double need=((p.s?q[j].b:q[j].a)/50.+q[j].a-q[j].b+2)/100.;double reserve=st.bal/100.-need;
      if(reserve<buffer&&reserve<=40.){bool e=utility_at(exit_util+5LL*h,reserve)>0;if(e&&!exit)diag[23]++;if(!e&&exit)diag[24]++;exit=e;}}
    '''
assert s.count(needle)==1;s=s.replace(needle,add+needle)
needle='Position p;p.i=i;p.f=j;p.s=side[i];'
add='''// Separate account admission authority, no change to the scheduled signal or side.
    if((policy&1)&&risk&&seqRoute&&open.empty()){double reserve=(eqm.first+mark0-margin)/100.;if(reserve<buffer&&reserve<=40.&&utility_at(entry_util+5LL*i,reserve)<0){r[0]=4;diag[25]++;continue;}}
    '''
assert s.count(needle)==1;s=s.replace(needle,add+needle)
(D/'stream_capital.cpp').write_text(s)
