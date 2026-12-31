"""Gộp app chứng khoán, xổ số và khung Stock raise thành một bộ web chạy ngoài Claude: build.py <thư mục dự án> <thư mục ra>"""
import sys,shutil,os,json
root,out=sys.argv[1:3]; src=root+'/stock-raise-app/src'
shutil.rmtree(out,ignore_errors=True); os.makedirs(out)
shutil.copytree(root+'/stock-app/site',out+'/chungkhoan'); shutil.copytree(root+'/xsmb-app/site',out+'/xoso')
def inject(p,tag,before):
    s=open(p,encoding='utf8').read(); assert before in s,(p,before); open(p,'w',encoding='utf8').write(s.replace(before,tag+before,1))
for d in('chungkhoan','xoso'):
    shutil.copy(src+'/child.js',f'{out}/{d}/child.js'); inject(f'{out}/{d}/index.html','<script src="child.js"></script>\n','<script src="lang.js">')
shutil.copy(root+'/stock-raise/index.html',out+'/index.html')
for f in('shell.js','sw.js','manifest.webmanifest','icon-192.png','icon-512.png'): shutil.copy(f'{src}/{f}',out)
inject(out+'/index.html','<link rel="manifest" href="manifest.webmanifest"><meta name="theme-color" content="#1a0f1f"><link rel="apple-touch-icon" href="icon-192.png">\n','</head>')
s=open(out+'/index.html',encoding='utf8').read().replace('<link rel="icon" href="data:,">','<link rel="icon" href="icon-192.png">'); open(out+'/index.html','w',encoding='utf8').write(s)
inject(out+'/index.html','<script src="shell.js"></script>\n','<script type="module">')
json.dump({},open(out+'/chungkhoan/digest.json','w'))   # nhận định do app tự viết từ số liệu
