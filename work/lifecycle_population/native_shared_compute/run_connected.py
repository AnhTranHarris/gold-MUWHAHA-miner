from pathlib import Path
import sys,os
D=Path(__file__).resolve().parent;P=D.parent.parent/'hold_wu03/run.py'
assert len(sys.argv)==4, 'mode month count'
mode=sys.argv.pop(1);assert mode in ('reference','candidate')
out=D/('connected_'+mode);out.mkdir()
sys.path.insert(0,str(D))
source=P.read_text()
def one(a,b):
    global source
    assert source.count(a)==1,(a,source.count(a))
    source=source.replace(a,b,1)
one('from menu_port import Menus','from menu_port import Menus\nfrom shared_hold import SharedFastHoldPort,SharedSource,shared_design,STATS')
# Retain the original exact runner and all downstream binding/setup. New path
# changes only file destination, and candidate adds the shared source transport.
one("ENGINE=D/'engine_forward_protected.so',OUT=D)",f"ENGINE=D/'engine_forward_protected.so',OUT=pathlib.Path({str(out)!r}),SharedSource=SharedSource,SharedFastHoldPort=SharedFastHoldPort)")
one("p=D/f'm{m:02}_{n}_{mode}_{chunk}'",f"p=pathlib.Path({str(out)!r})/f'm{{m:02}}_{{n}}_{{mode}}_{{chunk}}'")
if mode=='candidate':
    one('  hold_port=FastHoldPort(lib,h,q,month,prefix=prefix)\n  corrective_hold=FastHoldPort(lib,corrective,q,month,prefix=prefix)',
        '  share=SharedSource()\n  hold_port=SharedFastHoldPort(lib,h,q,month,prefix=prefix,shared=share)\n  corrective_hold=SharedFastHoldPort(lib,corrective,q,month,prefix=prefix,shared=share)')
    one('menus=Menus(lib,h,protector,hold_port,OUT/f\'m{month:02}_{n}_menus\')','menus=Menus(lib,h,protector,hold_port,OUT/f\'m{month:02}_{n}_menus\')')
    # The original virtual-menu source uses identical value/persistence design
    # transformations; the dispatch remains independently calibrated.
    one('from shared_hold import SharedFastHoldPort,SharedSource,shared_design,STATS',
        '''from shared_hold import SharedFastHoldPort,SharedSource,shared_design,STATS
import menu_port as _menu
_original_batch=_menu.cache_hft
def _batch(*a,**kw):
 with shared_design():return _original_batch(*a,**kw)
_menu.cache_hft=_batch''')
    one("r['mode']=mode;r['elapsed_s']=time.monotonic()-start","r['mode']=mode;r['elapsed_s']=time.monotonic()-start;r['shared_hold_compute']=dict(STATS)")
sys.argv[0]=str(P)
exec(compile(source,str(P),'exec'),dict(__file__=str(P),__name__='__main__'))
