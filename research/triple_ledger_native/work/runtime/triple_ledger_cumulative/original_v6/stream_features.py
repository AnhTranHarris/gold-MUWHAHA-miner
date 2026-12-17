"""Compact causal feature projection for streaming dual-ledger corrections."""
import numpy as np
from pathlib import Path
T=Path('/tmp/aovl6');P=Path('/tmp/aovl5')
for m in range(1,10):
 a=np.load(P/f'pred{m}.npz');i=a['i'];d=np.memmap(T/f'decision{m:02}.bin','f4','r').reshape(-1,180);s=np.memmap(P/f'seq{m:02}.bin','f4','r').reshape(-1,210)
 # Bounded interpretable basis: current displacement, spread, price-side transitions, extreme order and multiple clocks.
 xx=np.column_stack([2*a['base']-1,2*a['ps'][:,:3]-1, a['opp'][:,1]-a['opp'][:,0],np.tanh(a['diff'][:,[0,1,2,6,9,10,11]]),np.tanh(a['context'][:,[0,1,2,3,4,5,6,7]]/np.array([8,2,1,1,20,1,1,5])),np.tanh(d[i][:,[0,1,6,7,12,13,72+4,72+5,72+8,72+9,72+3*18+4,72+3*18+5,72+3*18+8,72+3*18+9,72+5*18+4,72+5*18+5]]),s[i][:,[0,3,5,6,8,11,35+0,35+3,35+5,35+6,35+8,35+11,175+0,175+3,175+5,175+6,175+8,175+11]]]); assert xx.shape[1]==54
 xx=np.nan_to_num(xx,nan=0,posinf=0,neginf=0);np.clip(xx,-1,1).astype('f4').tofile(T/f'stream{m}.bin')
