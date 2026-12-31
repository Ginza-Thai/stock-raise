"""Tính vùng mua/bán, dự báo và chạy thử. model.py <app_dir> <work_dir>  -> site/data.json, site/prices.csv, site/news.json"""
import sys,json,csv,datetime
import numpy as np
app,work=sys.argv[1:3]
import os,re,shutil
wl=[r for r in csv.reader(open(app+'/watchlist.csv',encoding='utf8')) if r]
raw=json.load(open(work+'/px.json')); PX=raw['px']
MINV=1.   # tỷ đồng/phiên: dưới mức này không mở lệnh
COST=.004; HOLD=20; T0=3      # phí mua+bán 0,15%x2 + thuế bán 0,1%; hàng về T+2,5 nên sớm nhất bán phiên thứ 3
def roll(x,n,f):
    r=np.full(len(x),np.nan)
    if len(x)>=n: r[n-1:]=f(np.lib.stride_tricks.sliding_window_view(x,n),axis=1)
    return r
def ema(x,a):
    r=np.empty(len(x)); s=x[0]
    for i,v in enumerate(x): s=a*v+(1-a)*s; r[i]=s
    return r
def load(s):
    p=PX.get(s) or []
    if len(p)<60: return None
    d=[r[0] for r in p]; o,h,l,c,v=np.array([r[1:] for r in p],float).T
    k=1000. if (s not in('VNINDEX','VN30') and np.median(c)>1000) else 1.
    o,h,l,c=o/k,h/k,l/k,c/k; h=np.maximum.reduce([h,o,c]); l=np.minimum.reduce([l,o,c])
    return dict(d=d,o=o,h=h,l=l,c=c,v=v)
def ind(x):
    o,h,l,c,v=(x[k] for k in 'ohlcv'); pc=np.r_[c[0],c[:-1]]
    x['s20'],x['s50'],x['s200']=(roll(c,n,np.mean) for n in(20,50,200))
    sd=roll(c,20,np.std); x['bl'],x['bu']=x['s20']-2*sd,x['s20']+2*sd
    x['atr']=roll(np.maximum.reduce([h-l,abs(h-pc),abs(l-pc)]),14,np.mean)
    g=np.diff(c,prepend=c[0]); up=ema(np.maximum(g,0),1/14); dn=ema(np.maximum(-g,0),1/14); x['rsi']=100*up/np.maximum(up+dn,1e-9)
    x['l20'],x['h20'],x['h60']=roll(l,20,np.min),roll(h,20,np.max),roll(h,60,np.max)
    x['vr']=v/np.maximum(roll(v,20,np.mean),1)
    lr=np.log(c/pc); x['sig']=np.sqrt(ema(np.r_[np.full(1,np.var(lr[1:21])),lr[1:]**2],.06))
    # vùng mua quanh hỗ trợ gần nhất, vùng bán quanh kháng cự gần nhất
    a=x['atr']; S=np.stack([x['s20'],x['s50'],x['l20'],x['bl']]); S=np.where(S<=c-.0*a,S,np.nan)
    R=np.stack([x['h20'],x['h60'],x['bu']]); R=np.where(R>=c+.75*a,R,np.nan)
    with np.errstate(all='ignore'):
        import warnings; warnings.simplefilter('ignore')
        s=np.nanmax(S,axis=0); r=np.nanmin(R,axis=0)
    s=np.where(np.isnan(s),c-a,s); r=np.where(np.isnan(r),c+2.5*a,r)
    x['b0'],x['b1']=s-.25*a,s+.25*a; x['t0'],x['t1']=r-.25*a,r+.25*a; x['stop']=s-1.25*a
    x['rr']=(x['t0']-x['b1'])/np.maximum(x['b1']-x['stop'],1e-9)
    x['val']=roll(c*v/1e6,20,np.mean); x['liq']=np.nan_to_num(x['val'])>=MINV
    x['up']=(c>x['s50'])&(x['s20']>x['s50'])
    return x
D={}
for r in wl:
    x=load(r[0])
    if x and np.ptp(x['c'][-60:])>0: D[r[0]]=ind(x)
