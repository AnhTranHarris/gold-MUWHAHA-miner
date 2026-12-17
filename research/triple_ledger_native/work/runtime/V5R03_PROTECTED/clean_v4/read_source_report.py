import zipfile,lxml.etree as E,re,json,collections,decimal,hashlib
from pathlib import Path
p=Path('/mnt/data/MT5_100_M1_GoldMuwahahaMiner_R9_TickLogger.xlsx');D=Path(__file__).parent
ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
with zipfile.ZipFile(p) as z:
 strings=[]
 for _,e in E.iterparse(z.open('xl/sharedStrings.xml'),events=('end',),tag=ns+'si'):
  strings.append(''.join(e.itertext()));e.clear()
  while e.getprevious() is not None: del e.getparent()[0]
 head=[];deals=False;headers={};hist=collections.Counter();fees=collections.Counter();swap=collections.Counter();amounts=collections.Counter();n=0;profit=decimal.Decimal(0);com=decimal.Decimal(0);sw=decimal.Decimal(0);bad=0;samples=[]
 for _,r in E.iterparse(z.open('xl/worksheets/sheet1.xml'),events=('end',),tag=ns+'row'):
  k=int(r.get('r'));d={}
  for c in r.iterchildren(ns+'c'):
   v=c.find(ns+'v')
   if v is None or v.text is None:continue
   col=re.match('[A-Z]+',c.get('r')).group();d[col]=strings[int(v.text)] if c.get('t')=='s' else v.text
  if k<=150:head.append({'row':k,'cells':d})
  if 'Commission' in d.values() and 'Profit' in d.values() and ('Deal' in d.values() or 'Direction' in d.values()):
   headers={v:c for c,v in d.items()};deals=True;print('DEAL HEADER',k,headers,flush=True)
  elif deals:
   typ=d.get(headers.get('Type',''),'');direc=d.get(headers.get('Direction',''),'');sym=d.get(headers.get('Symbol',''),'');vol=d.get(headers.get('Volume',''),'')
   if typ.lower() in ('buy','sell'):
    n+=1;hist[(typ,direc)]+=1
    for field,counter in [('Commission',fees),('Swap',swap),('Volume',amounts)]:counter[d.get(headers.get(field,''),'')]+=1
    try:
     com+=decimal.Decimal(d.get(headers['Commission'],'0').replace(' ',''));sw+=decimal.Decimal(d.get(headers['Swap'],'0').replace(' ',''));profit+=decimal.Decimal(d.get(headers['Profit'],'0').replace(' ',''))
    except Exception:bad+=1
    if len(samples)<6:samples.append(d)
  r.clear()
  while r.getprevious() is not None:del r.getparent()[0]
 out=dict(source=p.name,source_sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),headers=headers,header_rows=head,buy_sell_deals=n,deal_types=[list(k)+[v] for k,v in hist.items()],commission_distribution=dict(fees),swap_distribution=dict(swap),volume_distribution=dict(amounts),commission_total=str(com),swap_total=str(sw),gross_profit_before_commission=str(profit),net_profit=str(profit+com+sw),parse_errors=bad,examples=samples)
 (D/'report_costs.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k not in ('header_rows','examples')},indent=2),flush=True)
