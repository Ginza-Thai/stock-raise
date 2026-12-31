#!/bin/sh
# Lấy dữ liệu mới rồi dựng app: update.sh <thư mục gốc> <thư mục tạm> <thư mục ra>. Lỗi giá thì dừng, giữ bản đang chạy.
R=$1; W=$2; O=$3; B=$R/stock-app; mkdir -p "$W"
python3 -I $B/scripts/universe.py $B || echo "LOI danh sach ma, dung danh sach cu"
python3 -I $B/scripts/fetch.py $B $W px & P=$!
(python3 -I $B/scripts/fetch.py $B $W news; python3 -I $B/scripts/dividend.py $B) & N=$!
(curl -sSf -m 60 -o $W/raw.csv https://raw.githubusercontent.com/khiemdoan/vietnam-lottery-xsmb-analysis/main/data/xsmb.csv && python3 -I $R/xsmb-app/scripts/prep.py $W/raw.csv $W/xsmb.csv && cp $W/xsmb.csv $R/xsmb-app/site/xsmb.csv) || echo "LOI xo so, dung ket qua cu"
wait $P || { echo "LOI tai gia"; exit 1; }
wait $N || echo "LOI tai tin"
python3 -I $B/scripts/model.py $B $W > $W/model.txt || { echo "LOI tinh toan"; exit 1; }
cut -c1-300 $W/model.txt
python3 -I - $B/site/data.json <<'P' || exit 1
import sys,json,time,os
if time.time()-os.path.getmtime(sys.argv[1])>600: sys.exit('LOI: data.json khong duoc tao moi')
d=json.load(open(sys.argv[1])); n=len(d['stocks']); print('ma',n,'phien',d['last'])
sys.exit(0 if n>500 else 'LOI: qua it ma, khong dua len')
P
python3 -I $R/stock-raise-app/build.py $R $O
