#!/bin/bash
# n2/ -> new_<rec>.json with all the last corrections
cd /tmp/rl; cp n2/new_*.json . ; R=$(ls new_*.json | sed 's/new_//;s/.json//')
(WRITE=1 python3 hand.py $(echo $R | tr ' ' '\n' | awk 'NR%2==1') > /tmp/h1.txt 2>&1 &) ; WRITE=1 python3 hand.py $(echo $R | tr ' ' '\n' | awk 'NR%2==0') > /tmp/h2.txt 2>&1
while pgrep -f "hand.py" > /dev/null; do sleep 1; done
WRITE=1 python3 norm.py $R > /tmp/n1.txt 2>&1; WRITE=1 SHOW=40 python3 first.py $R > /tmp/f1.txt 2>&1; WRITE=1 python3 norm.py $R > /tmp/n2.txt 2>&1
grep -h Traceback -A12 /tmp/h1.txt /tmp/h2.txt /tmp/n1.txt /tmp/f1.txt /tmp/n2.txt | tail -20
python3 valid.py $R 2>&1 | grep faults | grep -v "faults: none"; echo valid done
