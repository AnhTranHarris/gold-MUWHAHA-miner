from research import *
rows=[]
for m in (8,9):
 q=V/f'raw/month{m:02}.bin';r=P/f'm{m}.rows'
 for kind,cut in [('long',2400000),('short',1200000)]:
  subprocess.run([str(T/'hazard'),str(r),str(q),str(T/f'qa_{kind}{m}'),str(cut)],check=True,stdout=subprocess.DEVNULL);subprocess.run([str(T/'passage'),str(r),str(q),str(T/f'pass_{kind}{m}'),str(cut)],check=True,stdout=subprocess.DEVNULL)
 for k in range(3):
  a=np.memmap(T/f'qa_long{m}.{k}',S,'r');b=np.memmap(T/f'qa_short{m}.{k}',S,'r');a=a[:len(b)];i=(a['d']<1199999)&(b['d']<1199999);assert np.array_equal(a['d'][i],b['d'][i]);assert np.array_equal(a['x'][i],b['x'][i]);rows.append(dict(month=m,scanner='hazard',stage=k,rows=int(i.sum()),feature_comparisons=int(i.sum()*72)))
 a=np.memmap(T/f'pass_long{m}','f4','r').reshape(-1,104);b=np.memmap(T/f'pass_short{m}','f4','r').reshape(-1,104);assert np.array_equal(a[:len(b)],b);rows.append(dict(month=m,scanner='passage',stage=0,rows=len(b),feature_comparisons=len(b)*104))
 for f in T.glob(f'qa_long{m}.*'):f.unlink()
 for f in T.glob(f'qa_short{m}.*'):f.unlink()
 for f in (T/f'pass_long{m}',T/f'pass_short{m}'):f.unlink()
pd.DataFrame(rows).to_csv(O/'prefix_qa.csv',index=False)
