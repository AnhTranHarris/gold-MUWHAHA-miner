from research import *
for pref in ('','pass_'):
 d=pd.concat([pd.read_csv(O/f'{pref}monthly_{m}.csv') for m in range(1,10)]);d.to_csv(O/f'{pref}monthly.csv',index=False)
 for x,name in [(d,'all'),(d[d.month>=6],'jun_sep')]:
  a=x.groupby(['schedule','model']).sum(numeric_only=True).reset_index();a['accuracy']=100*a.wins/a.trades;a['net']=a.net_cents/100;a['exacc']=100*a.exclusive_correct/a.exclusive;a.to_csv(O/f'{pref}{name}.csv',index=False)
h=pd.concat([pd.read_csv(O/f'hazard_{m}.csv') for m in range(1,10)]);h.to_csv(O/'hazard_monthly.csv',index=False)
a=np.array([np.loadtxt(O/f'passage_scan{m}.csv',delimiter=',',dtype='int64') for m in range(1,10)]).sum(0);pd.DataFrame(a[1:].reshape(6,5),columns=['matured','buy_first','sell_first','neither','expired'],index=['250ms_0','250ms_20','1s_0','1s_20','3s_0','3s_20']).to_csv(O/'passage_summary.csv')
