"""New fresh continuation ABI; no changes to ordinary strategy dispatch."""
import sys
from pathlib import Path
p=Path(sys.argv[1]);s=p.read_text()
def one(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 s=s.replace(a,b,1)
one('extern "C" int hg_wu36_continue(', 'extern "C" int hg_wu37_continue(')
one('H06R4BResolved realbres){','H06R4BResolved realbres,int(*realr)(int,int,int,int,unsigned,int),int(*realt)(int,int,int),int(*offer)(int)){')
one('if(!realobs||!realres||!realmature||!realn||!reale||!realb||!realbres||!q||','if(!realobs||!realres||!realmature||!realn||!reale||!realb||!realbres||!realr||!realt||!offer||!q||')
one('r->h06r4t_fill=wu35::fill;r->h06r4r_observe=wu35::land;', 'r->h06r4t_fill=realt;r->h06r4r_observe=realr;')
one('r->dl41.quote(j,q[j].t,q[j].b,q[j].a);r->loss_book.quote(j,q[j].t,q[j].b,q[j].a);','r->dl41.quote(j,q[j].t,q[j].b,q[j].a);r->loss_book.quote(j,q[j].t,q[j].b,q[j].a);if(!offer(j))return 0;')
p.write_text(s)
