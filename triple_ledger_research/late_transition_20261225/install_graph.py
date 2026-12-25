"""Output-demand specialization; never suppress an eligible policy or training field."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);x=p.read_text()
def one(a,b):
 global x
 if x.count(a)!=1:raise RuntimeError((a[:130],x.count(a)))
 x=x.replace(a,b)
one('struct Stage19{Basis19 b,p;Pack heads,pair;};','struct Stage19{Basis19 b,p;Pack heads,pair;Vec independent;};')
one('if(j){h=key+"p/"+no(j)+"/";','v.independent.resize(122*4);for(int i=0;i<122;i++)for(int s=0;s<2;s++)for(int c=0;c<2;c++)v.independent[4*i+2*s+c]=v.heads.weights[24*i+12*s+c];if(j){h=key+"p/"+no(j)+"/";')
one('stage.b.eval(raw,b);stage.heads.eval(b,heads);++packed_head_evals;','stage.b.eval(raw,b);if(!out&&!any){float y[4];dot(b,122,stage.independent,4,y);for(int s=0;s<2;s++){heads[12*s]=y[2*s];heads[12*s+1]=y[2*s+1];}}else stage.heads.eval(b,heads);++packed_head_evals;')
# V20 full independent head needed for its own opportunity; two correction
# models are not consulted if neither parent authorizes a direction.
one('for(int c=(out||!k?0:2);c<3;c++)','for(int c=(out||(!k&&any)?0:2);c<3;c++)')
# V21 no-parent opportunity uses the 166-coordinate mix and forest only.
# Retain the original full training frame, all raw observed-basis coordinates,
# and independent duration-table policy. Ineligible/no-parent has no score use.
one('fill_n(&sc[0][0],8,0);if(m>=2){prepared.mix[0].eval(basis,pred[0]);prepared.mix[1].eval(basis,pred[1]);','fill_n(&sc[0][0],8,0);const bool any=p[0]>=0||p[1]>=0;if(m>=2&&(full||any||eligible)){if(full||any)prepared.mix[0].eval(basis,pred[0]);prepared.mix[1].eval(basis,pred[1]);')
p.write_text(x)
