"""CPU instruction sampling, only within complete chronological execution."""
import ctypes as C
from pathlib import Path
_so=C.CDLL(str(Path(__file__).with_name('_wu48_sampler.so')))
_so.tl_sample_start.argtypes=[];_so.tl_sample_start.restype=C.c_int
_so.tl_sample_end.argtypes=[C.c_char_p];_so.tl_sample_end.restype=C.c_int
started=False
def start(out):
 global started
 if started:return
 started=True
 (Path(out)/'wu48_maps_start.txt').write_text(Path('/proc/self/maps').read_text())
 assert _so.tl_sample_start()==1
def finish(out):
 assert started
 assert _so.tl_sample_end(str(Path(out)/'wu48_ips.bin').encode())>0
 (Path(out)/'wu48_maps_end.txt').write_text(Path('/proc/self/maps').read_text())