ix={s:ind(load(s)) for s in('VNINDEX','VN30') if load(s)}
I=ix.get('VNINDEX'); CUT=I['d'][-15]; D={s:x for s,x in D.items() if x['d'][-1]>=CUT}
# ---- chạy thử quy tắc vùng mua/bán
def backtest(x):
    o,h,l,c=(x[k] for k in 'ohlc'); n=len(c); T=[]; t=60
    while t<n-1:
        if x['up'][t] and x['liq'][t] and x['rr'][t]>=1.2 and l[t+1]<=x['b1'][t]:
            e=min(o[t+1],x['b1'][t]); i0=t+1; tp,sl=x['t0'][t],x['stop'][t]; ex=None
            for j in range(i0+T0,min(i0+HOLD,n-1)+1):
                if l[j]<=sl: ex=(min(o[j],sl),'lỗ'); break
                if h[j]>=tp: ex=(max(o[j],tp),'mục tiêu'); break
                if j==i0+HOLD: ex=(c[j],'hết hạn')
            if ex is None: break
            hold=j-i0; bench=np.mean(c[hold:]/c[:-hold]-1)-COST
            T.append((x['d'][i0],ex[0]/e-1-COST,hold,ex[1],bench)); t=j
        t+=1
    return T
def tm(T):   # t gộp theo tháng vì các lệnh cùng tháng đi cùng nhau
    g={}
    for a in T: g[a[0][:7]]=g.get(a[0][:7],0)+a[1]-a[4]
    e=np.array(list(g.values())); return float(e.sum()/(np.sqrt((e**2).sum())+1e-12))
def stat(T):
    if not T: return dict(n=0)
    r=np.array([a[1] for a in T]); w=r[r>0]; q=r[r<=0]
    return dict(n=len(r),win=float((r>0).mean()),avg=float(r.mean()),bench=float(np.mean([a[4] for a in T])),hold=float(np.mean([a[2] for a in T])),
        pf=float(w.sum()/-q.sum()) if len(q) and q.sum()<0 else None,worst=float(r.min()),t=tm(T),tp=sum(a[3]=='mục tiêu' for a in T),sl=sum(a[3]=='lỗ' for a in T))
BT={s:backtest(x) for s,x in D.items()}; allT=[t for v in BT.values() for t in v]
years={y:stat([t for t in allT if t[0][:4]==y]) for y in sorted({t[0][:4] for t in allT})}
# ---- dự báo: biên độ (phân vị) và xác suất tăng (hồi quy logistic), kiểm tra cuốn chiếu
Ipos={d:i for i,d in enumerate(I['d'])} if I else {}
def feats(x):
    c,s=x['c'],x['sig']; f=lambda n:np.r_[np.full(n,np.nan),np.log(c[n:]/c[:-n])]/(s*np.sqrt(n)) if len(c)>n else np.full(len(c),np.nan)
    F=[f(5),f(20),f(60),np.log(c/x['s20'])/s,np.log(c/x['s50'])/s,(x['rsi']-50)/20,np.log(np.maximum(x['vr'],.05)),(c-x['l20'])/np.maximum(x['h20']-x['l20'],1e-9)-.5]
    if I:
        ic=I['c']; a=np.r_[np.full(20,np.nan),np.log(ic[20:]/ic[:-20])]/(I['sig']*np.sqrt(20)); b=np.log(ic/I['s50'])/I['sig']
        k=np.array([Ipos.get(d,-1) for d in x['d']]); F+=[np.where(k>=0,a[k],np.nan),np.where(k>=0,b[k],np.nan)]
    return np.clip(np.stack(F,1),-5,5)
def fit(X,y,l2=50.):
    mu,sd=X.mean(0),X.std(0)+1e-9; Z=np.c_[np.ones(len(X)),(X-mu)/sd]; w=np.zeros(Z.shape[1]); P=np.eye(len(w))*l2; P[0,0]=0
    for _ in range(12):
        p=1/(1+np.exp(-Z@w)); w-=np.linalg.solve((Z*(p*(1-p))[:,None]).T@Z+P,Z.T@(p-y)+P@w)
    return lambda A:1/(1+np.exp(-np.c_[np.ones(len(A)),(A-mu)/sd]@w))
