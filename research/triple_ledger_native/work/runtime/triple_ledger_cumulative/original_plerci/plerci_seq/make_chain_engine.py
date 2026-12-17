"""Additive native account sequence routing. Prior engine never edited."""
from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'plerci_next'/'stream_mixed.cpp').read_text()
needle='extern "C" void stream('
assert s.count(needle)==1
s=s.replace(needle,'static std::array<float,108> chain_reserve{};\nextern "C" void configure_chain(const float* v){std::copy(v,v+108,chain_reserve.begin());}\n'+needle)
needle=' std::vector<Position> open;'
assert s.count(needle)==1
s=s.replace(needle,' bool seqRoute=earlyMode==13; if(seqRoute)earlyMode=12;\n int chaincode=0;std::array<int,3> lastclose{};int chainpos=0;\n'+needle)
needle='st.bal+=net;r[1]=j;'
assert s.count(needle)==1
s=s.replace(needle,'st.bal+=net; if(seqRoute){chaincode=(chaincode*3+(net>0?2:net<0?1:0))%27;lastclose[chainpos++%3]=net;}r[1]=j;')
needle='const float*z=forecastE+60*h;double gain=z[0],benefit=z[1];'
assert s.count(needle)==1
s=s.replace(needle,'''const float*z=forecastE+(seqRoute?65:60)*int64_t(h);float local[60];
    if(seqRoute){
      int neg=0;for(int c:lastclose)neg+=std::max(0,-c);int bin=neg==0?0:neg<=50?1:neg<=200?2:3;
      double extra=chain_reserve[chaincode*4+bin];
      double need=(q[j].a/50.+q[j].a-q[j].b+2)/100.;double equity=st.bal;for(const auto&o:open)equity+=cash(q,o.f,j,o.s);
      double reserve=std::min(st.bal,equity)/100.-need;
      // Sequence controller earns authority only when realized and floating reserve cover the inherited gap buffer plus prior conditional closure-chain ES.
      if(!risk||reserve>=buffer+extra){std::copy(z,z+60,local);local[0]=z[60];local[1]=z[61];for(int l=0;l<3;l++)local[51+l]=z[62+l];z=local;diag[7]++;}
    }
    double gain=z[0],benefit=z[1];''')
(D/'stream_chain.cpp').write_text(s)
