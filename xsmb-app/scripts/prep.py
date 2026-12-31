import csv,sys,datetime
W=[5,5,5,5,5,5,5,5,5,5,4,4,4,4,4,4,4,4,4,4,3,3,3,2,2,2,2]
src,dst=sys.argv[1],sys.argv[2]
rows=list(csv.reader(open(src)))
hdr,rows=rows[0],rows[1:]
assert len(hdr)==28
out=[];bad=0;prev=None;gaps=[]
for r in rows:
    if len(r)!=28 or any(not x.strip().isdigit() for x in r[1:]): bad+=1; continue
    d=datetime.date.fromisoformat(r[0])
    if prev and (d-prev).days>1: gaps.append((prev,d))
    prev=d
    out.append(r[0]+','+','.join(str(int(x)).zfill(w) for x,w in zip(r[1:],W)))
open(dst,'w').write('\n'.join(out)+'\n')
print('days',len(out),'bad',bad,'first',out[0][:10],'last',out[-1][:10],'gaps',len(gaps))
for g in gaps[-8:]: print(' gap',g[0],g[1])
