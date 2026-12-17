from run import *
import numba as nb,json,hashlib
@nb.njit
def check(q,ordinals,valid,times,prices,pnls,maes):
    count=0;bad=0
    for i in range(len(ordinals)):
        if not valid[i]:continue
        k=ordinals[i];t=q[k]['t'];b=q[k]['b'];a=q[k]['a'];j=k+1
        minb=b;maxa=a;bestb=-2147483647;besta=2147483647;bi=-1;si=-1;bm=0;sm=0
        while j<len(q) and q[j]['t']<=t+30000:
            minb=min(minb,q[j]['b']);maxa=max(maxa,q[j]['a']);
            if q[j]['b']>bestb:bestb=q[j]['b'];bi=j;bm=a-minb
            if q[j]['a']<besta:besta=q[j]['a'];si=j;sm=maxa-b
            j+=1
        if bi<0 or si<0:bad+=1;continue
        if times[i,0]!=q[bi]['t'] or times[i,1]!=q[si]['t'] or prices[i,0]!=bi or prices[i,1]!=si or pnls[i,0]!=bestb-a or pnls[i,1]!=b-besta or maes[i,0]!=bm or maes[i,1]!=sm:bad+=1
        count+=1
    return count,bad
rows=[];grade=[]
for m in range(5,10):
 v=pd.read_csv(R/f'virtual_corrections{m:02}.csv.gz');q=np.memmap(Q/f'month{m:02}.bin',DT,'r');count,bad=check(q,v.ordinal.to_numpy('i8'),v.valid.to_numpy('bool'),v[['best_buy_exit_msc','best_sell_exit_msc']].to_numpy('i8'),v[['best_buy_exit_ord','best_sell_exit_ord']].to_numpy('i8'),v[['best_buy_pnl_cents','best_sell_pnl_cents']].to_numpy('i8'),v[['buy_mae_at_exit','sell_mae_at_exit']].to_numpy('i8'));assert bad==0 and count==v.valid.sum();rows.append(dict(month=m,valid_dual_paths=count,verified_exit_records=2*count,errors=bad));
 for mix in (0,1):
  p=R/f'forward_{mix}_{m:02}.csv.gz';d=pd.read_csv(p);d[['fill_time_msc','side','target_id']].to_csv(W/'grade_input.txt',sep=' ',header=False,index=False);out=subprocess.check_output([str(P.parent/'LN32/work/grade'),str(Q/f'target{m:02}.txt'),str(W/'grade_input.txt')],text=True);n,correct,late=map(int,out.split());assert n==len(d) and correct==int((d.target_id>=0).sum());grade.append(dict(month=m,mix=mix,proposals=n,correct=correct,late=late))
 print(rows[-1],flush=True)
pd.DataFrame(rows).to_csv(R/'full_exit_verify.csv',index=False);pd.DataFrame(grade).to_csv(R/'independent_regrade.csv',index=False)