cal=sorted({d for x in D.values() for d in x['d']}); cp={d:i for i,d in enumerate(cal)}
FE={s:feats(x) for s,x in D.items()}; FC={}; EV={}
for H in(5,20):
    X=[];Y=[];Z=[];G=[];E=[]
    for s,x in D.items():
        c=x['c']; n=len(c)
        if n<=H+60: continue
        y=np.log(c[H:]/c[:-H]); ok=~np.isnan(FE[s][:-H]).any(1)&x['liq'][:-H]&np.isfinite(x['sig'][:-H])&(x['sig'][:-H]>1e-4); g=np.array([cp[d] for d in x['d']])
        X.append(FE[s][:-H][ok]);Y.append(y[ok]);Z.append((y/(x['sig'][:-H]*np.sqrt(H)))[ok]);G.append(g[:-H][ok]);E.append(g[H:][ok])
    X,Y,Z,G,E=map(np.concatenate,(X,Y,Z,G,E)); first=max(int(len(cal)*.45),300); pr=np.full(len(Y),np.nan); base=pr.copy(); inn=pr.copy()
    for a in range(first,len(cal),60):
        tr=(E<a)&(G%5==0); te=(G>=a)&(G<a+60)
        if tr.sum()<2000 or not te.any(): continue
        pr[te]=fit(X[tr],(Y[tr]>0)*1.)(X[te]); base[te]=(Y[tr]>0).mean(); q=np.quantile(Z[tr],[.1,.9]); inn[te]=(Z[te]>=q[0])&(Z[te]<=q[1])
    m=~np.isnan(pr); yb=Y[m]>0; hi=pr[m]>=.6; lo=pr[m]<=.4
    EV[H]=dict(n=int(m.sum()),frm=cal[int(G[m].min())] if m.any() else None,acc=float(((pr[m]>.5)==yb).mean()),base=float(((base[m]>.5)==yb).mean()),up=float(yb.mean()),
        cover=float(inn[m].mean()),brier=float(((pr[m]-yb)**2).mean()),brier0=float(((base[m]-yb)**2).mean()),
        bins=[dict(lo=a,hi=b,n=int(k.sum()),up=float(yb[k].mean()) if k.any() else None) for a,b in((0,.4),(.4,.5),(.5,.6),(.6,1.01)) for k in [(pr[m]>=a)&(pr[m]<b)]])
    k5=G%5==0; f=fit(X[k5],(Y[k5]>0)*1.); q=np.quantile(Z,[.1,.5,.9])
    for s,x in D.items():
        A=FE[s][-1:]; z=x['sig'][-1]*np.sqrt(H); c=x['c'][-1]
        FC.setdefault(s,{})[H]=dict(p=None if np.isnan(A).any() else float(f(A)[0]),lo=float(c*np.exp(q[0]*z)),mid=float(c*np.exp(q[1]*z)),hi=float(c*np.exp(q[2]*z)))
# ---- cổ tức 10 năm
try: DV=json.load(open(app+'/div_raw.json'))
except Exception: DV={}; print('LOI chua co div_raw.json')
Y1=int(I['d'][-1][:4]); Y0=Y1-9
def divs(s,c,last):
    E=[e for e in DV.get(s,[]) if e[0]>=f'{Y0}-01-01']; ago=f'{int(last[:4])-1}{last[4:]}'
    def adj(e):   # quy cổ tức cũ về số cổ phiếu hiện nay
        k=1.
        for d,t,v in E:
            if t in'sb' and e[0]<=d<=last: k/=1+v
        return e[2]*k
    dy=sum(adj(e) for e in E if e[1]=='c' and ago<e[0]<=last)/(c*1000)
    yrs={e[0][:4] for e in E if e[1]=='c' and e[0]<=f'{Y1}-12-31'}; nx=[e for e in E if e[0]>last and e[1]!='r']
    return dict(dy=round(dy,4),dn=len(yrs),nx=min(nx) if nx else None)
# ---- xuất
last=max(x['d'][-1] for x in D.values()); S=[]; R=lambda v,k=2:None if v is None or not np.isfinite(v) else round(float(v),k)
for s,name,sec,v30 in wl:
    x=D.get(s)
    if not x: continue
    c=x['c'][-1]; ch=c/x['c'][-2]-1
    st='out' if not x['up'][-1] else 'sell' if c>=x['t0'][-1] else 'buy' if c<=x['b1'][-1] and x['rr'][-1]>=1.2 else 'wait'
    if c>=x['t0'][-1]: st='sell'
    if not x['liq'][-1]: st='low'
    why=[('Giá trên' if c>x['s50'][-1] else 'Giá dưới')+f" trung bình 50 phiên", ('Trung bình 20 phiên trên' if x['s20'][-1]>x['s50'][-1] else 'Trung bình 20 phiên dưới')+' trung bình 50 phiên']
    r=x['rsi'][-1]; why.append(f"RSI {r:.0f}".replace('.',',')+(': đã tăng nóng' if r>70 else ': đã giảm sâu' if r<30 else ': trung tính'))
    vr=x['vr'][-1]; why.append(f"Khối lượng bằng {vr:.1f} lần trung bình 20 phiên".replace('.',','))
    gap=np.abs(np.diff(x['c'])/x['c'][:-1]); 
    S.append(dict(sym=s,name=name,sec=sec,**divs(s,x['c'][-1],x['d'][-1]),v30=int(v30=='1'),val=R(x['val'][-1],1),d=x['d'][-1],c=R(c),ch=R(ch,4),ch20=R(c/x['c'][-21]-1,4),v=int(x['v'][-1]),st=st,buy=[R(x['b0'][-1]),R(x['b1'][-1])],sell=[R(x['t0'][-1]),R(x['t1'][-1])],stop=R(x['stop'][-1]),rr=R(x['rr'][-1]),
        rsi=R(r,0),why=why,fc={str(H):{k:R(v,3 if k=='p' else 2) for k,v in f.items()} for H,f in FC[s].items()},bt={k:R(v,4) for k,v in stat(BT[s]).items()},n=len(x['c']),first=x['d'][0],jump=int((gap[-1500:]>.075).sum())))
