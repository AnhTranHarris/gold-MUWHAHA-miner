"""Extend only independent fresh-dispatch callback bindings; ordinary WU35 engine unchanged."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def one(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 s=s.replace(a,b,1)
one('extern "C" int hg_wu35_continue(', 'extern "C" int hg_wu36_continue(')
one('H06R4UObserve realobs,H06R4UResolved realres){','H06R4UObserve realobs,H06R4UResolved realres,H06R4WMature realmature,H06R4NObserve realn,H06R4EObserve reale,H06R4BObserve realb,H06R4BResolved realbres){')
one('if(!realobs||!realres||!q||','if(!realobs||!realres||!realmature||!realn||!reale||!realb||!realbres||!q||')
# The 4R and 4T callbacks remain independent acknowledgement inputs only here.
one('r->h06r4n_observe=wu35::land;', 'r->h06r4n_observe=realn;')
one('r->h06r4b_observe=wu35::hazard;r->h06r4b_resolved=wu35::hazard;r->h06r4e_observe=wu35::atlas;r->h06r4w_mature=wu35::mature;', 'r->h06r4b_observe=realb;r->h06r4b_resolved=realbres;r->h06r4e_observe=reale;r->h06r4w_mature=realmature;')
p.write_text(s)
