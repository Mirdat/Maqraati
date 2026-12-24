#!/bin/bash
# two at a time into n2/
cd /tmp/rl
run() { OUT=/tmp/rl/n2/new_$1.json python3 make.py $1 > out/n2_$1.txt 2>&1; echo "$(date +%T) $1 $?" >> out/done2.log; }
export -f run
printf "%s\n" "$@" | xargs -P 2 -I{} bash -c 'run {}'
echo "--- end" >> out/done2.log
