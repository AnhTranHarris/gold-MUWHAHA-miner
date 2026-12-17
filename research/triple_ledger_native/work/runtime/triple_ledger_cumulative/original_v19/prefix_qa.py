from verify import *
def main(m):
 cut=1200000;qpath=V/f'raw/month{m:02}.bin';prefix=T/f'prefix{m}';subprocess.run([str(T/'stages'),str(P/f'm{m}.rows'),str(qpath),str(prefix),str(cut)],check=True,stdout=subprocess.DEVNULL);out=[]
 for k in range(3):
  b=np.memmap(str(prefix)+f'.{k}',S,'r');a=np.memmap(T/f'm{m}.{k}',S,'r')[:len(b)];i=(a['d']<cut-1)&(b['d']<cut-1);assert np.array_equal(a['d'][i],b['d'][i]);assert np.array_equal(a['x'][i],b['x'][i]);out.append(dict(month=m,stage=k,rows=int(i.sum()),feature_comparisons=int(i.sum()*72)));Path(str(prefix)+f'.{k}').unlink()
 pd.DataFrame(out).to_csv(O/f'prefix_qa_{m}.csv',index=False);print(out)
if __name__=='__main__':main(int(sys.argv[1]))
