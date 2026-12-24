#!/bin/bash
# n2/ -> new_<rec>.json with all the last corrections
cd /tmp/rl; cp n2/new_*.json . ; R=$(ls new_*.json | sed 's/new_//;s/.json//'); R1=$(echo $R | tr ' ' '\n' | awk 'NR%2==1'); R2=$(echo $R | tr ' ' '\n' | awk 'NR%2==0'); export WRITE=1
two() { n=$1; shift; ("$@" $R1 > /tmp/${n}a.txt 2>&1) & "$@" $R2 > /tmp/${n}b.txt 2>&1; wait; cat /tmp/${n}a.txt /tmp/${n}b.txt > /tmp/$n.txt; }
two h1 python3 hand.py
two n1 python3 norm.py; two m1 python3 mend.py split; two m2 python3 mend.py join; two m0 python3 mend.py last
NR=$(echo $R | tr ' ' '\n' | grep -v ranjdar); R1=$(echo $NR | tr ' ' '\n' | awk 'NR%2==1'); R2=$(echo $NR | tr ' ' '\n' | awk 'NR%2==0'); SHOW=99999 two b1 python3 rebreath.py; R1=$(echo $R | tr ' ' '\n' | awk 'NR%2==1'); R2=$(echo $R | tr ' ' '\n' | awk 'NR%2==0')
two m6 python3 mend.py part
python3 mend.py trim tablawi_mjw minshawi_mjw banna_mjw > /tmp/m4.txt 2>&1; two m5 python3 mend.py edge
SHOW=40 two f1 python3 first.py; TOP=90 two s1 python3 syll.py; two m3 python3 mend.py last; two m7 python3 mend.py still; two m8 python3 mend.py noise; two n2 python3 norm.py
grep -h -A12 Traceback /tmp/h1.txt /tmp/n1.txt /tmp/m[0-8].txt /tmp/b1.txt /tmp/f1.txt /tmp/s1.txt /tmp/n2.txt | tail -20
grep -H "far away\|later than\|inside a joined\|before the first\|by hand \|by hand:\|last word after\|order of the\|end by hand" /tmp/m[0-8].txt | grep -v "cut by hand (\|names by hand (done" | head
unset WRITE; python3 valid.py $R 2>&1 | grep faults | grep -v "faults: none"; echo valid done
