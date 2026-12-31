"""Lịch sử cổ tức từ CafeF. dividend.py <app_dir> -> div_raw.json {mã: [[ngày GDKHQ, loại, giá trị]]}
loại: c = tiền (đồng/cp, mệnh giá 10.000đ), s = cổ tức cổ phiếu, b = cổ phiếu thưởng (tỷ lệ nhận thêm trên 1 cp), r = quyền mua (không tính là cổ tức)"""
import sys,json,csv,re,subprocess,datetime
from concurrent.futures import ThreadPoolExecutor
app=sys.argv[1]; VN=datetime.timezone(datetime.timedelta(hours=7)); bad=[]
syms=[r[0] for r in csv.reader(open(app+'/watchlist.csv',encoding='utf8')) if r]
try: old=json.load(open(app+'/div_raw.json'))
except Exception: old={}
F=lambda x:float(x.replace(',','.'))
def parse(s,t):
    m=re.match(r'(Cổ tức|Thưởng) bằng (Tiền|Cổ phiếu),\s*tỷ lệ\s*([\d.,]+)\s*(%|:\s*([\d.,]+))',t)
    q=re.match(r'Bán ưu đãi,\s*tỷ lệ\s*([\d.,]+)\s*:\s*([\d.,]+)',t)
    try:
        if m:
            v=F(m[3])/100 if m[4]=='%' else F(m[5])/F(m[3])
            return ('c',round(v*10000,1)) if m[2]=='Tiền' else ('s' if m[1]=='Cổ tức' else 'b',round(v,5))
        if q: return 'r',round(F(q[2])/F(q[1]),5)
    except (ValueError,ZeroDivisionError): pass
    if re.match('(Cổ tức|Thưởng) bằng',t): bad.append((s,t)); return 'x',t   # giữ nguyên chữ gốc
def one(s):
    p=subprocess.run(['curl','-sS','-f','-m','25','--retry','2','-A','Mozilla/5.0',f'https://cafef.vn/du-lieu/Ajax/PageNew/LichSuKien.ashx?Symbol={s}'],capture_output=True)
    try: d=json.loads(p.stdout)['Data'] or []
    except Exception: return None
    out=[]
    for x in d:
        day=datetime.datetime.fromtimestamp(int(re.search(r'-?\d+',x['Time'])[0])/1000,VN).date().isoformat()
        for t in x['Text'] or []:
            r=parse(s,t.strip())
            if r and [day,*r] not in out: out.append([day,*r])
    return sorted(out,reverse=True)
with ThreadPoolExecutor(8) as p: res=dict(zip(syms,p.map(one,syms)))
fail=[s for s in syms if res[s] is None]
for s in fail: res[s]=old.get(s,[])
if len(fail)<len(syms)*.3 or not old: json.dump(res,open(app+'/div_raw.json','w'))
print('co tuc',sum(bool(v) for v in res.values()),'ma | loi tai',len(fail),fail[:10],'| khong doc duoc',len(bad),bad[:12])
