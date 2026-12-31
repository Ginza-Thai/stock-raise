"""Tải giá ngày (VNDIRECT, dự phòng DNSE) và tin tức (CafeF, VnExpress). fetch.py <app_dir> <work_dir> px|news"""
import sys,json,time,re,html,subprocess,datetime,csv,os
import xml.etree.ElementTree as ET
app,work,mode=sys.argv[1:4]; os.makedirs(work,exist_ok=True)
syms=[r[0] for r in csv.reader(open(app+'/watchlist.csv',encoding='utf8')) if r]
VNOW=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))); now=int(time.time()); start=now-86400*365*7
def get(u):
    for k in range(3):
        p=subprocess.run(['curl','-sS','-m','30','-A','Mozilla/5.0','--compressed','-f',u],capture_output=True)
        if p.returncode==0: return p.stdout.decode('utf8','replace')
        time.sleep(2*(k+1))
    print('LOI',u,p.stderr.decode()[:160]); return None
try: C=json.load(open(work+'/px.json'))
except Exception: C={'src':{},'px':{}}
def pull(sym,start):
    idx=sym in('VNINDEX','VN30')
    for src,u in (('VNDIRECT',f'https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={sym}&from={start}&to={now}'),
                 ('DNSE',f'https://services.entrade.com.vn/chart-api/v2/ohlcs/{"index" if idx else "stock"}?from={start}&to={now}&symbol={sym}&resolution=1D')):
        t=get(u)
        try:
            d=json.loads(t); rows={}
            for a in zip(d['t'],d['o'],d['h'],d['l'],d['c'],d['v']):
                if None in a or min(a[1:5])<=0: continue
                day=datetime.datetime.fromtimestamp(int(a[0]),datetime.timezone(datetime.timedelta(hours=7))).date().isoformat()
                if day==VNOW.date().isoformat() and VNOW.hour*60+VNOW.minute<905: continue   # phiên chưa đóng cửa
                rows[day]=[float(x) for x in a[1:]]
            if rows: return src,[[k]+rows[k] for k in sorted(rows)]
        except Exception as e: print(' ',sym,src,type(e).__name__)
    return None,[]
def ohlc(sym):
    old=C['px'].get(sym) or []
    if old:   # chỉ tải 40 ngày gần nhất; nếu giá cũ bị điều chỉnh (cổ tức, chia tách) thì tải lại toàn bộ
        src,new=pull(sym,now-86400*40); m={r[0]:r[4] for r in old}; ov=[r for r in new if r[0] in m]
        if ov and src==C['src'].get(sym) and all(abs(r[4]/m[r[0]]-1)<.0005 for r in ov) and ov[0][0]<=old[-1][0]:
            return src,[r for r in old if r[0]<new[0][0]]+new
    return pull(sym,start)
from concurrent.futures import ThreadPoolExecutor
pool=ThreadPoolExecutor(8)
if mode=='px':
    allsym=['VNINDEX','VN30']+syms; res=dict(zip(allsym,pool.map(ohlc,allsym)))
    json.dump({'src':{s:r[0] for s,r in res.items()},'px':{s:r[1] for s,r in res.items()}},open(work+'/px.json','w'))
    miss=[s for s,r in res.items() if not r[1]]; print('gia',len(res)-len(miss),'ma | thieu',len(miss),miss[:20]); sys.exit()
def strip(t): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',html.unescape(t or '')))).strip()
news=[]
from email.utils import parsedate_to_datetime
VN=datetime.timezone(datetime.timedelta(hours=7))
for name,u in(('CafeF','https://cafef.vn/thi-truong-chung-khoan.rss'),('CafeF','https://cafef.vn/doanh-nghiep.rss'),('VnExpress','https://vnexpress.net/rss/kinh-doanh.rss')):
    t=get(u)
    if not t: continue
    try: items=ET.fromstring(t.strip().encode()).iter('item')
    except ET.ParseError as e: print('RSS loi',u,e); continue
    for i in items:
        try: d=parsedate_to_datetime(re.sub(r'GMT\+7$','+0700',(i.findtext('pubDate') or '').strip())).astimezone(VN).isoformat()[:16]
        except Exception: d=''
        news.append(dict(sym=None,title=strip(i.findtext('title')),url=(i.findtext('link') or '').strip(),date=d,src=name,desc=strip(i.findtext('description'))[:400]))
def snews(s): return get(f'https://cafef.vn/du-lieu/Ajax/Events_RelatedNews_New.aspx?symbol={s}&floorID=0&configID=0&PageIndex=1&PageSize=15&Type=2')
for s,t in zip(syms,pool.map(snews,syms)):
    for li in re.findall(r'<li.*?</li>',t or '',re.S):
        a=re.search(r'href="([^"]+)"[^>]*?(?:title="([^"]*)")?[^>]*>(.*?)</a>',li,re.S); d=re.search(r'(\d\d)/(\d\d)/(\d{4})(?:\s+(\d\d:\d\d))?',li)
        if a and d:
            u=a[1] if a[1].startswith('http') else 'https://cafef.vn'+a[1]
            news.append(dict(sym=s,title=strip(a[3] or a[2]),url=u,date=f'{d[3]}-{d[2]}-{d[1]}'+(f'T{d[4]}' if d[4] else ''),src='CafeF',desc=''))
seen=set();keep=[]
for n in sorted(news,key=lambda n:n['date'],reverse=True):
    k=(n['sym'],n['title'])
    if n['title'] and n['url'].startswith('https://') and k not in seen: seen.add(k);keep.append(n)
json.dump(keep,open(work+'/news.json','w'),ensure_ascii=False,indent=0)
print('tin',len(keep),'co ma',sum(1 for n in keep if n['sym']))