P=dict(dy=[Y0,Y1],updated=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).isoformat()[:16],last=last,src=sorted({v for v in raw['src'].values() if v}),
  index=[dict(sym=s,d=x['d'][-1],c=R(x['c'][-1]),ch=R(x['c'][-1]/x['c'][-2]-1,4),ch20=R(x['c'][-1]/x['c'][-21]-1,4)) for s,x in ix.items()],stocks=S,
  bt=dict(all=stat(allT),vn30=stat([t for r in wl if r[3]=='1' for t in BT.get(r[0],[])]),years=years,frm=min((t[0] for t in allT),default=None)),ev={str(k):v for k,v in EV.items()})
st_=P.pop('stocks')
with open(app+'/site/data.json','w') as f:   # mỗi mã một dòng
    f.write(json.dumps(P,ensure_ascii=False)[:-1]+',"stocks":[\n'+',\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in st_)+'\n]}')
P['stocks']=st_
for k in('px','news','div'): os.makedirs(f'{app}/site/{k}',exist_ok=True)
L={}
for s,x in D.items():
    for i in range(max(0,len(x['c'])-112),len(x['c'])): L.setdefault(s[0],[]).append(','.join([s,x['d'][i]]+[f'{x[k][i]:.2f}' for k in 'ohlc']+['' if np.isnan(x['s50'][i]) else f"{x['s50'][i]:.2f}"]))
for k,v in L.items(): open(f'{app}/site/px/{k}.csv','w').write('sym,d,o,h,l,c,s50\n'+'\n'.join(v)+'\n')
news=json.load(open(work+'/news.json')); byn=[]; cnt={}
import re
KW=re.compile(r'chứng khoán|cổ phiếu|cổ phần|cổ tức|cổ đông|vn-?index|vn30|khối ngoại|nhà đầu tư|trái phiếu|lãi suất|tỷ giá|niêm yết|margin|hose|quỹ đầu tư|tự doanh|\bfed\b|gdp|lạm phát|nâng hạng|tín dụng|vàng|giá dầu',re.I)
for n in news:
    if not n['sym'] and not KW.search(n['title']): continue
    k=n['sym'] or '_'; cnt[k]=cnt.get(k,0)+1
    if cnt[k]<=(30 if k=='_' else 6): byn.append({k:n[k] for k in('sym','title','url','date','src')})
W=lambda p,a:open(p,'w').write('[\n'+',\n'.join(json.dumps(n,ensure_ascii=False) for n in a)+'\n]')
for k in L:
    m=[(s,[e for e in DV.get(s,[]) if e[0]>=f'{Y0}-01-01']) for s in D if s[0]==k]
    open(f'{app}/site/div/{k}.json','w').write('{\n'+',\n'.join(json.dumps(s)+':'+json.dumps(e,ensure_ascii=False,separators=(',',':')) for s,e in m)+'\n}')
W(app+'/site/news.json',[n for n in byn if not n['sym']])
for k in L: W(f'{app}/site/news/{k}.json',[n for n in byn if n['sym'] and n['sym'][0]==k])
import collections
print('phien moi nhat',last,'| ma co du lieu',len(S),'/',len(wl),'| khong giao dich phien cuoi',sum(s['d']!=last for s in S),'| khong tinh duoc',[r[0] for r in wl if r[0] not in D][:40],collections.Counter(s['st'] for s in S))
print('BT',json.dumps(P['bt'],ensure_ascii=False)[:1500]); print('EV',json.dumps(P['ev'])[:1500])
