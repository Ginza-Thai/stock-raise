#!/bin/sh
# Cập nhật danh sách mã HOSE, giá, tin rồi tính lại. Kết quả nằm trong site/. Tin đầy đủ ở /tmp/stockw/news.json
B=/mnt/project-files/stock-app; W=/tmp/stockw; mkdir -p $W
python3 -I $B/scripts/universe.py $B
python3 -I $B/scripts/fetch.py $B $W px & P=$!
(python3 -I $B/scripts/fetch.py $B $W news; python3 -I $B/scripts/dividend.py $B) & N=$!   # cùng trang CafeF nên chạy lần lượt
wait $P || { echo "LOI tai gia"; exit 1; }
wait $N || echo "LOI tai tin"
python3 -I $B/scripts/model.py $B $W | cut -c1-900
