"""Capture the original cliff observation at native event time, without entering policy branch."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
a='   if((collecting||cliff_mode||rcollect||release_cb||ri>=0)&&risk&&seqRoute&&(policy&1)&&open.size()==1){'
b='''   if(plerci_journal.enabled&&risk&&seqRoute&&(policy&1)&&open.size()==1){
    double need=((p.s?q[j].b:q[j].a)/leverage+q[j].a-q[j].b+2)/100.;double reserve=st.bal/(100.*p.units)-need;
    if(reserve<buffer&&reserve<=40.){int neg=0;for(int c:lastclose)neg+=std::max(0,-c);float x[F];feature(q,p,j,reserve,buffer,chaincode,neg,x);
     hgplerci::Record row;row.m={9,i,p.f,p.s,j,int(p.hi>0),mark,0,p.units,j,now,F};std::copy_n(x,F,row.v.begin());plerci_journal.rows.push_back(row);}
   }
'''+a
assert s.count(a)==1;s=s.replace(a,b);p.write_text(s)
