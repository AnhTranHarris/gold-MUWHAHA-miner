"""Research-only append stream, never an input archive or Python row list."""
import struct
from pathlib import Path
import numpy as np
class SourceQCStream:
    def __init__(self,path):
        self.n=0;self.selected=0;self.path=Path(path);self.f=self.path.open('w+b')
        self._header(0);self.start=self.f.tell();self.done=False
    def _header(self,n):
        np.lib.format.write_array_header_1_0(self.f,dict(descr='<f8',fortran_order=False,shape=(n,18)))
    def append(self,row):
        if self.done:raise RuntimeError('sealed source receipt')
        if len(row)!=18:raise ValueError('source receipt width')
        self.f.write(struct.pack('<18d',*row));self.n+=1;self.selected+=row[1]>=0
    def __len__(self):return self.n
    def finish(self):
        if self.done:raise RuntimeError('duplicate source receipt seal')
        end=self.f.tell();assert end==self.start+self.n*144
        self.f.seek(0);self._header(self.n);assert self.f.tell()==self.start
        self.f.close();self.done=True
    def close(self):
        if not self.f.closed:self.f.close()
