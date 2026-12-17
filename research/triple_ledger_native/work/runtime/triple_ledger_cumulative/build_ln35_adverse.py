"""Build isolated LN35 adverse counterpart, preserving original source.
Same clock, features, state bands, windows, and observation paths. Only
virtual objective orientation changes to independently observed worst marks.
"""
import subprocess,tempfile
from pathlib import Path
W=Path(__file__).resolve().parent
R=W/'original_ln_later/LN35'
def build():
    h=(R/'profit_engine.hpp').read_text();s=(R/'scan_profit.cpp').read_text()
    def replace(src,old,new):
        if src.count(old)!=1:raise ValueError('source transform mismatch: '+old)
        return src.replace(old,new)
    h=replace(h,'d==0?px>exit_price[d]:px<exit_price[d]','d==0?px<exit_price[d]:px>exit_price[d]')
    h=replace(h,'return exit_ord[k]<0?float(b-a):float(d==1?exit_price[k]-a:b-exit_price[k]);','return exit_ord[k]<0?float(a-b):float(d==1?a-exit_price[k]:exit_price[k]-b);')
    # best() still compares magnitudes, now measured adverse rather than profit.
    s=replace(s,'float(v.exit_price[p]-e.now.b):float(e.now.a-v.exit_price[p])','float(e.now.b-v.exit_price[p]):float(v.exit_price[p]-e.now.a)')
    s=replace(s,'float(e.now.b-v.a):float(v.b-e.now.a)','float(v.a-e.now.b):float(e.now.a-v.b)')
    # Orient only the state discriminator: adverse BUY follows negative movement.
    s=replace(s,'float fast=r.x[2];','float fast=-r.x[2];')
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);(p/'profit_engine.hpp').write_text(h);(p/'scan_profit.cpp').write_text(s)
        subprocess.run(['g++','-O2','-std=c++17',str(p/'scan_profit.cpp'),'-o',str(W/'ln35_adverse_scan')],check=True)
if __name__=='__main__':build()
