#!/bin/sh
# Tải dữ liệu XSMB mới, chuẩn hoá vào site/xsmb.csv. In ngày mới nhất.
set -e
B=/mnt/project-files/xsmb-app
T=$(mktemp -d)
curl -sf -o $T/raw.csv https://raw.githubusercontent.com/khiemdoan/vietnam-lottery-xsmb-analysis/main/data/xsmb.csv
cd $T && python3 -I $B/scripts/prep.py $T/raw.csv $T/xsmb.csv
mkdir -p /home/user/app/site && cp $T/xsmb.csv /home/user/app/site/xsmb.csv && cp $T/xsmb.csv $B/site/xsmb.csv
tail -1 $B/site/xsmb.csv | cut -c1-10
