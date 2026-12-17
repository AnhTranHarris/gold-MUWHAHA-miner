"""New direct residual availability only; reuse the original real quote and
native settlement fixture. Do not execute model fitting or residual updates."""
import pathlib,json
W=pathlib.Path(__file__).resolve().parent
s=(W/'verify_r99_book_connection.py').read_text();s=s[:s.index('cut=int(q[\'t\'][-1]);')]
s=s.replace('from v16_source import OriginalV16','from v16_source import OriginalV16\nfrom r99_operational_port import OperationalR99BookConnection').replace('conn=R99BookConnection(','conn=OperationalR99BookConnection(')
exec(compile(s,str(W/'verify_r99_book_connection.py'),'exec'))
i=len(conn.d)-1;now=int(conn.dt[i]);new=old=0;nonempty=0
for mode in (0,1):
 for origin in ORIGINS:
  a=conn.lane(mode,origin,now);ix=a['rows']['direct'][0];old+=int(((conn.t[ix]>now-120000)&(ix<i)).sum())
  j,X,Y,ready=conn.direct_update_rows(mode,origin,i)
  assert X.shape==(len(j),318) and Y.shape==(len(j),4)
  assert np.all(ready<now) and np.all(ready>now-120000) and np.all(j<i)
  new+=len(j);nonempty+=bool(len(j))
assert old==0 and new>0
result=dict(status='PASS_DIRECT_MATURITY_WINDOW',source_domain=conn.domain,quotes=len(q),offers=len(conn.d),unique_book_records=len(conn.records),entry_time_window_rows=old,maturity_time_window_rows=new,nonempty_schedule_origins=nonempty,total_schedule_origins=2*len(ORIGINS),fit_called=False,residual_called=False,authority_changed=False)
(W/'r99_direct_maturity_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
