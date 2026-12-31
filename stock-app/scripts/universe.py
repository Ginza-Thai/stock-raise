"""Danh sách mã HOSE từ CafeF, xác nhận sàn và tên ngắn qua VNDIRECT. universe.py <app_dir> -> watchlist.csv (mã,tên,ngành,VN30)"""
import sys,json,csv,subprocess,re
import os
from concurrent.futures import ThreadPoolExecutor
app=sys.argv[1]
def get(u):
    p=subprocess.run(['curl','-sS','-m','20','-f','--retry','2','-A','Mozilla/5.0',u],capture_output=True); return p.stdout.decode('utf8','replace') if p.returncode==0 else None
vn30={r[0]:r for r in csv.reader(open(app+'/vn30.csv',encoding='utf8')) if r}
try: old={r[0]:r for r in csv.reader(open(app+'/watchlist.csv',encoding='utf8')) if len(r)>3}
except FileNotFoundError: old={}
try: L=json.loads(get('https://cafef.vn/du-lieu/ajax/pagenew/databusiness/congtyniemyet.ashx?centerid=1&skip=0&take=2000&major=0'))['Data']
except Exception as e: sys.exit('LOI danh sach ma: '+repr(e)+' (giu danh sach cu)')
if len(L)<300: sys.exit(f'LOI danh sach ma chi co {len(L)} (giu danh sach cu)')
def one(x):
    s=x['Symbol'].strip().upper()
    if not re.fullmatch('[A-Z0-9]{3}',s): return s,'loai',None
    if s in old: return s,'ok',old[s][1]
    try: d=json.loads(get('https://dchart-api.vndirect.com.vn/dchart/symbols?symbol='+s) or '')
    except Exception: return s,'khong co',None
    if d.get('exchange-listed')!='HOSE' or d.get('type')!='STOCK': return s,f"{d.get('exchange-listed')}/{d.get('type')}",None
    return s,'ok',d.get('description') or x['CompanyName']
rows=[];drop={}
with ThreadPoolExecutor(8) as p: res=list(p.map(one,L))
for x,(s,st,n) in zip(L,res):
    if st!='ok' and s not in vn30: drop.setdefault(st,[]).append(s); continue
    c=x['CompanyName'].lower()
    sec='Ngân hàng' if 'ngân hàng' in c else 'Chứng khoán' if 'chứng khoán' in c else 'Bảo hiểm' if 'bảo hiểm' in c else (x['CategoryName'] or 'Khác')
    n=re.sub(r'\s+',' ',n).strip()
    rows.append([s,vn30[s][1] if s in vn30 else n,sec,'1' if s in vn30 else ''])
for s in set(vn30)-{r[0] for r in rows}: rows.append(vn30[s][:3]+['1'])
csv.writer(open(app+'/watchlist.csv','w',encoding='utf8')).writerows(sorted(rows))
new=[r[0] for r in rows if r[0] not in old]
print('ma HOSE',len(rows),'| moi',len(new),new[:15],'| bo',{k:(len(v),v[:12]) for k,v in drop.items()})
