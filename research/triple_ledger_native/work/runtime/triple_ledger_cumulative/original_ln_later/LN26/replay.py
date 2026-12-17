from rank_router import *
from full_authority import F,eval_full
f=load_first();g=json.loads((O/'selected.json').read_text());evaluate(f,g)
m={p.stem:lgb.Booster(model_file=str(p)) for p in R.glob('rank*.lgb')};evaluate_rank(m,f,json.loads((R/'selected.json').read_text())['chosen'])
a={p.stem:lgb.Booster(model_file=str(p)) for p in F.glob('*.lgb')};eval_full(a,json.loads((F/'selected.json').read_text())['chosen'])
